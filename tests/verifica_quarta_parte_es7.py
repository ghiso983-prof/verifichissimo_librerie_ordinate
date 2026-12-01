"""Collaudo permanente della quarta parte: generatore es7().

Verifica in modo indipendente la struttura della disequazione generata,
l'equivalenza di tutti i passaggi, la cancellazione dei termini di secondo
grado, la correttezza della soluzione, la sostituzione nel sistema originario,
la riduzione della frazione finale, la terminazione e la non regressione di
es1()-es6(). Il riferimento matematico non usa il codice del generatore.

Eseguibile con::

    python -B tests/verifica_quarta_parte_es7.py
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
JSON = ROOT / "Dati" / "Librerie" / "Matematica" / "Numeri casuali" / "disequazioni_primo.json"
RISULTATI = ROOT / "tests" / "risultati" / "verifica_quarta_parte_es7.json"

from Configurazione.librerie_json import ESECUTORE  # noqa: E402

CODICE_ORIGINALE_SHA = "128235b94bd5f1b7e7b40b857320106dac723bc38c1d3a27aab955e466642336"
ES7_CODE_SHA = "6889c9af28b7a47ade5ab5fcc1ef381753956b79e0beb8ee31f20a30e9d79657"
FIRME = {
    "es1": "7120b49ca28a3d0354c03e0bff43ab4c1f98e037a243ee3c7f4f91f4078507c5",
    "es2": "16dfddb06a94f14a3633b413c36f85b9ce5a3e5b99a24d876593c797fead3590",
    "es3": "07c1c1343ffab784b550e1330dda9ce70f56e6a85e9447312b84d426a4ca6b84",
    "es4": "5cfba1fdcaf346deed30507ae79eed305e4bf0bec00ea8643fe7f87904d603c3",
    "es5": "cbfd64de5406736712ddba2888ca9ecec401ad96d0ffaa4b2c52808d6e9d1865",
    "es6": "f72a799f32cb26ac1b9c2c62cb9fd5ad64411e586d62a20e528faf16a46cff6b",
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

    testo = re.sub(
        r"<msup><mi>x</mi><mn>(\d+)</mn></msup>",
        r"x^\1",
        testo,
    )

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

    def __pow__(self, esponente: int) -> "Poly":
        if not isinstance(esponente, int) or esponente < 0 or esponente > 4:
            raise ValueError("Esponente non supportato")
        out = Poly.costante(1)
        for _ in range(esponente):
            out = out * self
        return out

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
    out = re.sub(r"(?<=\d)\*\*", "**", out)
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
            if isinstance(nodo.op, ast.Pow):
                if not isinstance(nodo.right, ast.Constant) or not isinstance(nodo.right.value, int):
                    raise ValueError("Esponente non costante")
                return sinistra ** nodo.right.value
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
    """Rileva una frazione finale rappresentata senza riduzione."""
    pulito = testo.replace(" ", "").replace("(", "").replace(")", "")
    trovato = re.fullmatch(r"x[<>≤≥](-?)(\d+)/(\d+)", pulito)
    if trovato is None:
        return False
    num = int(trovato.group(2))
    den = int(trovato.group(3))
    return den > 0 and math.gcd(num, den) != 1


# ---------------------------------------------------------------------------
# Verifica di un singolo esercizio
# ---------------------------------------------------------------------------

def verifica_esercizio(testo: object, soluzione: object, seed: int) -> dict[str, object]:
    righe = [r.strip() for r in str(soluzione).split("<br>\n") if r.strip()]
    if len(righe) != 7:
        raise ValueError(f"seed {seed}: passaggi {len(righe)} invece di 7")

    righe = [plain_html(r) for r in righe]
    testo_plain = plain_html(testo)
    sin_testo, op0, des_testo = separa_disequazione(testo_plain)
    if op0 not in OPERATORI:
        raise ValueError(f"seed {seed}: operatore iniziale {op0!r}")

    p0s, p0d = valuta_espressione(sin_testo), valuta_espressione(des_testo)
    if p0s.get(2) != 1 or p0d.get(2) != 1 or max(p0s.grado, p0d.grado) > 2:
        raise ValueError(f"seed {seed}: cancellatione x² non conforme {p0s} {p0d}")

    differenza = p0s - p0d
    K, N = differenza.get(1), -differenza.get(0)
    if K == 0:
        raise ValueError(f"seed {seed}: sistema degenere K=0")
    op_finale = INVERSI[op0] if K < 0 else op0

    # 1. Sviluppo dei prodotti dentro le parentesi
    sin1, op1, des1 = separa_disequazione(righe[0])
    if op1 != op0 or valuta_espressione(sin1) != p0s or valuta_espressione(des1) != p0d:
        raise ValueError(f"seed {seed}: sviluppo non equivalente")

    # 2. Svolgiamo le moltiplicazioni
    sin2, op2, des2 = separa_disequazione(righe[1])
    if op2 != op0 or valuta_espressione(sin2) != p0s or valuta_espressione(des2) != p0d:
        raise ValueError(f"seed {seed}: riduzione non equivalente")

    # 3. Riduzione dei termini simili (x² ancora presente)
    sin3, op3, des3 = separa_disequazione(righe[2])
    p3s, p3d = valuta_espressione(sin3), valuta_espressione(des3)
    if (op3 != op0 or p3s.get(2) != 1 or p3d.get(2) != 1
            or p3s != p0s or p3d != p0d):
        raise ValueError(f"seed {seed}: riduzione non equivalente")

    # 4. Cancellazione dei termini di secondo grado
    sin4, op4, des4 = separa_disequazione(righe[3])
    p4s, p4d = valuta_espressione(sin4), valuta_espressione(des4)
    if (op4 != op0 or p4s.get(2) != 0 or p4d.get(2) != 0
            or p4s.get(1) != p0s.get(1) or p4s.get(0) != p0s.get(0)
            or p4d.get(1) != p0d.get(1) or p4d.get(0) != p0d.get(0)):
        raise ValueError(f"seed {seed}: cancellazione x² errata")

    # 5. Trasporto dei termini
    sin5, op5, des5 = separa_disequazione(righe[4])
    if (op5 != op0 or valuta_espressione(sin5) != Poly.costante(K) * Poly.x()
            or valuta_espressione(des5) != Poly.costante(N)):
        raise ValueError(f"seed {seed}: trasporto errato")

    # 6. Divisione per K
    sin5, op5, des5 = separa_disequazione(righe[5])
    atteso_sin5 = Poly.costante(K) * Poly.x() / Poly.costante(K)
    atteso_des5 = Poly.costante(N) / Poly.costante(K)
    if (op5 != op_finale or valuta_espressione(sin5) != atteso_sin5
            or valuta_espressione(des5) != atteso_des5):
        raise ValueError(f"seed {seed}: divisione inversa errata")

    # 7. Soluzione finale
    sin6, op6, des6 = separa_disequazione(righe[6])
    valore_finale = valuta_espressione(des6)
    if (op6 != op_finale or valuta_espressione(sin6) != Poly.x()
            or valore_finale != Poly.costante(Fraction(N, K))):
        raise ValueError(f"seed {seed}: soluzione finale errata")
    ridotta = not frazione_non_ridotta(righe[6])

    confine = Fraction(N, K)
    for punto in (confine - 1, confine, confine + 1):
        originale = verifica_segno(op0, p0s.valuta(punto), p0d.valuta(punto))
        finale = verifica_segno(op6, punto, confine)
        if originale != finale:
            raise ValueError(
                f"seed {seed}: sostituzione in x={punto} non coerente"
            )

    return {
        "operatore_iniziale": op0,
        "operatore_finale": op6,
        "K": int(K),
        "N": int(N),
        "soluzione": str(confine),
        "soluzione_intera": confine.denominator == 1,
        "inversione": K < 0,
        "frazione_ridotta": ridotta,
        "frazione_finale": "/" in righe[6],
    }


# ---------------------------------------------------------------------------

def firma_comportamento(id_es: str, dati: dict[str, object]) -> str:
    voce = next(e for e in dati["exercises"] if e["id"].endswith("." + id_es))
    funzione = ESECUTORE.funzione(JSON, voce["generator"], id_es, id_es)
    firma = hashlib.sha256()
    for seed in range(1, 21):
        random.seed(seed)
        risultato = funzione()
        firma.update(
            json.dumps(risultato, ensure_ascii=False, sort_keys=True).encode("utf-8")
        )
    return firma.hexdigest()


def main() -> None:
    inizio = time.perf_counter()
    dati = json.loads(JSON.read_text(encoding="utf-8"))
    errori: list[str] = []

    for id_es in ("es1", "es2", "es3", "es4", "es5"):
        voce = next(e for e in dati["exercises"] if e["id"].endswith("." + id_es))
        sha = hashlib.sha256(voce["generator"]["code"].encode("utf-8")).hexdigest()
        if sha != CODICE_ORIGINALE_SHA:
            errori.append(f"{id_es}: codice sorgente modificato ({sha})")

    voce_es7 = next(e for e in dati["exercises"] if e["id"].endswith(".es7"))
    sha_es7 = hashlib.sha256(voce_es7["generator"]["code"].encode("utf-8")).hexdigest()
    if sha_es7 != ES7_CODE_SHA:
        errori.append(f"es7: codice sorgente non conforme ({sha_es7})")

    for id_es, attesa in FIRME.items():
        ottenuta = firma_comportamento(id_es, dati)
        if ottenuta != attesa:
            errori.append(f"{id_es}: firma comportamentale modificata ({ottenuta})")

    es7 = ESECUTORE.funzione(JSON, voce_es7["generator"], "es7", "es7")
    statistiche: dict[str, collections.Counter] = {
        "operatori_iniziali": collections.Counter(),
        "operatori_finali": collections.Counter(),
        "soluzioni": collections.Counter(),
        "K": collections.Counter(),
        "N": collections.Counter(),
    }
    generazioni_valide = 0
    inversioni = 0
    soluzioni_intere = 0
    frazioni_finali = 0
    non_ridotte: list[tuple[int, str]] = []
    k_positivi = 0
    k_negativi = 0
    n_nulli = 0

    for i in range(NUMERO):
        seed = SEED_BASE + i
        random.seed(seed)
        try:
            testo, soluzione = es7()
            esito = verifica_esercizio(testo, soluzione, seed)
            generazioni_valide += 1
            statistiche["operatori_iniziali"][esito["operatore_iniziale"]] += 1
            statistiche["operatori_finali"][esito["operatore_finale"]] += 1
            statistiche["soluzioni"][esito["soluzione"]] += 1
            statistiche["K"][esito["K"]] += 1
            statistiche["N"][esito["N"]] += 1
            inversioni += int(esito["inversione"])
            soluzioni_intere += int(esito["soluzione_intera"])
            frazioni_finali += int(esito["frazione_finale"])
            k_positivi += int(esito["K"] > 0)
            k_negativi += int(esito["K"] < 0)
            n_nulli += int(esito["N"] == 0)
            if not esito["frazione_ridotta"]:
                righe = [plain_html(r) for r in str(soluzione).split("<br>\n") if r.strip()]
                non_ridotte.append((seed, righe[-1]))
        except Exception as exc:  # noqa: BLE001 - il test deve segnalare tutto
            errori.append(f"seed {seed}: {exc}")

    durata = time.perf_counter() - inizio
    if generazioni_valide != NUMERO:
        errori.append(f"generazioni valide {generazioni_valide}/{NUMERO}")
    if non_ridotte:
        errori.append(f"frazioni finali non ridotte: {len(non_ridotte)}")
    if durata >= 30:
        errori.append(f"generazione troppo lenta: {durata:.2f}s")
    if set(statistiche["operatori_iniziali"]) != OPERATORI:
        errori.append(f"operatori incompleti: {sorted(statistiche['operatori_iniziali'])}")
    if not (k_positivi and k_negativi):
        errori.append("mancano casi con K positivo o negativo")
    if not n_nulli:
        errori.append("manca il caso N=0")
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
                "errori": errori,
                "inversioni": inversioni,
                "soluzioni_intere": soluzioni_intere,
                "frazioni_finali": frazioni_finali,
                "frazioni_non_ridotte": len(non_ridotte),
                "k_positivi": k_positivi,
                "k_negativi": k_negativi,
                "n_nulli": n_nulli,
                "durata_secondi": round(durata, 3),
                "statistiche": {k: dict(v) for k, v in statistiche.items()},
            },
            ensure_ascii=False,
            indent=2,
        ) + "\n",
        encoding="utf-8",
    )

    print(
        "VERIFICA_QUARTA_PARTE_ES7: "
        + ("OK" if not errori else "FALLITO")
        + f" ({generazioni_valide}/{NUMERO} generazioni, {len(errori)} errori)"
    )
    for errore in errori[:10]:
        print(" -", errore)
    if errori:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
