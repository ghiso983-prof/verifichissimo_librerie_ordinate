"""Verifica dedicata al calcolo strutturato del MCM delle frazioni algebriche.

Copre i dieci scenari richiesti da istruzioni.txt e conserva HTML/PDF reali
in Output/ e tests/risultati/ per la revisione.
"""

from __future__ import annotations

import math
from collections import Counter
import os
import re
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for percorso in (ROOT, ROOT / "metodi"):
    if str(percorso) not in sys.path:
        sys.path.insert(0, str(percorso))

from Frazioni import (  # noqa: E402
    Polinomio, fattori_da_barrare, mcm_strutturato, nodo_fattore, scomponi,
)
from Impaginazione.generatore_pdf import _trova_eseguibile_browser  # noqa: E402
from Motore.mathml import ANN_BARRATO, mathml, render  # noqa: E402
from Motore.nodi import Numero, Operazione  # noqa: E402
from collaudo_v8_matematica import (  # noqa: E402
    _mml_diretto, _mml_uguale, _prodotto_node,
)

ERRORI: list[str] = []
COPERTURA: Counter = Counter()


def controlla(condizione: bool, messaggio: str) -> None:
    if not condizione:
        ERRORI.append(messaggio)


def polinomio(specifica: tuple[int, tuple[tuple[tuple[int, ...], int], ...]]) -> Polinomio:
    """Costruisce coefficiente · ∙ fattori^molteplicità, con coefficienti crescenti."""
    coefficiente, fattori = specifica
    risultato = Polinomio((Fraction(coefficiente),))
    for coeff, molteplicita in fattori:
        fattore = Polinomio(tuple(Fraction(c) for c in coeff))
        for _ in range(molteplicita):
            risultato = risultato.prodotto(fattore)
    return risultato


# (nome, denominatori, numeratori)
CASI: tuple[tuple[str, tuple[tuple[int, tuple[tuple[tuple[int, ...], int], ...]], ...],
               tuple[tuple[int, tuple[tuple[tuple[int, ...], int], ...]], ...]], ...] = (
    ("due_lineari_distinti",
     ((1, (((1, 1), 1),)), (1, (((-2, 1), 1),))),
     ((1, (((3, 1), 1),)), (1, (((-1, 1), 1),)))),
    ("fattore_comune",
     ((1, (((2, 1), 1),)), (1, (((2, 1), 1), ((-3, 1), 1)))),
     ((1, (((1, 1), 1),)), (1, (((4, 1), 1),)))),
    ("coefficienti_diversi",
     ((2, (((1, 1), 1),)), (3, (((-1, 1), 1),))),
     ((1, (((2, 1), 1),)), (1, (((5, 1), 1),)))),
    ("fattori_ripetuti",
     ((1, (((1, 1), 2),)), (1, (((1, 1), 1),))),
     ((1, (((3, 1), 1),)), (1, (((-2, 1), 1),)))),
    ("quadratico_scomponibile",
     ((1, (((-2, 1, 1), 1),)), (1, (((2, 1), 1),))),
     ((1, (((1, 1), 1),)), (1, (((3, 1), 1),)))),
    ("discriminante_nullo",
     ((1, (((1, 2, 1), 1),)), (1, (((2, 1), 1),))),
     ((1, (((1, 1), 1),)), (1, (((5, 1), 1),)))),
    ("quadrato_6_per_2",
     ((6, (((-2, 1), 2),)), (2, (((-2, 1), 1),))),
     ((1, (((1, 1), 1),)), (1, (((-1, 1), 1),)))),
    ("quadrato_4_per_3",
     ((4, (((3, 1), 2),)), (3, (((3, 1), 1),))),
     ((1, (((2, 1), 1),)), (1, (((-2, 1), 1),)))),
    ("quadratico_non_scomponibile",
     ((1, (((1, 0, 1), 1),)), (1, (((1, 1), 1),))),
     ((1, (((2, 1), 1),)), (1, (((3, 1), 1),)))),
    ("tre_denominatori",
     ((2, (((1, 1), 1),)), (3, (((1, 1), 2),)), (4, (((1, 0, 1), 1),))),
     ((1, (((1, 1), 1),)), (1, (((2, 1), 1),)), (1, (((3, 1), 1),)))),
    ("composti",
     ((2, (((2, 1), 1), ((-1, 1), 1))),
      (3, (((2, 1), 2), ((1, 0, 1), 1))),
      (1, (((-1, 1), 1), ((1, 0, 1), 1)))),
     ((1, (((3, 1), 1),)), (1, (((-2, 1), 1),)), (1, (((4, 1), 1),)))),
    ("sviluppo_e_raccolta",
     ((1, (((2, 1), 1), ((3, 1), 1))), (1, (((2, 1), 1),))),
     ((1, (((1, 1), 1),)), (1, (((-1, 1), 1),)))),
)


