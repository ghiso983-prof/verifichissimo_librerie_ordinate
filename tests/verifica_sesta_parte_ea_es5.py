"""Collaudo permanente della sesta parte: generatore ea.es5.

Verifica in modo indipendente il caricamento reale, la registrazione
dell'entry point, la struttura dei sette passaggi, i prodotti delle parentesi,
i limiti 20/40 anche prima della riduzione, le inversioni, le soluzioni
singole, l'intersezione finale, la riduzione delle frazioni finali e la non
regressione degli altri generatori. Il riferimento matematico non usa il
codice del generatore.

Eseguibile con::

    python -B tests/verifica_sesta_parte_ea_es5.py
"""

from __future__ import annotations

import ast
import collections
import hashlib
import html
import json
import math
import random
import re
import sys
import time
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))
JSON = ROOT / "Dati" / "Librerie" / "Matematica" / "Numeri casuali" / "sistemi_disequazioni.json"
RISULTATI = ROOT / "tests" / "risultati" / "verifica_sesta_parte_ea_es5.json"

from Configurazione.librerie_json import ESECUTORE  # noqa: E402
from services.services import V2Services  # noqa: E402

CODICE_ORIGINALE_SHA = "b1364f86c53f89426f428cd856a6d013ecd0ea8d1b284635935f6102a829b3e6"
ES2_CODE_SHA = "b43a0a032883ce5745c16be35efb31b45145909a2be7ee65fcbcfd973016a4b7"
ES5_CODE_SHA = "d2f9f94ce09f1da9d5e48c56c662a178f22afbc1852a66c1502daa22a0cbcf0e"
FIRME = {
    "es1": "7b605c063fbd8ace630185f2ac8c124f9727c734ff40cfc1b4f9849fe6bf7c20",
    "es2": "632d0e52e23cd13ee6a24f8d98b72bccdd5bc26d1bc1f13227005f55d71603e0",
    "es3": "62d92906aa3f8c7ba5e596cc67be123fd931799a0f063ea000a5832380d49410",
    "es4": "38491a15cb45a6aa9f57529002625ecfad37e826b4689ccbcf3bc4d060d5103a",
    "es5": "be7acc59b017065a6326393ed05179f68d6a5a33f9b894663059a435fe924ae1",
    "es6": "90b9d7ca164ead38d2abe91175aaaa2c83074e640f84cc3b57c44b8a8eebd81e",
    "es7": "affb34632c1f8b399f738504187d2163e536d9ea9323395d53530bdf47a94285",
}

SEED_BASE = 501
NUMERO = 200
OPERATORI_INIZIALI = {"<", "≤"}
INVERSI = {"<": ">", ">": "<", "≤": "≥", "≥": "≤"}
LIMITE_PRODOTTI = 20
LIMITE_FRAZIONI = 40

PARENTESI_RE = re.compile(r"([+-]?\d*)\(x(?:([+-])(\d+))?\)")
GREZZA_RE = re.compile(r"x[<>≤≥]\((-?\d+)/(-?\d+)\)", re.S)
INTERA_RE = re.compile(r"x[<>≤≥](-?\d+)", re.S)
FRAZIONE_TESTO_RE = re.compile(r"\((-?\d+)/(-?\d+)\)")
INTERI_SEGNATI_RE = re.compile(r"([+-]?)\s*(\d+)")


# ---------------------------------------------------------------------------
# Parsing del MathML
# ---------------------------------------------------------------------------

def plain_html(valore: object) -> str:
    testo = str(valore)

    def frazione(match: re.Match[str]) -> str:
        interno = match.group(1).replace("</mrow><mrow>", "/")
        interno = re.sub(r"</mn><mn>", "/", interno)
        return "(" + interno + ")"

    testo = re.sub(r"<mfrac>(.*?)</mfrac>", frazione, testo, flags=re.S)
    testo = re.sub(r"<[^>]+>", "", testo)
    for entita, simbolo in (
        ("&minus;", "-"), ("&lt;", "<"), ("&gt;", ">"),
        ("&le;", "≤"), ("&ge;", "≥"), ("&plus;", "+"),
        ("&empty;", "∅"), ("&isin;", "∈"),
    ):
        testo = testo.replace(entita, simbolo)
    return html.unescape(testo)


