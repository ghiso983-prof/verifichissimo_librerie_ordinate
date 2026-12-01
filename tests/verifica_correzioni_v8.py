"""Test dedicati alle correzioni richieste per V8 (radici, Delta, frazioni,
confronti numerici, tabella del segno e diagrammi del corpo libero).

Eseguibile con::

    py -3.12 tests/verifica_correzioni_v8.py

Non sostituisce ``colaudo_completo_v8.py``: verifica direttamente i
componenti corretti e gli HTML già generati da «Testa libreria».
"""

from __future__ import annotations

import re
from fractions import Fraction
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from Frazioni import confronto_numerico, interseconda_condizioni, studia_segno
from Frazioni.risolutori import Intervallo, StudioSegno
from Grafica import IntervalloGrafico, tabella_segni_insiemi
from Motore.mathml import mathml
from Motore.parser import parse

ERRORI: list[str] = []


def controlla(condizione: bool, messaggio: str) -> None:
    if not condizione:
        ERRORI.append(messaggio)


def verifica_mathml() -> None:
    def reso(testo: str) -> str:
        return mathml(parse(testo))

    radice = reso("sqrt(x+1)")
    controlla("<msqrt>" in radice and "<mi>sqrt</mi>" not in radice,
              "radice quadrata non resa come <msqrt>")
    controlla(reso("root(3, x+1)").count("<mroot>") == 1, "radice con indice non resa come <mroot>")
    controlla("<mi>&#x394;</mi>" in reso("Delta"), "Delta non reso come simbolo greco")
    sol = reso("(-b-sqrt(Delta))/(2*a)")
    controlla("<msqrt>" in sol and "<mi>&#x394;</mi>" in sol, "formula risolutiva senza Δ o radicale")
    fraz = reso("((x+2))/((x-1))")
    controlla(fraz.count("<mfrac>") == 1 and "((x" not in fraz, "parentesi doppie nella frazione")

    # Il segno di moltiplicazione è sottinteso tra coefficiente (anche
    # frazionario) e parte letterale, comprese le potenze x^n.
    for espressione in ("1/2*x", "3/4*x^2", "(1/2)*x", "2*x^3", "-1/2*x^2"):
        html = reso(espressione)
        controlla("&#x22c5;" not in html,
                  f"moltiplicazione esplicita in {espressione}: {html}")
        controlla("<mi>x</mi>" in html or "<msup>" in html,
                  f"parte letterale persa in {espressione}")
    controlla("&#x22c5;" in reso("(x+1)*(x+2)"),
              "punto di moltiplicazione rimosso tra due polinomi")
    controlla("&#x22c5;" in reso("1/2*x*y"),
              "punto di moltiplicazione rimosso tra due parti letterali")


def verifica_confronti() -> None:
    attesi = {
        ("1/2", "1", "<"): True,
        ("1/2", "1", ">"): False,
        ("1/2", "1", "<="): True,
        ("1/2", "1", ">="): False,
        ("1/2", "1/2", "<"): False,
        ("1/2", "1/2", "<="): True,
        ("1/2", "1/2", ">"): False,
        ("1/2", "1/2", ">="): True,
    }
    for (sx, dx, op), vero in attesi.items():
        soluzione = confronto_numerico(sx, dx, op).soluzione
        controlla(bool(soluzione) == vero,
                  f"{sx}{op}{dx}: atteso {'S=R' if vero else 'S=∅'}, ottenuto {soluzione}")
    studio = confronto_numerico("1/2", "1", "<", ("x≠2",))
    controlla([str(i) for i in studio.soluzione] == ["(-∞; 2)", "(2; +∞)"],
              "intersezione con x≠2 non corretta")
    # Numeratore costante nullo: non deve sollevare ZeroDivisionError.
    controlla(studia_segno("1/2-1/2", "<").confronto_numerico,
              "numeratore nullo non gestito come confronto numerico")


def verifica_tabella() -> None:
    S1 = [
        IntervalloGrafico(None, Fraction(-5)),
        IntervalloGrafico(Fraction(2), Fraction(7), False, True),
        IntervalloGrafico(Fraction(9), Fraction(12), False, True),
    ]
    S2 = [IntervalloGrafico(Fraction(5), None, False, True)]
    svg = tabella_segni_insiemi([S1, S2], nomi=["S1", "S2"]).a_svg()
    numeri = re.findall(r">(-?\d+)</text>", svg)
    controlla(numeri == ["-5", "2", "5", "7", "9", "12"], f"critici tabella: {numeri}")
    pallini = re.findall(r'<circle cx="[^"]+"[^>]*fill="([^"]+)"', svg)
    controlla(pallini == ["#ffffff", "#111111", "#111111", "#ffffff", "#111111", "#ffffff"],
              f"pallini tabella: {pallini}")
    segni = re.findall(r">([+−])</text>", svg)
    attesi = ["+", "−", "+", "+", "−", "+", "−",
              "−", "−", "−", "+", "+", "+", "+"]
    controlla(segni == attesi, f"segni tabella: {segni}")
    controlla(svg.count('stroke-width="1.100"') == 3, "linee orizzontali non sono insiemi+1")
    controlla(svg.count('stroke-width="1.000"') == 6, "linee verticali non sono 6")

    semplice = tabella_segni_insiemi(
        [[IntervalloGrafico(Fraction(5), Fraction(6))]]
    ).a_svg()
    controlla(re.findall(r">([+−])</text>", semplice) == ["−", "+", "−"],
              "segni di S=(5,6) non corretti")
    pallini_semplice = re.findall(r'<circle[^>]*fill="([^"]+)"', semplice)
    controlla(pallini_semplice == ["#ffffff", "#ffffff"],
              f"estremi di S=(5,6) non vuoti: {pallini_semplice}")


def verifica_fisica_html() -> None:
    file = ROOT / "Output" / "test_collaudo_v8_fisica.html"
    testo = file.read_text(encoding="utf-8") if file.exists() else ""
    controlla(bool(testo), "HTML fisico non generato")
    controlla("Diagramma del corpo libero" in testo,
              "manca il diagramma del corpo libero nell'HTML fisico")
    controlla("tutte le forze partono dal centro" in testo,
              "manca l'indicazione che le forze partono dal centro")
    controlla("non è una forza" in testo,
              "l'accelerazione non è distinta dalle forze")


def main() -> int:
    verifica_mathml()
    verifica_confronti()
    verifica_tabella()
    verifica_fisica_html()
    if ERRORI:
        print("VERIFICA_CORREZIONI_V8: FALLITA")
        for errore in ERRORI:
            print("- " + errore)
        return 1
    print("VERIFICA_CORREZIONI_V8: OK (MathML, confronti, tabella, FBD)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