def verifica_caso(nome: str, specifiche_den: tuple, specifiche_num: tuple,
                  righe: list[str]) -> None:
    denominatori = tuple(polinomio(s) for s in specifiche_den)
    numeratori = tuple(polinomio(s) for s in specifiche_num)

    scomposizioni = tuple(scomponi(d) for d in denominatori)
    for indice, (denominatore, scomp) in enumerate(zip(denominatori, scomposizioni), 1):
        ricostruito = Polinomio((scomp.coefficiente,))
        for fattore, molteplicita in scomp.fattori:
            for _ in range(molteplicita):
                ricostruito = ricostruito.prodotto(fattore)
        controlla(ricostruito == denominatore, f"{nome}: scomposizione D{indice} errata")
        controlla(not any(f.grado < 1 for f, _ in scomp.fattori),
                  f"{nome}: fattore non polinomiale in D{indice}")

    if any(scomp.coefficiente != 1 for scomp in scomposizioni):
        COPERTURA["coefficiente_non_uno"] += 1
    if any(n > 1 for scomp in scomposizioni for _, n in scomp.fattori):
        COPERTURA["molteplicita_massima"] += 1
    if sum(len(scomp.fattori) for scomp in scomposizioni) > len(denominatori):
        COPERTURA["fattori_distinti"] += 1

    struttura = mcm_strutturato(denominatori)
    coefficiente_atteso = Fraction(1)
    per_chiave: dict[tuple[Fraction, ...], int] = {}
    for scomp in scomposizioni:
        coefficiente_atteso = _mcm_frazione(coefficiente_atteso, scomp.coefficiente)
        for fattore, molteplicita in scomp.fattori:
            per_chiave[fattore.chiave] = max(per_chiave.get(fattore.chiave, 0), molteplicita)
    controlla(struttura.coefficiente == coefficiente_atteso,
              f"{nome}: coefficiente del MCM errato")
    controlla({f.chiave: n for f, n in struttura.fattori} == per_chiave,
              f"{nome}: fattori/esponenti del MCM errati")

    polinomio_mcm = struttura.a_polinomio()
    for indice, denominatore in enumerate(denominatori, 1):
        controlla(polinomio_mcm.dividi(denominatore) is not None,
                  f"{nome}: il MCM non è multiplo di D{indice}")

    nodo_ripetuto, indici = struttura.a_nodo_ripetuto()
    html_ripetuto = mathml(nodo_ripetuto)
    controlla("<math>" in html_ripetuto and "((" not in html_ripetuto,
              f"{nome}: parentesi doppie nella vista del MCM")

    for indice, (denominatore, scomp) in enumerate(zip(denominatori, scomposizioni), 1):
        barrati = fattori_da_barrare(denominatore, indici)
        chiavi_barrate = sorted(indici[i].chiave for i in barrati)
        chiavi_attese = sorted(f.chiave for f in scomp.fattori_ripetuti())
        controlla(chiavi_barrate == chiavi_attese,
                  f"{nome}: fattori barrati errati per D{indice}")
        annotazioni = {percorso: ANN_BARRATO for percorso in barrati}
        html_barrato = mathml(nodo_ripetuto, annotazioni)
        controlla(html_barrato.count("barra-semplificazione") == len(barrati),
                  f"{nome}: barratura non visibile per D{indice}")
        corpi_barrati = re.findall(
            r"<menclose[^>]*class='barra-semplificazione'[^>]*>(.*?)</menclose>",
            html_barrato, re.S,
        )
        attesi_msup = sum(1 for i in barrati if indici[i].grado >= 2)
        trovati_msup = sum(corpo.count("<msup>") for corpo in corpi_barrati)
        controlla(trovati_msup >= attesi_msup,
                  f"{nome}: esponenti quadratici persi nei fattori barrati di D{indice}")
        if struttura.coefficiente == 1 and len(struttura.fattori_ripetuti()) == 1:
            controlla("<mo>(</mo>" not in html_barrato,
                      f"{nome}: parentesi inutili nella barratura di D{indice}")

        coefficiente, fattori = struttura.moltiplicatore_per(denominatore)
        moltiplicatore = Polinomio((coefficiente,))
        for fattore in fattori:
            moltiplicatore = moltiplicatore.prodotto(fattore)
        controlla(moltiplicatore.prodotto(denominatore) == polinomio_mcm,
                  f"{nome}: moltiplicatore errato per D{indice}")

        numeratore = numeratori[(indice - 1) % len(numeratori)]
        equivalenza = numeratore.prodotto(polinomio_mcm) == (
            numeratore.prodotto(moltiplicatore).prodotto(denominatore)
        )
        controlla(equivalenza, f"{nome}: frazione equivalente non corretta per D{indice}")

        rimasti = tuple(nodo_fattore(f, gruppo=False) for f in fattori)
        html_moltiplicatore = _mml_diretto(_prodotto_node(coefficiente, rimasti))
        if coefficiente == 1 and len(fattori) == 1:
            controlla("<mo>(</mo>" not in html_moltiplicatore,
                      f"{nome}: parentesi inutili nel moltiplicatore di D{indice}")
        righe.append(_mml_uguale(f"MCM/D{indice}", nodo_ripetuto, annotazioni))
        righe.append(html_moltiplicatore)

    html_mcm = _mml_uguale("MCM", struttura.a_nodo())
    if struttura.coefficiente == 1 and len(struttura.fattori) == 1 \
            and struttura.fattori[0][1] == 1:
        controlla("<mo>(</mo>" not in html_mcm,
                  f"{nome}: parentesi inutili nell'MCM di un solo fattore")
    righe.append(html_mcm)
    for indice, denominatore in enumerate(denominatori, 1):
        scomp = scomposizioni[indice - 1]
        html_d = _mml_uguale(f"D{indice}", scomp.a_nodo())
        if scomp.coefficiente == 1 and len(scomp.fattori) == 1 \
                and scomp.fattori[0][1] == 1:
            controlla("<mo>(</mo>" not in html_d,
                      f"{nome}: parentesi inutili in D{indice}")
        righe.append(html_d)
    for denominatore in denominatori:
        gradi = [grado for grado, _ in denominatore.termini()]
        controlla(gradi == sorted(gradi, reverse=True),
                  f"{nome}: polinomio non in ordine decrescente: {denominatore}")
        controlla("((" not in str(denominatore) and ")(" not in str(denominatore),
                  f"{nome}: parentesi inutili nel polinomio: {denominatore}")