def blocchi(valore: object) -> list[str]:
    return [parte.strip() for parte in str(valore).split("<br>\n") if parte.strip()]


def righe_blocco(blocco: str) -> list[str]:
    righe: list[str] = []
    for riga in re.finditer(r"<mtr>(.*?)</mtr>", blocco, flags=re.S):
        cella = re.search(r"<mtd>(.*?)</mtd>", riga.group(1), flags=re.S)
        if cella is None:
            raise ValueError("Cella <mtd> mancante")
        righe.append(plain_html(cella.group(1)).strip())
    return righe


def separa_disequazione(testo: str) -> tuple[str, str, str]:
    trovato = re.fullmatch(r"(?P<sin>.*?)(?P<op>[<>≤≥])(?P<des>.*)", testo.strip(), flags=re.S)
    if trovato is None:
        raise ValueError(f"Disequazione non riconosciuta: {testo!r}")
    return trovato.group("sin"), trovato.group("op"), trovato.group("des")


def interi_segnati(testo: str) -> list[int]:
    risultato: list[int] = []
    for match in INTERI_SEGNATI_RE.finditer(testo):
        segno = -1 if match.group(1) == "-" else 1
        risultato.append(segno * int(match.group(2)))
    return risultato


def prodotti_parentesi(lato: str) -> list[int]:
    prodotti: list[int] = []
    for match in PARENTESI_RE.finditer(lato):
        grezzo = match.group(1)
        if grezzo in ("", "+"):
            coeff = 1
        elif grezzo == "-":
            coeff = -1
        else:
            coeff = int(grezzo)
        if match.group(2) is None:
            costante = 0
        else:
            costante = (-1 if match.group(2) == "-" else 1) * int(match.group(3))
        prodotti.append(coeff * costante)
    return prodotti


# ---------------------------------------------------------------------------
# Polinomi esatti e valutazione AST
# ---------------------------------------------------------------------------

class Poly:
    __slots__ = ("c",)

    def __init__(self, c: dict[int, Fraction] | None = None):
        self.c = {int(g): Fraction(v) for g, v in (c or {}).items() if Fraction(v) != 0}

    @staticmethod
    def costante(valore: int | Fraction) -> "Poly":
        return Poly({0: Fraction(valore)})

    @staticmethod
    def x() -> "Poly":
        return Poly({1: Fraction(1)})

    def get(self, grado: int) -> Fraction:
        return self.c.get(grado, Fraction(0))

    @property
    def grado(self) -> int:
        return max(self.c, default=-1)

    def __add__(self, altro: "Poly") -> "Poly":
        out = dict(self.c)
        for g, v in altro.c.items():
            out[g] = out.get(g, Fraction(0)) + v
        return Poly(out)

    def __sub__(self, altro: "Poly") -> "Poly":
        out = dict(self.c)
        for g, v in altro.c.items():
            out[g] = out.get(g, Fraction(0)) - v
        return Poly(out)

    def __neg__(self) -> "Poly":
        return Poly({g: -v for g, v in self.c.items()})

    def __mul__(self, altro: "Poly") -> "Poly":
        out: dict[int, Fraction] = {}
        for g1, v1 in self.c.items():
            for g2, v2 in altro.c.items():
                g = g1 + g2
                out[g] = out.get(g, Fraction(0)) + v1 * v2
        return Poly(out)

    def __eq__(self, altro: object) -> bool:
        return isinstance(altro, Poly) and self.c == altro.c

    def __repr__(self) -> str:
        return repr({g: str(v) for g, v in sorted(self.c.items())})


def normalizza_espressione(testo: str) -> str:
    out = testo.strip().replace("^", "**")
    out = re.sub(r"(?<=\d)\(", "*(", out)
    out = re.sub(r"(?<=\))\(", "*(", out)
    out = re.sub(r"(?<=\d)x", "*x", out)
    out = re.sub(r"(?<=\))x", "*x", out)
    return out


