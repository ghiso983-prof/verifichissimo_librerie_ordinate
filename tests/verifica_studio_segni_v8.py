"""Collaudo approfondito dei due renderer dello studio dei segni di V8.

La tabella compatta e il diagramma cartesiano vengono verificati su una
batteria di casi costruiti da fattori esatti. I segni attesi sono calcolati
in modo indipendente da ``studia_segno``, poi confrontati con entrambi i
renderer.

Eseguibile con::

    py -3.12 tests/verifica_studio_segni_v8.py
"""

from __future__ import annotations

import html
import json
from dataclasses import dataclass, replace
from fractions import Fraction
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from Frazioni import interseconda_condizioni, studia_segno  # noqa: E402
from Grafica import diagramma_segno, tabella_segno  # noqa: E402

OUTPUT = ROOT / "Output"
RISULTATI = ROOT / "tests" / "risultati"
ERRORI: list[str] = []
CONTROLLI = 0


def controlla(condizione: bool, messaggio: str) -> None:
    global CONTROLLI
    CONTROLLI += 1
    if not condizione:
        ERRORI.append(messaggio)


def f(r: Fraction | int) -> str:
    return str(Fraction(r))


@dataclass(frozen=True)
class Caso:
    nome: str
    num: tuple[tuple[Fraction, int], ...]
    den: tuple[tuple[Fraction, int], ...]
    operatore: str
    condizioni: tuple[str, ...] = ()

    def fattore(self, radice: Fraction, molteplicità: int) -> str:
        testo = f"(x-({f(radice)}))"
        return testo if molteplicità == 1 else f"{testo}^{molteplicità}"

    def espressione(self) -> str:
        numeratore = "*".join(self.fattore(r, m) for r, m in self.num) or "1"
        denominatore = "*".join(self.fattore(r, m) for r, m in self.den)
        if not denominatore:
            return numeratore
        return f"({numeratore})/({denominatore})"


def casi() -> list[Caso]:
    def c(nome: str, num: tuple, den: tuple = (), op: str = ">",
          cond: tuple[str, ...] = ()) -> Caso:
        return Caso(nome, tuple((Fraction(r), m) for r, m in num),
                    tuple((Fraction(r), m) for r, m in den), op, cond)

    return [
        c("zero semplice", ((2, 1),), (), ">"),
        c("zero negativo", ((-3, 1),), (), "<"),
        c("due zeri semplici", ((-2, 1), (3, 1)), (), "≥"),
        c("zero doppio", ((1, 2),), (), "<"),
        c("zeri multipli", ((-3, 2), (2, 3)), (), ">"),
        c("polo semplice", ((1, 1),), ((4, 1),), "<"),
        c("polo doppio", ((2, 1),), ((-1, 2),), ">"),
        c("zeri e poli", ((1, 1), (-2, 1)), ((3, 1), (5, 1)), "≤"),
        c("fattore comune ridotto", ((1, 1), (-2, 1)), ((3, 1), (-2, 1)), "≥"),
        c("fattore comune doppio", ((1, 1), (2, 2)), ((4, 1), (2, 2)), ">"),
        c("radici frazionarie", ((Fraction(1, 3), 1), (Fraction(5, 2), 1)), (), ">"),
        c("radici ravvicinate", ((Fraction(1, 3), 1), (Fraction(1, 2), 1)), (), "<"),
        c("valori misti", ((Fraction(-7, 3), 2), (Fraction(4, 5), 1)),
          ((Fraction(9, 4), 1),), "≤"),
        c("sei punti critici", ((1, 1), (3, 1), (5, 1), (7, 1)),
          ((-1, 1), (2, 1), (9, 1)), ">"),
        c("otto punti critici", ((1, 1), (3, 1), (5, 1), (7, 1), (9, 1)),
          ((-8, 1), (-6, 1), (-4, 1), (-2, 1)), "<"),
        c("soluzione vuota", ((1, 2),), (), "<"),
        c("tutto il dominio", ((1, 2),), (), ">"),
        c("punto escluso esplicito", ((2, 1),), (), ">", ("x≠5",)),
    ]


# ---------------------------------------------------------------------------
# Verifica matematica indipendente (solo aritmetica esatta sui fattori noti).
# ---------------------------------------------------------------------------

def segno_prodotto(fattori: tuple[tuple[Fraction, int], ...],
                   valore: Fraction) -> int:
    risultato = 1
    for radice, molteplicità in fattori:
        differenza = valore - radice
        segno = (differenza > 0) - (differenza < 0)
        if segno == 0:
            return 0
        risultato *= segno ** molteplicità
    return risultato


