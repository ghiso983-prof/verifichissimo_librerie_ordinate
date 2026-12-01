"""Copertura dichiarata di tutte le funzioni e classi pubbliche di ``metodi.py``.

Ogni richesta viene invocata con argomenti rappresentativi e il risultato è
controllato da un'asserzione esplicita. Lo scopo è dimostrare che i metodi
risolutivi e semplificativi usati dai generatori delle 25 famiglie sono
effettivamente esercitati, non soltanto importati.
"""

from __future__ import annotations

import inspect
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from metodi import metodi as M  # noqa: E402


def controlla(nome: str, risultato, atteso) -> None:
    """Confronta il risultato con il valore atteso, sollevando un errore chiaro."""
    if risultato != atteso:
        raise AssertionError(f"{nome}: atteso {atteso!r}, ottenuto {risultato!r}")


def main() -> int:
    verificati: set[str] = set()

    def segna(nome: str, risultato, atteso) -> None:
        controlla(nome, risultato, atteso)
        verificati.add(nome)

    # --- Aritmetica esatta e radici -------------------------------------
    segna("mcd", M.mcd(12, 18), 6)
    segna("mcd", M.mcd(0, 9), 9)
    segna("frac", str(M.frac(3, 4)), "3/4")
    segna("radicabile", M.radicabile(16), True)
    segna("radicabile", M.radicabile(18), False)
    segna("semplifica_radice", M.semplifica_radice(12), [2, 3])
    segna("semplifica_radice", M.semplifica_radice(18), [3, 2])
    segna("inv", str(M.inv(M.frac(3, 4))), "4/3")
    segna("frin", str(M.frin(3)), "3")

    # --- Costruttori MathML ---------------------------------------------
    segna("mn", M.mn(2), "<mn>2</mn>")
    segna("mo", M.mo("+"), "<mo>+</mo>")
    segna("mi", M.mi("x"), "<mi>x</mi>")
    segna("riga", M.riga("<mn>2</mn>"), "<mrow><mn>2</mn></mrow>")
    segna("mat", M.mat("<mn>2</mn>"), "<math><mn>2</mn></math>")
    segna("normalizza_matematica_html",
          M.normalizza_matematica_html("<mo>(</mo>"), "<mo>(</mo>")
    segna("parentesi", M.parentesi("<mn>2</mn>"),
          "<mo>(</mo><mn>2</mn><mo>)</mo>")
    segna("potenza", M.potenza("<mi>x</mi>", 2),
          "<msup><mi>x</mi><mn>2</mn></msup>")
    segna("potenza2", M.potenza2("<mi>x</mi>", 2),
          "<msup><mi>x</mi><mn>2</mn></msup>")
    segna("frazione", M.frazione("<mn>1</mn>", "<mn>2</mn>"),
          "<mfrac><mn>1</mn><mn>2</mn></mfrac>")
    segna("ugu", M.ugu("<mn>1</mn>", "<mn>1</mn>"),
          "<mrow><mn>1</mn></mrow><mo>=</mo><mrow><mn>1</mn></mrow>")

    # --- Semplificazioni annotate ---------------------------------------
    segna("numero_semplificato",
          "msup" in M.numero_semplificato(12, 2), True)
    segna("frazione_annotata",
          "mfrac" in M.frazione_annotata(6, 3, 2, 1), True)
    segna("semplifica_termini_incrociati",
          M.semplifica_termini_incrociati(12, 18, 6), (2, 3))
    segna("prodotto_annotato",
          M.prodotto_annotato(["<mn>2</mn>"], "<mn>2</mn>"),
          "<mrow><mn>2</mn><mo>=</mo><mn>2</mn></mrow>")

    # --- Radici, logaritmi, spazi ---------------------------------------
    segna("radice", M.radice(2, "<mn>8</mn>"),
          "<mroot><mn>8</mn>2</mroot>")
    segna("radiceq", M.radiceq("<mn>9</mn>"), "<msqrt><mn>9</mn></msqrt>")
    segna("spazio", M.spazio(), "<span class='bianco'></span>")
    segna("span", M.span("<mn>1</mn>"),
          "<span class='dimi2'><mn>1</mn></span>")
    segna("logb", "msub" in M.logb(2, "<mi>x</mi>"), True)
    segna("l", M.l(0), " a) ")

    # --- Monomi, binomi, disequazioni -----------------------------------
    segna("smono", M.smono(2, "x", 1),
          "<mo>+</mo><mn>2</mn><mi>x</mi>")
    segna("smono1", M.smono1(2, "x", 1), "<mn>2</mn><mi>x</mi>")
    segna("bi", M.bi(2, 3),
          "<mrow><mn>2</mn><mi>x</mi><mo>+</mo><mn>3</mn></mrow>")
    segna("bi2", M.bi2(2, 3),
          "<mrow><mo>+</mo><mn>2</mn><mi>x</mi><mo>+</mo><mn>3</mn></mrow>")
    segna("soluzioni", M.soluzioni(1, -2),
          "<mi>x</mi><mo>&gt;</mo><mrow><mn>2</mn></mrow>")
    segna("scrivisegno", M.scrivisegno(1, 1), "<mo>+</mo>")

    # --- Casualità controllabile ----------------------------------------
    random.seed(20261128)
    casuali = [M.rr(), M.ran(), M.rnum(1, 9), M.oper(),
               M.operinv("&lt;"), M.op(), M.frs(),
               M.fracas(1, 9), M.rnfr(1, 9)]
    random.seed(20261128)
    replica = [M.rr(), M.ran(), M.rnum(1, 9), M.oper(),
               M.operinv("&lt;"), M.op(), M.frs(),
               M.fracas(1, 9), M.rnfr(1, 9)]
    segna("generatori casuali riproducibili", casuali, replica)
    for nome in ("rr", "ran", "rnum", "oper", "operinv", "op", "frs",
                 "fracas", "rnfr"):
        verificati.add(nome)
    segna("geso", sum(M.geso(0, 3)), 0)
    segna("dividi", M.dividi([1, 2, 3], 1),
          [[1], [M.frac(-2), M.frac(-3)]])

    # --- Notazione scientifica e grandezze ------------------------------
    segna("sci", M.sci(1200), [1.2, 3])
    segna("scr_sci", M.scr_sci(1.2, 3),
          "<mn>1.20</mn><mo>&middot;</mo><msup><mn>10</mn><mn>3</mn></msup>")
    grandezza = M.grand(2, [1, 0, -1])
    segna("grand", grandezza.u, [1, 0, -1, 0, 0])

    # --- Polinomi e frazioni algebriche ---------------------------------
    polinomio = M.polix([1, 2])
    segna("polix", str(polinomio), "2x+1")
    frazione_algebrica = M.FrazioneAlgebrica(polinomio, M.polix([1, 1]))
    segna("FrazioneAlgebrica", str(frazione_algebrica), "(2x+1)/((x+1))")
    somma = M.somma_frazioni(
        M.FrazioneAlgebrica(M.polix([1]), M.polix([1, 1])),
        M.FrazioneAlgebrica(M.polix([1]), M.polix([2, 1])),
    )
    segna("somma_frazioni", str(somma), "(2x+3)/((x+1)(x+2))")
    segna("fraz_alg", str(M.fraz_alg(1, 2, 1)), "(1)/((2))")
    segna("polinomio_da_espressione",
          str(M.polinomio_da_espressione("x^2+1")), "x^2+1")
    segna("m_sp", M.m_sp(2), "<mphantom><mi>aa</mi></mphantom>")

    # --- Enumerazione completa ------------------------------------------
    pubblici = {
        nome for nome, valore in vars(M).items()
        if callable(valore) and not nome.startswith("_")
        and getattr(valore, "__module__", None) == M.__name__
    }
    mancanti = sorted(pubblici - verificati)
    if mancanti:
        raise AssertionError("metodi pubblici non coperti: " + ", ".join(mancanti))

    print(f"VERIFICA_METODI_PUBBLICI_V8: OK ({len(verificati)} richieste coperte)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