def valuta_espressione(testo: str) -> Poly:
    espressione = normalizza_espressione(testo)

    def visita(nodo: ast.AST) -> Poly:
        if isinstance(nodo, ast.Expression):
            return visita(nodo.body)
        if isinstance(nodo, ast.Constant) and isinstance(nodo.value, int):
            return Poly.costante(nodo.value)
        if isinstance(nodo, ast.Name) and nodo.id == "x":
            return Poly.x()
        if isinstance(nodo, ast.UnaryOp):
            valore = visita(nodo.operand)
            if isinstance(nodo.op, ast.USub):
                return -valore
            if isinstance(nodo.op, ast.UAdd):
                return valore
            raise ValueError("Operatore unario non supportato")
        if isinstance(nodo, ast.BinOp):
            sinistra, destra = visita(nodo.left), visita(nodo.right)
            if isinstance(nodo.op, ast.Add):
                return sinistra + destra
            if isinstance(nodo.op, ast.Sub):
                return sinistra - destra
            if isinstance(nodo.op, ast.Mult):
                return sinistra * destra
            raise ValueError("Operatore binario non supportato")
        raise ValueError(f"Nodo AST non supportato: {type(nodo).__name__}")

    try:
        return visita(ast.parse(espressione, mode="eval"))
    except Exception as exc:  # noqa: BLE001
        raise ValueError(f"Espressione non valida {testo!r} -> {espressione!r}: {exc}") from exc


# ---------------------------------------------------------------------------
# Intersezione indipendente
# ---------------------------------------------------------------------------

def intervallo_di(op: str, confine: Fraction):
    if op == "<":
        return None, confine, False, False
    if op == "≤":
        return None, confine, False, True
    if op == ">":
        return confine, None, False, False
    if op == "≥":
        return confine, None, True, False
    raise ValueError(f"Operatore non previsto: {op}")


def interseca(a, b):
    if a[0] is None:
        sx, sx_chiusa = b[0], b[2]
    elif b[0] is None:
        sx, sx_chiusa = a[0], a[2]
    elif a[0] > b[0]:
        sx, sx_chiusa = a[0], a[2]
    elif b[0] > a[0]:
        sx, sx_chiusa = b[0], b[2]
    else:
        sx, sx_chiusa = a[0], a[2] and b[2]

    if a[1] is None:
        dx, dx_chiusa = b[1], b[3]
    elif b[1] is None:
        dx, dx_chiusa = a[1], a[3]
    elif a[1] < b[1]:
        dx, dx_chiusa = a[1], a[3]
    elif b[1] < a[1]:
        dx, dx_chiusa = b[1], b[3]
    else:
        dx, dx_chiusa = a[1], a[3] and b[3]

    if sx is None or dx is None or sx < dx:
        return sx, dx, sx_chiusa, dx_chiusa
    if sx == dx and sx_chiusa and dx_chiusa:
        return sx, dx, True, True
    return None


def parse_finale(testo: str):
    trovato = re.fullmatch(r"S=(-?\d+)(≤|<)x(≤|<)(-?\d+)", testo.strip())
    if trovato is None:
        raise ValueError(f"Soluzione finale non riconosciuta: {testo.strip()!r}")
    return (
        Fraction(int(trovato.group(1)), 1),
        trovato.group(2),
        trovato.group(3),
        Fraction(int(trovato.group(4)), 1),
    )


def classe_intersezione(intervallo) -> str:
    sx, dx, _, _ = intervallo
    if sx is None and dx is None:
        return "tutti_i_reali"
    if sx is None:
        return "semiretta_sinistra"
    if dx is None:
        return "semiretta_destra"
    if sx == dx:
        return "punto_isolato"
    return "limitata"


# ---------------------------------------------------------------------------
# Verifica di un singolo sistema
# ---------------------------------------------------------------------------