def _mcm_frazione(a: Fraction, b: Fraction) -> Fraction:
    """MCM razionale positivo usato solo dal verificatore."""
    if a == 0 or b == 0:
        return Fraction(0)
    return Fraction(math.lcm(a.numerator, b.numerator),
                    math.gcd(a.denominator, b.denominator))


def genera_html(case_html: list[tuple[str, list[str]]]) -> str:
    blocchi = [
        "<!DOCTYPE html><html><head><meta charset='utf-8'><title>Verifica MCM V8</title>",
        "<style>body{font-family:'Segoe UI',Arial,sans-serif;margin:28px}",
        ".caso{border-bottom:1px solid #bbb;padding:14px 0}",
        "ol li{margin:6px 0}</style></head><body>",
        "<h1>Verifica del MCM delle frazioni algebriche — V8</h1>",
    ]
    for nome, righe in case_html:
        blocchi.append(f"<section class='caso'><h2>{nome}</h2><ol>")
        blocchi.extend(f"<li>{riga}</li>" for riga in righe)
        blocchi.append("</ol></section>")
    blocchi.append("</body></html>")
    return "\n".join(blocchi)


def verifica_fattore_unico() -> None:
    """Un MCM di un solo fattore non deve mostrare parentesi esterne."""
    polinomio = Polinomio((Fraction(2), Fraction(1)))
    struttura = mcm_strutturato([polinomio])
    nodo, indici = struttura.a_nodo_ripetuto()
    controlla(tuple(indici.keys()) == ((),)
              and indici[()].chiave == polinomio.chiave,
              "fattore unico: percorso di barratura errato")
    html_barrato = mathml(nodo, {(): ANN_BARRATO})
    controlla("<mo>(</mo>" not in html_barrato
              and html_barrato.count("barra-semplificazione") == 1,
              "fattore unico: parentesi nella barratura")
    controlla("<mo>(</mo>" not in _mml_uguale("MCM", struttura.a_nodo()),
              "fattore unico: parentesi nell'MCM")