def segno_atteso(caso: Caso, valore: Fraction) -> int:
    return (segno_prodotto(caso.num, valore)
            * segno_prodotto(caso.den, valore))


def esclusi_espliciti(caso: Caso) -> set[Fraction]:
    risultato: set[Fraction] = set()
    for condizione in caso.condizioni:
        corrispondenza = re.fullmatch(
            r"\s*[A-Za-z_]\w*\s*(?:≠|!=)\s*(.+?)\s*", condizione)
        if corrispondenza:
            risultato.add(Fraction(corrispondenza.group(1)))
    return risultato


def critici_attesi(caso: Caso) -> list[Fraction]:
    radici = {r for r, _ in caso.num} | {r for r, _ in caso.den}
    return sorted(radici | esclusi_espliciti(caso))


def estremi_attesi(caso: Caso) -> list[tuple[Fraction | None, Fraction | None]]:
    punti = critici_attesi(caso)
    return list(zip([None, *punti], [*punti, None]))


def campione(inizio: Fraction | None, fine: Fraction | None) -> Fraction:
    if inizio is None:
        return (fine or Fraction(0)) - 1
    if fine is None:
        return inizio + 1
    return (inizio + fine) / 2


def segni_attesi(caso: Caso) -> list[int]:
    return [segno_atteso(caso, campione(a, b)) for a, b in estremi_attesi(caso)]


def radici_numeratore_ridotte(caso: Caso) -> set[Fraction]:
    molteplicità: dict[Fraction, int] = {}
    for radice, numero in caso.num:
        molteplicità[radice] = molteplicità.get(radice, 0) + numero
    for radice, numero in caso.den:
        molteplicità[radice] = molteplicità.get(radice, 0) - numero
    return {radice for radice, resto in molteplicità.items() if resto > 0}


def soluzione_attesa(caso: Caso) -> list[str]:
    """Soluzione canonica attesa, calcolata in modo indipendente dai fattori noti.

    Oltre agli intervalli con segno resolutivo, le disequazioni non strette
    ammettono gli zeri del numeratore a molteplicità pari che non sono già
    estremi chiusi: sono punti isolati e vanno mostrati come intervalli degenri
    chiusi (modello canonico di ``StudioSegno.soluzione``).
    """
    parti: list[tuple[Fraction | None, Fraction | None, str]] = []
    ridotte = radici_numeratore_ridotte(caso)
    non_stretto = caso.operatore in ("≥", "≤")
    inclusi: set[Fraction] = set()
    for (inizio, fine), segno in zip(estremi_attesi(caso), segni_attesi(caso)):
        risolutivo = (segno > 0 if caso.operatore in (">", "≥") else segno < 0)
        if not risolutivo:
            continue
        sinistra = "-∞" if inizio is None else f(inizio)
        destra = "+∞" if fine is None else f(fine)
        aperto_sx = not (non_stretto and inizio in ridotte)
        aperto_dx = not (non_stretto and fine in ridotte)
        if aperto_sx is False and inizio is not None:
            inclusi.add(inizio)
        if aperto_dx is False and fine is not None:
            inclusi.add(fine)
        parti.append((inizio, fine,
                      f"{'(' if aperto_sx else '['}{sinistra}; "
                      f"{destra}{')' if aperto_dx else ']'}"))
    if non_stretto:
        esclusi = esclusi_espliciti(caso) | {r for r, _ in caso.den}
        for radice in sorted(ridotte):
            if radice in inclusi or radice in esclusi:
                continue
            if segno_atteso(caso, radice) != 0:
                continue
            parti.append((radice, radice, f"[{f(radice)}; {f(radice)}]"))
    parti.sort(key=lambda p: (
        p[0] is not None, p[0] if p[0] is not None else Fraction(0),
        p[1] is not None, p[1] if p[1] is not None else Fraction(0),
    ))
    return [parte[2] for parte in parti]


# ---------------------------------------------------------------------------
# Parsing minimo degli SVG prodotti dai renderer.
# ---------------------------------------------------------------------------

ATTR = re.compile(r"([A-Za-z_][\w-]*)\s*=\s*(\"[^\"]*\"|'[^']*')")


def attributi(testo: str) -> dict[str, str]:
    risultato: dict[str, str] = {}
    for chiave, valore in ATTR.findall(testo):
        risultato[chiave] = (valore[1:-1] if len(valore) >= 2
                             and valore[0] == valore[-1]
                             and valore[0] in "\"'" else valore)
    return risultato