def verifica_sistema(testo: object, soluzione: object, seed: int) -> dict[str, object]:
    blocchi_testo = blocchi(testo)
    blocchi_sol = blocchi(soluzione)
    if len(blocchi_testo) != 1:
        raise ValueError(f"seed {seed}: {len(blocchi_testo)} blocchi di testo")
    if len(blocchi_sol) != 7:
        raise ValueError(f"seed {seed}: {len(blocchi_sol)} passaggi invece di 7")

    righe_testo = righe_blocco(blocchi_testo[0])
    passaggi = [righe_blocco(blocco) for blocco in blocchi_sol[:6]]
    if len(righe_testo) != 2 or any(len(p) != 2 for p in passaggi):
        raise ValueError(f"seed {seed}: numero righe errato")

    esito: dict[str, object] = {
        "operatori_iniziali": [], "operatori_finali": [], "k": [], "coeff": [],
        "soluzioni": [], "soluzioni_intere": 0,
        "frazioni_intermedie": 0, "frazioni_intermedie_non_ridotte": 0,
        "frazioni_finali": 0, "frazioni_finali_non_ridotte": 0,
        "inversioni": 0, "prodotti_massimi": 0, "numeri_grezzi_massimi": 0,
    }
    finali: list[tuple[Fraction, str, str]] = []

    for indice in range(2):
        righe = [righe_testo[indice]] + [p[indice] for p in passaggi]

        s0, op0, d0 = separa_disequazione(righe[0])
        p0s, p0d = valuta_espressione(s0), valuta_espressione(d0)
        if op0 not in OPERATORI_INIZIALI:
            raise ValueError(f"seed {seed}: operatore iniziale {op0!r}")
        if max(p0s.grado, p0d.grado) != 1:
            raise ValueError(f"seed {seed}: disequazione non lineare")
        prodotti = prodotti_parentesi(s0) + prodotti_parentesi(d0)
        if len(prodotti) != 2:
            raise ValueError(f"seed {seed}: parentesi non riconosciute")
        massimo_prodotto = max(abs(v) for v in prodotti)
        esito["prodotti_massimi"] = max(int(esito["prodotti_massimi"]), massimo_prodotto)
        if massimo_prodotto > LIMITE_PRODOTTI:
            raise ValueError(f"seed {seed}: prodotto {massimo_prodotto} > {LIMITE_PRODOTTI}")

        s1, op1, d1 = separa_disequazione(righe[1])
        p1s, p1d = valuta_espressione(s1), valuta_espressione(d1)
        if op1 != op0 or p1s != p0s or p1d != p0d:
            raise ValueError(f"seed {seed}: passaggio 1 non equivalente")
        if any(abs(v) > LIMITE_FRAZIONI for v in interi_segnati(righe[1])):
            raise ValueError(f"seed {seed}: numero del passaggio 1 oltre 40")

        s2, op2, d2 = separa_disequazione(righe[2])
        p2s, p2d = valuta_espressione(s2), valuta_espressione(d2)
        if op2 != op0:
            raise ValueError(f"seed {seed}: operatore cambiato nel passaggio 2")
        kx_s, kx_d = p1s - p2s, p1d - p2d
        if kx_s != kx_d or kx_s.grado != 1 or kx_s.get(0) != 0:
            raise ValueError(f"seed {seed}: termine x comune non coerente")
        k = kx_s.get(1)
        if k == 0 or abs(k) > LIMITE_FRAZIONI:
            raise ValueError(f"seed {seed}: coefficiente k non valido")
        numeri_destra = interi_segnati(d2)
        if not any(v > 0 and -v in numeri_destra for v in numeri_destra):
            raise ValueError(f"seed {seed}: termini opposti assenti")

        s3, op3, d3 = separa_disequazione(righe[3])
        p3s, p3d = valuta_espressione(s3), valuta_espressione(d3)
        if op3 != op0 or p3s != p2s or p3d != p2d:
            raise ValueError(f"seed {seed}: passaggio 3 non equivalente")

        s4, op4, d4 = separa_disequazione(righe[4])
        p4s, p4d = valuta_espressione(s4), valuta_espressione(d4)
        coeff = p3s.get(1) - p3d.get(1)
        termine = p3d.get(0) - p3s.get(0)
        if coeff == 0:
            raise ValueError(f"seed {seed}: coefficiente finale nullo")
        if (op4 != op0 or p4s != Poly.costante(coeff) * Poly.x()
                or p4d != Poly.costante(termine)):
            raise ValueError(f"seed {seed}: passaggio 4 non equivalente")
        if abs(coeff) > LIMITE_FRAZIONI or abs(termine) > LIMITE_FRAZIONI:
            raise ValueError(f"seed {seed}: limite 40 violato nel trasporto")

        op_atteso = INVERSI[op4] if coeff < 0 else op4
        confine = Fraction(termine, coeff)
        s5, op5, _ = separa_disequazione(righe[5])
        grezza = GREZZA_RE.search(righe[5].replace(" ", ""))
        if grezza is None:
            intera = INTERA_RE.search(righe[5].replace(" ", ""))
            if intera is None:
                raise ValueError(f"seed {seed}: passaggio 5 non leggibile")
            valore5 = Fraction(int(intera.group(1)), 1)
        else:
            num, den = int(grezza.group(1)), int(grezza.group(2))
            if den == 0:
                raise ValueError(f"seed {seed}: denominatore nullo")
            massimo_grezzo = max(abs(num), abs(den))
            esito["numeri_grezzi_massimi"] = max(
                int(esito["numeri_grezzi_massimi"]), massimo_grezzo
            )
            if massimo_grezzo > LIMITE_FRAZIONI:
                raise ValueError(f"seed {seed}: frazione grezza oltre 40")
            esito["frazioni_intermedie"] = int(esito["frazioni_intermedie"]) + 1
            if math.gcd(abs(num), abs(den)) != 1:
                esito["frazioni_intermedie_non_ridotte"] = (
                    int(esito["frazioni_intermedie_non_ridotte"]) + 1
                )
            valore5 = Fraction(num, den)
        if op5 != op_atteso or s5.strip() != "x" or valore5 != confine:
            raise ValueError(f"seed {seed}: passaggio 5 non equivalente")

        s6, op6, _ = separa_disequazione(righe[6])
        intera6 = INTERA_RE.search(righe[6].replace(" ", ""))
        if intera6 is None:
            raise ValueError(f"seed {seed}: passaggio 6 non leggibile")
        valore6 = Fraction(int(intera6.group(1)), 1)
        if op6 != op_atteso or s6.strip() != "x" or valore6 != confine:
            raise ValueError(f"seed {seed}: passaggio 6 non equivalente")
        if coeff * valore6 != termine:
            raise ValueError(f"seed {seed}: soluzione non coerente")
        if valore6.denominator == 1:
            esito["soluzioni_intere"] = int(esito["soluzioni_intere"]) + 1

        for blocco_finale in (blocchi_sol[5], blocchi_sol[6]):
            for num, den in FRAZIONE_TESTO_RE.findall(plain_html(blocco_finale)):
                esito["frazioni_finali"] = int(esito["frazioni_finali"]) + 1
                if math.gcd(abs(int(num)), abs(int(den))) != 1:
                    esito["frazioni_finali_non_ridotte"] = (
                        int(esito["frazioni_finali_non_ridotte"]) + 1
                    )

        esito["operatori_iniziali"].append(op0)
        esito["operatori_finali"].append(op6)
        esito["k"].append(int(k))
        esito["coeff"].append(int(coeff))
        esito["soluzioni"].append(str(confine))
        esito["inversioni"] = int(esito["inversioni"]) + int(coeff < 0)
        finali.append((valore6, op6, ""))

    intervalli = [intervallo_di(op, valore) for valore, op, _ in finali]
    atteso = interseca(intervalli[0], intervalli[1])
    if atteso is None:
        raise ValueError(f"seed {seed}: intersezione vuota non prevista")
    testo_finale = plain_html(blocchi_sol[6]).strip()
    if "∈" in testo_finale or ";" in testo_finale:
        raise ValueError(f"seed {seed}: notazione a intervalli non prevista")
    letto = parse_finale(testo_finale)
    sx, dx, sx_chiusa, dx_chiusa = atteso
    atteso_letto = (sx, "≤" if sx_chiusa else "<", "≤" if dx_chiusa else "<", dx)
    if letto != atteso_letto:
        raise ValueError(f"seed {seed}: intersezione errata")
    if letto[0] == letto[3] or not (-3 <= letto[0] <= 3 and -3 <= letto[3] <= 3):
        raise ValueError(f"seed {seed}: estremi finali non validi")
    esito["classe_intersezione"] = classe_intersezione(atteso)
    esito["intervallo_finale"] = f"{letto[0]} {letto[1]} x {letto[2]} {letto[3]}"
    return esito