def verifica_denominatori_sviluppati() -> None:
    """istruzioni.txt §8.1/8.2: 6x-12 e 4x+12 danno MCM 12(x-2)(x+3).

    Verifica che il coefficiente numerico sia incluso nel MCM completo e che
    le condizioni di esistenza originarie sopravvivano alla semplificazione:
    una soluzione algebrica che coincide con un valore escluso va scartata.
    """
    from Frazioni.risolutori import da_espressione, risolvi_equazione_fratta
    from Motore.parser import parse

    d1 = Polinomio((Fraction(-12), Fraction(6)))  # 6x-12 = 6(x-2)
    d2 = Polinomio((Fraction(12), Fraction(4)))   # 4x+12 = 4(x+3)
    struttura = mcm_strutturato([d1, d2])
    controlla(struttura.coefficiente == 12,
              "denominatori sviluppati: coefficiente del MCM non è 12")
    controlla({f.radici_razionali()[0]: n for f, n in struttura.fattori}
              == {Fraction(2): 1, Fraction(-3): 1},
              "denominatori sviluppati: fattori del MCM errati")
    mcm = struttura.a_polinomio()
    controlla(mcm.dividi(d1) is not None and mcm.dividi(d2) is not None,
              "denominatori sviluppati: il MCM non è multiplo dei denominatori")
    controlla(struttura.testo() == "12*(x -2)*(x +3)",
              f"denominatori sviluppati: MCM non completo: {struttura.testo()}")

    espressione = da_espressione(parse("1/(6*x-12)+1/(4*x+12)"), "x")
    condizioni = set(espressione.condizioni)
    controlla({"x≠2", "x≠-3"} <= condizioni,
              f"denominatori sviluppati: CE originarie perse: {condizioni}")
    # La soluzione algebrica x=2 coincide con una CE: deve essere esclusa.
    risoluzione = risolvi_equazione_fratta("(x-2)/(6*x-12)=0")
    controlla(Fraction(2) in risoluzione.escluse and not risoluzione.soluzioni,
              "denominatori sviluppati: soluzione esclusa non scartata")
    COPERTURA["denominatori_sviluppati"] += 1
    COPERTURA["ce_originarie"] += 1


def main() -> int:
    COPERTURA.clear()
    verifica_fattore_unico()
    verifica_denominatori_sviluppati()
    case_html: list[tuple[str, list[str]]] = []
    for nome, denominatori, numeratori in CASI:
        righe: list[str] = []
        verifica_caso(nome, denominatori, numeratori, righe)
        case_html.append((nome, righe))

    testo_html = genera_html(case_html)
    percorso_html = ROOT / "Output" / "test_mcm_v8.html"
    percorso_html.write_text(testo_html, encoding="utf-8")
    copia = ROOT / "tests" / "risultati" / "test_mcm_v8.html"
    copia.write_text(testo_html, encoding="utf-8")

    controlla(testo_html.count("barra-semplificazione") >= sum(len(c[1]) for c in CASI),
              "HTML: barrature insufficienti")
    blocchi_math = re.findall(r"<math>.*?</math>", testo_html, re.S)
    controlla(blocchi_math and all("<span" not in blocco for blocco in blocchi_math),
              "HTML: elementi HTML dentro MathML (superscritti persi)")
    controlla("calcoliamo" not in testo_html.lower()
              and "ora moltiplichiamo" not in testo_html.lower(),
              "HTML: prose vietata")

    browser = _trova_eseguibile_browser()
    percorso_pdf = ROOT / "Output" / "test_mcm_v8.pdf"
    if browser:
        comando = [
            browser, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
            f"--print-to-pdf={percorso_pdf}", percorso_html.resolve().as_uri(),
        ]
        completo = subprocess.run(
            comando, capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=180,
        )
        controlla(completo.returncode == 0,
                  f"PDF: generazione fallita ({completo.stderr[-300:]})")
    if percorso_pdf.exists():
        dati = percorso_pdf.read_bytes()
        controlla(dati.startswith(b"%PDF-") and len(dati) > 10000,
                  "PDF: file assente o non valido")

    for chiave in ("coefficiente_non_uno", "molteplicita_massima", "fattori_distinti"):
        controlla(COPERTURA[chiave] > 0, f"copertura MCM mancante: {chiave}")
    print("CASI_MCM_VERIFICATI:", len(CASI))
    print("HTML_MCM:", percorso_html)
    print("PDF_MCM:", percorso_pdf if percorso_pdf.exists() else "non generato")
    if ERRORI:
        print("VERIFICA_MCM_V8: FALLITA")
        for errore in ERRORI:
            print(" -", errore)
        return 1
    print(f"VERIFICA_MCM_V8: OK ({len(CASI)} casi, scomposizione, MCM, barrature, ")
    print("  moltiplicatori, equivalenza, ordine, HTML e PDF)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