def elementi(markup: str, nome: str) -> list[dict[str, str]]:
    risultato: list[dict[str, str]] = []
    for corrispondenza in re.finditer(rf"<{nome}([^>]*?)(/?)>", markup):
        risultato.append(attributi(corrispondenza.group(1)))
    return risultato


def testi(markup: str) -> list[tuple[dict[str, str], str]]:
    risultato: list[tuple[dict[str, str], str]] = []
    for corrispondenza in re.finditer(r"<text([^>]*)>(.*?)</text>", markup):
        risultato.append((attributi(corrispondenza.group(1)),
                          html.unescape(corrispondenza.group(2))))
    return risultato


def dimensioni(markup: str) -> tuple[float, float]:
    viewbox = re.search(r"viewBox='0 0 ([\d.]+) ([\d.]+)'", markup)
    if not viewbox:
        raise AssertionError("viewBox SVG mancante")
    return float(viewbox.group(1)), float(viewbox.group(2))


def riga_testo(markup: str, etichetta: str) -> list[tuple[dict[str, str], str]]:
    righe = testi(markup)
    righe_etichetta = [float(attrs["y"]) for attrs, testo in righe
                       if testo == etichetta]
    if len(righe_etichetta) != 1:
        raise AssertionError(
            "riga " + repr(etichetta) + " non trovata ("
            + str(len(righe_etichetta)) + ")")
    y = righe_etichetta[0]
    return [(a, t) for a, t in righe if abs(float(a["y"]) - y) < 0.6]


def segni_tabella(markup: str) -> list[str]:
    riga = riga_testo(markup, "frazione")
    return [t for a, t in riga[1:] if t in ("+", "−", "0", "∥")]


def colonne_testo(markup: str) -> list[str]:
    righe = testi(markup)
    y = min(float(a["y"]) for a, t in righe)
    intestazione = sorted(((float(a["x"]), t) for a, t in righe
                           if abs(float(a["y"]) - y) < 0.6))
    return [t for _, t in intestazione]


def asse_x_diagramma(markup: str) -> float:
    linee = [linea for linea in elementi(markup, "line")
             if linea.get("stroke") == "#111111"
             and abs(float(linea["y1"]) - float(linea["y2"])) < 0.01]
    if len(linee) != 1:
        raise AssertionError(f"asse x non identificato: {len(linee)} linee")
    return float(linee[0]["y1"])


def regioni_diagramma(markup: str) -> tuple[list[tuple[float, float, str]], float]:
    y0 = asse_x_diagramma(markup)
    regioni: list[tuple[float, float, str]] = []
    for rettangolo in elementi(markup, "rect"):
        riempimento = rettangolo.get("fill", "")
        if riempimento not in ("url(#segno_hatch_pos)", "url(#segno_hatch_neg)"):
            continue
        segno = "+" if riempimento.endswith("_pos)") else "−"
        regioni.append((float(rettangolo["x"]), float(rettangolo["y"]), segno))
    return sorted(regioni), y0


