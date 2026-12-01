"""Collaudo permanente della quinta parte: generatore ea.es2.

Verifica in modo indipendente la struttura del sistema, i tre passaggi
mostrati, i limiti numerici, le singole soluzioni, l'intersezione, la riduzione
delle frazioni finali, la terminazione e la non regressione degli altri
generatori della libreria. Il riferimento matematico non usa il codice del
generatore.

Eseguibile con::

    python -B tests/verifica_quinta_parte_es2.py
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
RISULTATI = ROOT / "tests" / "risultati" / "verifica_quinta_parte_es2.json"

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

SEED_BASE = 1
NUMERO = 200
OPERATORI = {"<", ">", "≤", "≥"}
INVERSI = {"<": ">", ">": "<", "≤": "≥", "≥": "≤"}


# ---------------------------------------------------------------------------
# Parsing del MathML
# ---------------------------------------------------------------------------

def plain_html(valore: object) -> str:
    testo = str(valore)

    def frazione(match: re.Match[str]) -> str:
        interno = match.group(1)
        interno = interno.replace("</mrow><mrow>", "/")
        interno = re.sub(r"</mn><mn>", "/", interno)
        return "(" + interno + ")"

    testo = re.sub(r"<mfrac>(.*?)</mfrac>", frazione, testo, flags=re.S)
    testo = re.sub(r"<[^>]+>", "", testo)
    for entita, simbolo in (
        ("&minus;", "-"), ("&lt;", "<"), ("&gt;", ">"),
        ("&le;", "≤"), ("&ge;", "≥"), ("&plus;", "+"),
    ):
        testo = testo.replace(entita, simbolo)
    return html.unescape(testo)


def separa_disequazione(testo: str) -> tuple[str, str, str]:
    trovato = re.fullmatch(r"(?P<sin>.*?)(?P<op>[<>≤≥])(?P<des>.*)", testo.strip(), flags=re.S)
    if trovato is None:
        raise ValueError(f"Disequazione non riconosciuta: {testo!r}")
    return trovato.group("sin"), trovato.group("op"), trovato.group("des")


def blocchi(valore: object) -> list[str]:
    return [parte.strip() for parte in str(valore).split("<br>\n") if parte.strip()]


def righe_blocco(blocco: str) -> list[str]:
    righe: list[str] = []
    for riga in re.finditer(r"<mtr>(.*?)</mtr>", blocco, flags=re.S):
        cella = re.search(r"<mtd>(.*?)</mtd>", riga.group(1), flags=re.S)
        if cella is None:
            raise ValueError("Cella <mtd> mancante in una riga del sistema")
        righe.append(plain_html(cella.group(1)).strip())
    return righe


# ---------------------------------------------------------------------------
# Polinomi esatti e valutazione AST
# ---------------------------------------------------------------------------

class Poly:
    """Polinomio in x con coefficienti Fraction."""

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

    def __truediv__(self, altro: "Poly") -> "Poly":
        if altro.grado != 0 or altro.get(0) == 0:
            raise ValueError("Divisione polinomiale non supportata")
        divisore = altro.get(0)
        return Poly({g: v / divisore for g, v in self.c.items()})

    def valuta(self, x: Fraction) -> Fraction:
        return sum((v * x ** g for g, v in self.c.items()), Fraction(0))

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
            if isinstance(nodo.op, ast.Div):
                return sinistra / destra
            raise ValueError("Operatore binario non supportato")
        raise ValueError(f"Nodo AST non supportato: {type(nodo).__name__}")

    try:
        return visita(ast.parse(espressione, mode="eval"))
    except Exception as exc:  # noqa: BLE001
        raise ValueError(f"Espressione non valida {testo!r} -> {espressione!r}: {exc}") from exc


def verifica_segno(op: str, sinistra: Fraction, destra: Fraction) -> bool:
    if op == "<":
        return sinistra < destra
    if op == ">":
        return sinistra > destra
    if op == "≤":
        return sinistra <= destra
    return sinistra >= destra


def frazione_non_ridotta(testo: str) -> bool:
    pulito = testo.replace(" ", "").replace("(", "").replace(")", "")
    trovato = re.fullmatch(r"x[<>≤≥](-?)(\d+)/(\d+)", pulito)
    if trovato is None:
        return False
    num = int(trovato.group(2))
    den = int(trovato.group(3))
    return den > 0 and math.gcd(num, den) != 1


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
        return (sx, dx, sx_chiusa, dx_chiusa)
    if sx == dx and sx_chiusa and dx_chiusa:
        return (sx, dx, True, True)
    return None


def classe_intersezione(intervallo) -> str:
    if intervallo is None:
        return "vuota"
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
    if len(blocchi_sol) != 3:
        raise ValueError(f"seed {seed}: {len(blocchi_sol)} passaggi invece di 3")

    righe_testo = righe_blocco(blocchi_testo[0])
    passaggi = [righe_blocco(blocco) for blocco in blocchi_sol]
    if len(righe_testo) != 2 or any(len(p) != 2 for p in passaggi):
        raise ValueError(f"seed {seed}: il sistema non ha 2 righe per passaggio")

    operatori_iniziali: list[str] = []
    operatori_finali: list[str] = []
    Ks: list[Fraction] = []
    Ns: list[Fraction] = []
    confini: list[Fraction] = []
    inversioni = 0
    soluzioni_intere = 0
    frazioni_finali = 0
    non_ridotte: list[str] = []
    originali: list[tuple[str, Poly, Poly]] = []
    intervalli: list = []

    for indice in range(2):
        sin0s, op0, des0s = separa_disequazione(righe_testo[indice])
        if op0 not in OPERATORI:
            raise ValueError(f"seed {seed}: operatore iniziale {op0!r}")
        p0s, p0d = valuta_espressione(sin0s), valuta_espressione(des0s)
        if max(p0s.grado, p0d.grado) > 1:
            raise ValueError(f"seed {seed}: disequazione non lineare")

        K = p0s.get(1) - p0d.get(1)
        N = -(p0s.get(0) - p0d.get(0))
        if K == 0:
            raise ValueError(f"seed {seed}: coefficiente K nullo")
        op_finale = INVERSI[op0] if K < 0 else op0

        # Passaggio 1: termini in x a sinistra, termini noti a destra.
        sin1s, op1, des1s = separa_disequazione(passaggi[0][indice])
        if (op1 != op0 or valuta_espressione(sin1s) != Poly.costante(K) * Poly.x()
                or valuta_espressione(des1s) != Poly.costante(N)):
            raise ValueError(f"seed {seed}: passaggio 1 non equivalente")

        # Passaggio 2: Kx op N.
        sin2s, op2, des2s = separa_disequazione(passaggi[1][indice])
        if (op2 != op0 or valuta_espressione(sin2s) != Poly.costante(K) * Poly.x()
                or valuta_espressione(des2s) != Poly.costante(N)):
            raise ValueError(f"seed {seed}: passaggio 2 non equivalente")

        # Passaggio 3: x op_finale N/K, con frazione ridotta.
        riga3 = passaggi[2][indice]
        sin3s, op3, des3s = separa_disequazione(riga3)
        confine = Fraction(N, K)
        if (op3 != op_finale or valuta_espressione(sin3s) != Poly.x()
                or valuta_espressione(des3s) != Poly.costante(confine)):
            raise ValueError(f"seed {seed}: passaggio 3 non equivalente")
        if frazione_non_ridotta(riga3):
            non_ridotte.append(riga3)
        if "/" in riga3:
            frazioni_finali += 1

        # Limiti numerici: N/K prima della riduzione e numeri scritti.
        if abs(N) > 40 or abs(K) > 40 or abs(confine.numerator) > 40 or abs(confine.denominator) > 40:
            raise ValueError(f"seed {seed}: limite 40 violato")
        numeri = [int(v) for v in re.findall(r"(?<!\d)\d+", sin0s + " " + des0s)]
        if any(v > 20 for v in numeri):
            raise ValueError(f"seed {seed}: valore scritto > 20")

        for punto in (confine - 1, confine, confine + 1, confine - Fraction(1, 2), confine + Fraction(1, 2)):
            originale = verifica_segno(op0, p0s.valuta(punto), p0d.valuta(punto))
            finale = verifica_segno(op3, punto, confine)
            if originale != finale:
                raise ValueError(f"seed {seed}: sostituzione non coerente in x={punto}")

        operatori_iniziali.append(op0)
        operatori_finali.append(op3)
        Ks.append(K)
        Ns.append(N)
        confini.append(confine)
        inversioni += int(K < 0)
        soluzioni_intere += int(confine.denominator == 1)
        originali.append((op0, p0s, p0d))
        intervalli.append(intervallo_di(op3, confine))

    intersezione = interseca(intervalli[0], intervalli[1])
    punti = set()
    for confine in confini:
        for delta in (-1, Fraction(-1, 2), 0, Fraction(1, 2), 1):
            punti.add(confine + delta)
    if len(confini) == 2:
        punti.add((confini[0] + confini[1]) / 2)
    punti.update({min(confini) - 10, max(confini) + 10})
    for punto in sorted(punti):
        soddisfa_originali = all(
            verifica_segno(op, ps.valuta(punto), pd.valuta(punto))
            for op, ps, pd in originali
        )
        soddisfa_finali = all(
            verifica_segno(operatori_finali[i], punto, confini[i]) for i in range(2)
        )
        if soddisfa_originali != soddisfa_finali:
            raise ValueError(f"seed {seed}: intersezione non coerente in x={punto}")

    return {
        "operatori_iniziali": operatori_iniziali,
        "operatori_finali": operatori_finali,
        "K": [int(v) for v in Ks],
        "N": [int(v) for v in Ns],
        "soluzioni": [str(v) for v in confini],
        "soluzioni_intere": soluzioni_intere,
        "frazioni_finali": frazioni_finali,
        "frazioni_non_ridotte": non_ridotte,
        "inversioni": inversioni,
        "classe_intersezione": classe_intersezione(intersezione),
    }


# ---------------------------------------------------------------------------

def firma_comportamento(id_es: str, dati: dict[str, object]) -> str:
    voce = next(e for e in dati["exercises"] if e["id"].endswith("." + id_es))
    funzione = ESECUTORE.funzione(JSON, voce["generator"], id_es, id_es)
    firma = hashlib.sha256()
    for seed in range(1, 21):
        random.seed(seed)
        firma.update(
            json.dumps(funzione(), ensure_ascii=False, sort_keys=True).encode("utf-8")
        )
    return firma.hexdigest()


def main() -> None:
    inizio = time.perf_counter()
    dati = json.loads(JSON.read_text(encoding="utf-8"))
    errori: list[str] = []

    # Caricamento reale e registrazione della libreria.
    services = V2Services()
    lib = next((x for x in services.gestore.librerie if x.nome == "sistemi_disequazioni"), None)
    if lib is None or getattr(lib, "errore", None):
        errori.append(f"libreria non caricata: {getattr(lib, 'errore', None)}")
    else:
        registrati = [es.id_esercizio for livello in lib.livelli.values() for es in livello]
        if "es2" not in registrati:
            errori.append(f"es2 non registrato: {registrati}")
        else:
            es2_registrato = next(
                es for livello in lib.livelli.values() for es in livello if es.id_esercizio == "es2"
            )
            if es2_registrato.funzione.__name__ != "es2":
                errori.append(f"entry point errato: {es2_registrato.funzione.__name__}")

    # Codice sorgente e firme comportamentali.
    for id_es, atteso in (
        ("es1", CODICE_ORIGINALE_SHA), ("es3", CODICE_ORIGINALE_SHA),
        ("es4", CODICE_ORIGINALE_SHA), ("es5", ES5_CODE_SHA),
        ("es6", CODICE_ORIGINALE_SHA), ("es7", CODICE_ORIGINALE_SHA),
        ("es2", ES2_CODE_SHA),
    ):
        voce = next(e for e in dati["exercises"] if e["id"].endswith("." + id_es))
        sha = hashlib.sha256(voce["generator"]["code"].encode("utf-8")).hexdigest()
        if sha != atteso:
            errori.append(f"{id_es}: codice sorgente non conforme ({sha})")

    for id_es, attesa in FIRME.items():
        ottenuta = firma_comportamento(id_es, dati)
        if ottenuta != attesa:
            errori.append(f"{id_es}: firma comportamentale modificata ({ottenuta})")

    voce_es2 = next(e for e in dati["exercises"] if e["id"].endswith(".es2"))
    es2 = ESECUTORE.funzione(JSON, voce_es2["generator"], "es2", "es2")
    statistiche: dict[str, collections.Counter] = {
        "operatori_iniziali": collections.Counter(),
        "operatori_finali": collections.Counter(),
        "K_segno": collections.Counter(),
        "soluzioni": collections.Counter(),
        "intersezioni": collections.Counter(),
    }
    generazioni_valide = 0
    inversioni = 0
    soluzioni_intere = 0
    frazioni_finali = 0
    non_ridotte: list[tuple[int, str]] = []
    k_positivi = 0
    k_negativi = 0
    intersezioni_vuote = 0
    intersezioni_non_vuote = 0

    for i in range(NUMERO):
        seed = SEED_BASE + i
        random.seed(seed)
        try:
            testo, soluzione = es2()
            esito = verifica_sistema(testo, soluzione, seed)
            generazioni_valide += 1
            for op in esito["operatori_iniziali"]:
                statistiche["operatori_iniziali"][op] += 1
            for op in esito["operatori_finali"]:
                statistiche["operatori_finali"][op] += 1
            for k in esito["K"]:
                statistiche["K_segno"]["positivo" if k > 0 else "negativo"] += 1
            for soluzione_testo in esito["soluzioni"]:
                statistiche["soluzioni"][soluzione_testo] += 1
            statistiche["intersezioni"][esito["classe_intersezione"]] += 1
            inversioni += int(esito["inversioni"])
            soluzioni_intere += int(esito["soluzioni_intere"])
            frazioni_finali += int(esito["frazioni_finali"])
            k_positivi += sum(1 for k in esito["K"] if k > 0)
            k_negativi += sum(1 for k in esito["K"] if k < 0)
            intersezioni_vuote += int(esito["classe_intersezione"] == "vuota")
            intersezioni_non_vuote += int(esito["classe_intersezione"] != "vuota")
            for riga in esito["frazioni_non_ridotte"]:
                non_ridotte.append((seed, riga))
        except Exception as exc:  # noqa: BLE001 - il test deve segnalare tutto
            errori.append(f"seed {seed}: {exc}")

    durata = time.perf_counter() - inizio
    if generazioni_valide != NUMERO:
        errori.append(f"generazioni valide {generazioni_valide}/{NUMERO}")
    if non_ridotte:
        errori.append(f"frazioni finali non ridotte: {len(non_ridotte)}")
    if durata >= 60:
        errori.append(f"generazione troppo lenta: {durata:.2f}s")
    if set(statistiche["operatori_iniziali"]) != OPERATORI:
        errori.append(f"operatori incompleti: {sorted(statistiche['operatori_iniziali'])}")
    if not (k_positivi and k_negativi):
        errori.append("mancano K positivi o negativi")
    if not (intersezioni_vuote and intersezioni_non_vuote):
        errori.append("mancano intersezioni vuote o non vuote")
    if not soluzioni_intere:
        errori.append("mancano soluzioni intere")
    if not frazioni_finali:
        errori.append("mancano soluzioni frazionarie")

    RISULTATI.parent.mkdir(parents=True, exist_ok=True)
    RISULTATI.write_text(
        json.dumps(
            {
                "esito": "OK" if not errori else "FALLITO",
                "generazioni": NUMERO,
                "generazioni_valide": generazioni_valide,
                "disequazioni_verificate": generazioni_valide * 2,
                "errori": errori,
                "inversioni": inversioni,
                "soluzioni_intere": soluzioni_intere,
                "frazioni_finali": frazioni_finali,
                "frazioni_non_ridotte": len(non_ridotte),
                "k_positivi": k_positivi,
                "k_negativi": k_negativi,
                "intersezioni_vuote": intersezioni_vuote,
                "intersezioni_non_vuote": intersezioni_non_vuote,
                "durata_secondi": round(durata, 3),
                "statistiche": {k: dict(v) for k, v in statistiche.items()},
            },
            ensure_ascii=False,
            indent=2,
        ) + "\n",
        encoding="utf-8",
    )

    print(
        "VERIFICA_QUINTA_PARTE_ES2: "
        + ("OK" if not errori else "FALLITO")
        + f" ({generazioni_valide}/{NUMERO} generazioni, {len(errori)} errori)"
    )
    for errore in errori[:10]:
        print(" -", errore)
    if errori:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