def firma_comportamento(id_es: str, dati: dict[str, object]) -> str:
    voce = next(e for e in dati["exercises"] if e["id"].endswith("." + id_es))
    funzione = ESECUTORE.funzione(JSON, voce["generator"], id_es, id_es)
    firma = hashlib.sha256()
    for seed in range(1, 21):
        random.seed(seed)
        firma.update(json.dumps(funzione(), ensure_ascii=False, sort_keys=True).encode("utf-8"))
    return firma.hexdigest()


def main() -> None:
    inizio = time.perf_counter()
    dati = json.loads(JSON.read_text(encoding="utf-8"))
    errori: list[str] = []

    services = V2Services()
    services.ricarica_librerie()
    lib = next((x for x in services.gestore.librerie if x.nome == "sistemi_disequazioni"), None)
    if lib is None or getattr(lib, "errore", None):
        errori.append(f"libreria non caricata: {getattr(lib, 'errore', None)}")
    else:
        registrati = [es.id_esercizio for livello in lib.livelli.values() for es in livello]
        if "es5" not in registrati:
            errori.append(f"es5 non registrato: {registrati}")
        else:
            es5_registrato = next(
                es for livello in lib.livelli.values() for es in livello
                if es.id_esercizio == "es5"
            )
            if es5_registrato.funzione.__name__ != "es5":
                errori.append(f"entry point errato: {es5_registrato.funzione.__name__}")

    for id_es, atteso in (
        ("es1", CODICE_ORIGINALE_SHA), ("es3", CODICE_ORIGINALE_SHA),
        ("es4", CODICE_ORIGINALE_SHA), ("es6", CODICE_ORIGINALE_SHA),
        ("es7", CODICE_ORIGINALE_SHA), ("es2", ES2_CODE_SHA),
        ("es5", ES5_CODE_SHA),
    ):
        voce = next(e for e in dati["exercises"] if e["id"].endswith("." + id_es))
        sha = hashlib.sha256(voce["generator"]["code"].encode("utf-8")).hexdigest()
        if sha != atteso:
            errori.append(f"{id_es}: codice sorgente non conforme ({sha})")

    for id_es, attesa in FIRME.items():
        ottenuta = firma_comportamento(id_es, dati)
        if ottenuta != attesa:
            errori.append(f"{id_es}: firma comportamentale modificata ({ottenuta})")

    voce_es5 = next(e for e in dati["exercises"] if e["id"].endswith(".es5"))
    es5 = ESECUTORE.funzione(JSON, voce_es5["generator"], "es5", "es5")
    statistiche: dict[str, collections.Counter] = {
        "operatori_iniziali": collections.Counter(),
        "operatori_finali": collections.Counter(),
        "coeff_segno": collections.Counter(),
        "soluzioni": collections.Counter(),
        "intersezioni": collections.Counter(),
    }
    generazioni_valide = 0
    inversioni = 0
    soluzioni_intere = 0
    frazioni_intermedie = 0
    frazioni_intermedie_non_ridotte = 0
    frazioni_finali = 0
    frazioni_finali_non_ridotte = 0
    prodotti_massimi = 0
    numeri_grezzi_massimi = 0
    k_positivi = 0
    k_negativi = 0

    for i in range(NUMERO):
        seed = SEED_BASE + i
        random.seed(seed)
        try:
            testo, soluzione = es5()
            esito = verifica_sistema(testo, soluzione, seed)
            generazioni_valide += 1
            for op in esito["operatori_iniziali"]:
                statistiche["operatori_iniziali"][op] += 1
            for op in esito["operatori_finali"]:
                statistiche["operatori_finali"][op] += 1
            for coeff in esito["coeff"]:
                statistiche["coeff_segno"]["positivo" if coeff > 0 else "negativo"] += 1
            for soluzione_testo in esito["soluzioni"]:
                statistiche["soluzioni"][soluzione_testo] += 1
            statistiche["intersezioni"][esito["classe_intersezione"]] += 1
            inversioni += int(esito["inversioni"])
            soluzioni_intere += int(esito["soluzioni_intere"])
            frazioni_intermedie += int(esito["frazioni_intermedie"])
            frazioni_intermedie_non_ridotte += int(esito["frazioni_intermedie_non_ridotte"])
            frazioni_finali += int(esito["frazioni_finali"])
            frazioni_finali_non_ridotte += int(esito["frazioni_finali_non_ridotte"])
            prodotti_massimi = max(prodotti_massimi, int(esito["prodotti_massimi"]))
            numeri_grezzi_massimi = max(numeri_grezzi_massimi, int(esito["numeri_grezzi_massimi"]))
            k_positivi += sum(1 for k in esito["k"] if k > 0)
            k_negativi += sum(1 for k in esito["k"] if k < 0)
        except Exception as exc:  # noqa: BLE001
            errori.append(f"seed {seed}: {exc}")

    durata = time.perf_counter() - inizio
    if generazioni_valide != NUMERO:
        errori.append(f"generazioni valide {generazioni_valide}/{NUMERO}")
    if prodotti_massimi > LIMITE_PRODOTTI:
        errori.append(f"prodotti fino a {prodotti_massimi} oltre 20")
    if numeri_grezzi_massimi > LIMITE_FRAZIONI:
        errori.append(f"numeri grezzi fino a {numeri_grezzi_massimi} oltre 40")
    if frazioni_finali_non_ridotte:
        errori.append(f"frazioni finali non ridotte: {frazioni_finali_non_ridotte}")
    if durata >= 60:
        errori.append(f"generazione troppo lenta: {durata:.2f}s")
    if set(statistiche["operatori_iniziali"]) != OPERATORI_INIZIALI:
        errori.append(f"operatori iniziali incompleti: {sorted(statistiche['operatori_iniziali'])}")
    if set(statistiche["operatori_finali"]) != {"<", "≤", ">", "≥"}:
        errori.append(f"operatori finali incompleti: {sorted(statistiche['operatori_finali'])}")
    if not (k_positivi and k_negativi):
        errori.append("mancano k positivi o negativi")
    if not (statistiche["coeff_segno"]["positivo"] and statistiche["coeff_segno"]["negativo"]):
        errori.append("mancano coefficienti positivi o negativi")
    if not inversioni:
        errori.append("mancano inversioni del verso")
    if not soluzioni_intere:
        errori.append("mancano soluzioni intere")
    if not frazioni_intermedie:
        errori.append("mancano frazioni intermedie mostrate")
    if set(statistiche["intersezioni"]) != {"limitata"}:
        errori.append(f"intersezioni inattese: {sorted(statistiche['intersezioni'])}")

    RISULTATI.parent.mkdir(parents=True, exist_ok=True)
    RISULTATI.write_text(
        json.dumps(
            {
                "esito": "OK" if not errori else "FALLITO",
                "generazioni": NUMERO,
                "generazioni_valide": generazioni_valide,
                "controlli": generazioni_valide * 2,
                "disequazioni_verificate": generazioni_valide * 2,
                "errori": errori,
                "inversioni": inversioni,
                "soluzioni_intere": soluzioni_intere,
                "frazioni_intermedie": frazioni_intermedie,
                "frazioni_intermedie_non_ridotte": frazioni_intermedie_non_ridotte,
                "frazioni_finali": frazioni_finali,
                "frazioni_finali_non_ridotte": frazioni_finali_non_ridotte,
                "prodotti_massimi": prodotti_massimi,
                "numeri_grezzi_massimi": numeri_grezzi_massimi,
                "k_positivi": k_positivi,
                "k_negativi": k_negativi,
                "durata_secondi": round(durata, 3),
                "statistiche": {k: dict(v) for k, v in statistiche.items()},
            },
            ensure_ascii=False,
            indent=2,
        ) + "\n",
        encoding="utf-8",
    )

    print(
        "VERIFICA_SESTA_PARTE_ES5: "
        + ("OK" if not errori else "FALLITO")
        + f" ({generazioni_valide}/{NUMERO} generazioni, {len(errori)} errori)"
    )
    for errore in errori[:10]:
        print(" -", errore)
    if errori:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