def verifica_caso(caso: Caso) -> dict[str, object]:
    espressione = caso.espressione()
    studio = studia_segno(espressione, caso.operatore)
    if caso.condizioni:
        # Condizioni di esistenza esterne (per esempio ``x≠5``) vengono
        # applicate attraverso la normale funzione del motore.
        studio = interseconda_condizioni(replace(studio, condizioni=caso.condizioni))
    tabella = tabella_segno(studio).a_svg()
    diagramma = diagramma_segno(studio).a_svg()

    punti = critici_attesi(caso)
    segni = segni_attesi(caso)
    nome = caso.nome

    controlla([str(p) for p in studio.punti] == [str(p) for p in punti],
              f"{nome}: punti critici errati: {studio.punti} invece di {punti}")
    controlla([i.segno_frazione for i in studio.intervalli] == segni,
              f"{nome}: segni dello studio errati")
    controlla([str(i) for i in studio.soluzione] == soluzione_attesa(caso),
              f"{nome}: soluzione errata: {studio.soluzione} invece di {soluzione_attesa(caso)}")

    # --- tabella compatta -------------------------------------------------
    larghezza, altezza = dimensioni(tabella)
    controlla(larghezza <= 800 and 100 <= altezza <= 240,
              f"{nome}: tabella non compatta ({larghezza}x{altezza})")
    intestazione = colonne_testo(tabella)
    numeri = [v for v in intestazione if re.fullmatch(r"-?\d+(/\d+)?", v)]
    controlla(numeri == [str(p) for p in punti],
              f"{nome}: critici della tabella non ordinati: {numeri}")
    # Ogni intervallo è seguito dal punto critico che lo chiude a destra.
    attesi_tabella: list[str] = []
    for indice, segno in enumerate(segni):
        attesi_tabella.append("+" if segno > 0 else "−" if segno < 0 else "0")
        if indice >= len(punti):
            continue
        punto = punti[indice]
        if punto in {r for r, _ in caso.den}:
            attesi_tabella.append("∥")
        elif punto in {r for r, _ in caso.num}:
            attesi_tabella.append("0")
        else:
            valore = segno_atteso(caso, punto)
            attesi_tabella.append("+" if valore > 0 else "−")
    controlla(segni_tabella(tabella) == attesi_tabella,
              f"{nome}: segni della tabella {segni_tabella(tabella)} != {attesi_tabella}")

    riga_segni = riga_testo(tabella, "frazione")[1:]
    simboli = [(a, t) for a, t in riga_segni if t in ("+", "−")]
    controlla(bool(simboli), f"{nome}: nessun simbolo di segno nella tabella")
    for attrs, simbolo in simboli:
        controlla(float(attrs["font-size"]) >= 16,
                  f"{nome}: simbolo {simbolo} troppo piccolo")
        controlla(attrs.get("font-weight") == "700",
                  f"{nome}: simbolo {simbolo} non in grassetto")
        controlla(attrs.get("fill") in ("#0b3d16", "#7a1410"),
                  f"{nome}: simbolo {simbolo} non scuro")

    # --- diagramma cartesiano ---------------------------------------------
    larghezza_d, altezza_d = dimensioni(diagramma)
    controlla(larghezza_d <= 800 and 100 <= altezza_d <= 220,
              f"{nome}: diagramma troppo grande ({larghezza_d}x{altezza_d})")
    regioni, y0 = regioni_diagramma(diagramma)
    segni_regioni = [segn for _, _, segn in regioni]
    attesi_regioni = ["+" if s > 0 else "−" for s in segni if s != 0]
    controlla(segni_regioni == attesi_regioni,
              f"{nome}: regioni {segni_regioni} != {attesi_regioni}")
    for x, y, segno in regioni:
        controlla((segno == "+" and y < y0) or (segno == "−" and y > y0),
                  f"{nome}: regione {segno} dal lato sbagliato dell'asse")
        controlla(0 <= x <= larghezza_d and 0 <= y <= altezza_d,
                  f"{nome}: regione fuori dal diagramma")

    linee_verticali = [l for l in elementi(diagramma, "line")
                       if l.get("stroke") == "#9aa3ad"]
    controlla(len(linee_verticali) >= len(punti),
              f"{nome}: linee verticali insufficienti")
    croci = [l for l in elementi(diagramma, "line")
             if l.get("stroke") == "#7a1410"]
    controlla(len(croci) == 2 * len({r for r, _ in caso.den} & set(punti)),
              f"{nome}: poli non distinti con croce")

    posizioni = sorted(float(l["x1"]) for l in linee_verticali)
    x_per_punto = dict(zip(punti, posizioni))
    cerchi = elementi(diagramma, "circle")
    for punto in esclusi_espliciti(caso):
        x = x_per_punto[punto]
        controlla(any(abs(float(c["cx"]) - x) < 1 and c.get("fill") == "#ffffff"
                      and c.get("stroke") == "#35618f" for c in cerchi),
                  f"{nome}: punto escluso {punto} non distinguibile")

    etichette = [(float(a["x"]), float(a["y"]), t)
                 for a, t in testi(diagramma)
                 if re.fullmatch(r"-?\d+(/\d+)?", t)]
    for _, y, _ in etichette:
        controlla(0 <= y <= altezza_d, f"{nome}: etichetta tagliata in alto")
    for y in sorted({y for _, y, _ in etichette}):
        xs = sorted(x for x, yy, _ in etichette if abs(yy - y) < 0.6)
        controlla(all(b - a >= 40 for a, b in zip(xs, xs[1:])),
                  f"{nome}: etichette sovrapposte a y={y}")
    simboli_diagramma = [t for a, t in testi(diagramma) if t in ("+", "−")]
    controlla(simboli_diagramma == attesi_regioni,
              f"{nome}: simboli del diagramma {simboli_diagramma} != {attesi_regioni}")

    return {
        "nome": nome,
        "espressione": espressione,
        "operatore": caso.operatore,
        "condizioni": list(caso.condizioni),
        "punti_critici": [str(p) for p in punti],
        "segni_attesi": attesi_regioni,
        "segni_tabella": segni_tabella(tabella),
        "segni_diagramma": segni_regioni,
        "soluzione": [str(i) for i in studio.soluzione],
        "dimensioni_tabella": [larghezza, altezza],
        "dimensioni_diagramma": [larghezza_d, altezza_d],
        "tabella_svg": tabella,
        "diagramma_svg": diagramma,
    }


def scrivi_html(risultati: list[dict[str, object]]) -> Path:
    blocchi: list[str] = []
    for caso in risultati:
        segni = " ".join(str(caso["segni_attesi"]))
        blocchi.append(
            f"<section><h2>{html.escape(str(caso['nome']))}</h2>"
            f"<p class='esp'>{html.escape(str(caso['espressione']).replace('*', '⋅'))} "
            f"{html.escape(str(caso['operatore']))} 0"
            f"{' — condizioni: ' + ', '.join(caso['condizioni']) if caso['condizioni'] else ''}</p>"
            f"<p class='etichetta'>Tabella compatta — segni: {html.escape(segni)}</p>"
            f"{caso['tabella_svg']}"
            f"<p class='etichetta'>Diagramma cartesiano del segno</p>"
            f"{caso['diagramma_svg']}</section>"
        )
    markup = """<!doctype html><html lang="it"><head><meta charset="utf-8">
<title>Studio dei segni — controllo grafico V8</title><style>
body{font-family:Arial,sans-serif;margin:1.4cm;color:#111}
h1{font-size:16pt}h2{font-size:12pt;margin:.25cm 0 .1cm}
section{break-inside:avoid;page-break-inside:avoid;border-bottom:1px solid #bbb;
padding:.25cm 0 .4cm}
.esp{font-family:monospace;font-size:10pt;margin:.05cm 0}
.etichetta{font-size:9pt;color:#555;margin:.12cm 0 0}
svg{margin:.05cm 0 .12cm}
</style></head><body><h1>Studio dei segni — tabella compatta e diagramma</h1>
<p>18 casi con segni calcolati in modo indipendente. Tabella e diagramma
derivano dallo stesso oggetto <code>StudioSegno</code>.</p>
""" + "\n".join(blocchi) + "\n</body></html>\n"
    OUTPUT.mkdir(exist_ok=True)
    percorso = OUTPUT / "test_studio_segni_v8.html"
    percorso.write_text(markup, encoding="utf-8")
    print(f"HTML_OK: {percorso}")
    return percorso


def scrivi_pdf(percorso_html: Path) -> None:
    from Impaginazione.generatore_pdf import _trova_eseguibile_browser

    browser = _trova_eseguibile_browser()
    if not browser:
        print("PDF: browser non disponibile, generazione saltata")
        return
    destinazione = OUTPUT / "test_studio_segni_v8.pdf"
    subprocess.run(
        [browser, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
         f"--print-to-pdf={destinazione}", percorso_html.resolve().as_uri()],
        capture_output=True, text=True, timeout=180, check=True,
    )
    dati = destinazione.read_bytes()
    if not dati.startswith(b"%PDF-") or len(dati) < 10000:
        raise SystemExit(f"PDF non valido: {destinazione}")
    print(f"PDF_OK: {destinazione}")


def main() -> int:
    risultati = [verifica_caso(caso) for caso in casi()]
    percorso_html = scrivi_html(risultati)
    scrivi_pdf(percorso_html)

    RISULTATI.mkdir(parents=True, exist_ok=True)
    report = {
        "casi": len(risultati),
        "controlli": CONTROLLI,
        "errori": ERRORI,
        "html": str(percorso_html),
        "dettagli": [
            {k: v for k, v in caso.items()
             if k not in ("tabella_svg", "diagramma_svg")}
            for caso in risultati
        ],
    }
    (RISULTATI / "verifica_studio_segni_v8.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if ERRORI:
        print(f"VERIFICA_STUDIO_SEGNI_V8: FALLITA ({len(ERRORI)} errori)")
        for errore in ERRORI[:30]:
            print("- " + errore)
        return 1
    print(f"VERIFICA_STUDIO_SEGNI_V8: OK ({len(risultati)} casi, "
          f"{CONTROLLI} controlli)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
