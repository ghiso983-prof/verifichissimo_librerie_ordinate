"""Quindici generatori fisici della libreria di collaudo V8.

Gli algoritmi seguono esattamente il paragrafo 7 di ``istruzioni.txt``.
La gravita' e' la costante g = 9,81 m/s²: non viene mai randomizzata.
Ogni generatore restituisce ``[testo, soluzione]`` in HTML inline; il testo
inizia con il commento ``testo_con_caso`` e la soluzione contiene un solo
marker ``data-v8='risultato'``.
"""

from __future__ import annotations

import math
import random

from collaudo_v8_comune import (
    fmt,
    mml,
    mml_eq,
    nuovo_valore,
    passaggi,
    risultato,
    testo_con_caso,
)
from Grafica import SVG, diagramma_corpo_libero

# g = 9,81 m/s²: costante, mai estratta a caso.
G = 9.81

_MASSINE = (3, 4, 6, 7, 8, 9, 10, 12)
_FORZE = (15, 18, 24, 28, 30, 32, 36, 40, 45, 50, 55, 60)
_MU = (0.10, 0.15, 0.20, 0.25, 0.30)
_ANGOLI = (20, 25, 30, 35, 40, 45)

# Colori dei vettori: peso verticale, normale perpendicolare, attrito
# opposto al moto, tensione uguale nei due rami della fune ideale.
_ROSSO = "#b3261e"
_VERDE = "#16853b"
_ARANCIO = "#ef6c00"
_BLU = "#1f5aa6"
_VIOLA = "#8e24aa"
_GRIGIO = "#777777"

# Esempi numerici del paragrafo 7: non devono essere ripetuti.
_RIFERIMENTO: dict[str, set[tuple]] = {
    "F01": {(5, 20)},
    "F02": {(10, 30, 0.20)},
    "F03": {(8, 50, 30, 0.20)},
    "F04": {(8, 30, 30, 0.20)},
    "F05": {(3, 2)},
    "F06": {(2, 2)},
    "F07": {(4, 2)},
    "F08": {(4, 2, 0.20)},
    "F09": {(3, 2, 25)},
    "F10": {(3, 2, 25, 0.10)},
    "F11": {(5, 30)},
    "F12": {(4, 30, 0.20)},
    "F13": {(4, 30, 0.20)},
    "F14": {(60, 1.50)},
    "F15": {(60, 1.50)},
}
_USATI: dict[str, set[tuple]] = {}


def _parametri(codice: str, genera, valida=lambda valori: True) -> tuple:
    """Parametri casuali validi, non gia' usati per la stessa tipologia."""
    usati = _USATI.setdefault(codice, set(_RIFERIMENTO.get(codice, ())))

    def prova() -> tuple:
        valori = genera()
        while not valida(valori):
            valori = genera()
        return valori

    valori = nuovo_valore(prova, usati)
    usati.add(valori)
    return valori


def _g() -> str:
    return fmt(G, 2)


def _fig_orizzontale(massa: int, *, forza=None, inclinata: str | None = None,
                     attrito: bool = False, angolo: int | None = None) -> SVG:
    """Corpo su piano orizzontale, con le forze richieste dal modello."""
    svg = SVG(660, 350, "Diagramma delle forze su piano orizzontale")
    cx, cy = 320, 222
    svg.linea(30, 250, 630, 250, colore="#555555", spessore=1.8)
    svg.rettangolo(cx - 38, cy - 28, 76, 56, riempimento="#d9e8f7",
                   colore=_BLU, spessore=1.6)
    svg.testo(cx, cy - 3, f"m={massa} kg", colore=_BLU, dimensione=12)
    # Situazione fisica: piano, corpo e azione applicata. Peso, normale,
    # attrito e componenti appartengono al diagramma del corpo libero.
    if inclinata == "su":
        fx, fy = 460, cy - 75
    elif inclinata == "giu":
        fx, fy = 460, cy + 75
    else:
        fx, fy = cx + 150, cy
    svg.freccia(cx + 38, cy, fx, fy, colore=_VIOLA, spessore=2.3)
    etichetta = f"F={fmt(forza)} N" if forza is not None else "F"
    if inclinata == "giu":
        svg.testo(fx + 9, fy + 5, etichetta, colore=_VIOLA, dimensione=11)
    else:
        svg.testo(fx + 9, fy - 7, etichetta, colore=_VIOLA, dimensione=11)
    if inclinata and angolo is not None:
        rad = math.radians(angolo)
        r = 42.0
        segno = -1 if inclinata == "giu" else 1
        svg.aggiungi(
            f"<path d='M {cx + 38 + r:.3f},{cy:.3f} A {r:.3f},{r:.3f} 0 0,"
            f"{0 if segno > 0 else 1} {cx + 38 + r * math.cos(rad):.3f},"
            f"{cy + segno * r * math.sin(rad):.3f}' fill='none' "
            "stroke='#333333' stroke-width='1.3'/>"
        )
        svg.testo(cx + 38 + r + 12, cy + segno * (r / 2 + 6),
                  f"θ={angolo}°", colore="#333333", dimensione=11)
    # Verso del moto, disegnato separatamente dalle forze.
    svg.freccia(cx + 60, 100, cx + 180, 100, colore="#111111", spessore=1.6)
    svg.testo(cx + 188, 96, "verso del moto", colore="#111111", dimensione=10)
    return svg


def _fig_atwood(m1: int, m2: int, *, uguali: bool = False) -> SVG:
    """Carrucola ideale, fune ideale, tensione uguale nei due rami."""
    svg = SVG(660, 350, "Macchina di Atwood")
    svg.cerchio(330, 70, 45, riempimento="none", colore="#555555", spessore=1.7)
    svg.cerchio(330, 70, 4, riempimento="#555555", colore="#555555")
    svg.linea(285, 70, 285, 120, colore="#333333", spessore=1.5)
    svg.polilinea([(285, 70), (297, 41), (330, 25), (363, 41), (375, 70)],
                  colore="#333333", spessore=1.5)
    svg.linea(375, 70, 375, 120, colore="#333333", spessore=1.5)
    for x, nome, massa in ((285, "m1", m1), (375, "m2", m2)):
        svg.rettangolo(x - 35, 120, 70, 56, riempimento="#d9e8f7",
                       colore=_BLU, spessore=1.6)
        svg.testo(x, 150, f"{nome}={massa} kg", colore=_BLU, dimensione=11)
    svg.testo(330, 18, "carrucola ideale", colore="#333333", dimensione=11)
    svg.testo(330, 275, "fune ideale: T uguale nei due rami",
              colore="#333333", dimensione=11)
    if uguali:
        svg.testo(330, 300, "a=0: equilibrio", colore="#111111", dimensione=12)
    else:
        # m1 piu' pesante: scende a sinistra, m2 sale a destra.
        svg.freccia(215, 140, 215, 200, colore="#111111", spessore=1.6)
        svg.testo(205, 204, "a", colore="#111111", ancoraggio="end", dimensione=12)
        svg.freccia(445, 200, 445, 140, colore="#111111", spessore=1.6)
        svg.testo(455, 144, "a", colore="#111111", dimensione=12)
    return svg


def _fig_tavolo(m1: int, m2: int, *, attrito: bool = False) -> SVG:
    """Corpo su tavolo collegato a massa sospesa tramite carrucola."""
    svg = SVG(660, 350, "Tavolo con massa sospesa")
    svg.linea(30, 160, 470, 160, colore="#555555", spessore=2)
    svg.linea(450, 160, 450, 320, colore="#777777", spessore=1.4)
    svg.cerchio(470, 123, 18, riempimento="none", colore="#555555", spessore=1.5)
    svg.linea(330, 123, 470, 123, colore="#333333", spessore=1.5)
    svg.polilinea([(470, 105), (484, 110), (488, 123), (484, 136), (470, 141)],
                  colore="#333333", spessore=1.5)
    svg.linea(488, 141, 488, 205, colore="#333333", spessore=1.5)
    svg.rettangolo(250, 96, 80, 64, riempimento="#d9e8f7",
                   colore=_BLU, spessore=1.6)
    svg.testo(290, 128, f"m1={m1} kg", colore=_BLU, dimensione=11)
    svg.rettangolo(457, 205, 62, 56, riempimento="#d9e8f7",
                   colore=_BLU, spessore=1.6)
    svg.testo(488, 235, f"m2={m2} kg", colore=_BLU, dimensione=10)
    # Situazione fisica: tavolo, carrucola, fune e corpi. Le forze sono nel
    # diagramma del corpo libero mostrato nella soluzione.
    svg.freccia(560, 180, 560, 240, colore="#111111", spessore=1.6)
    svg.testo(568, 244, "m2 scende", colore="#111111", dimensione=10)
    svg.freccia(350, 70, 430, 70, colore="#111111", spessore=1.6)
    svg.testo(438, 66, "m1 avanza", colore="#111111", dimensione=10)
    return svg


def _fig_due_corpi(m1: int, m2: int, forza: int, *, attrito: bool = False) -> SVG:
    """Due corpi collegati su piano orizzontale, forza applicata al secondo."""
    svg = SVG(660, 350, "Due corpi collegati")
    svg.linea(30, 240, 630, 240, colore="#555555", spessore=2)
    for x, nome, massa in ((160, "m1", m1), (440, "m2", m2)):
        svg.rettangolo(x - 50, 176, 100, 64, riempimento="#d9e8f7",
                       colore=_BLU, spessore=1.6)
        svg.testo(x, 208, f"{nome}={massa} kg", colore=_BLU, dimensione=11)
    # Situazione fisica: fune ideale e forza applicata al secondo corpo.
    svg.linea(210, 160, 390, 160, colore="#333333", spessore=1.5)
    svg.linea(210, 160, 210, 176, colore="#333333", spessore=1.5)
    svg.linea(390, 160, 390, 176, colore="#333333", spessore=1.5)
    svg.testo(300, 146, "fune ideale", colore="#333333", dimensione=10)
    svg.freccia(490, 208, 590, 208, colore=_VIOLA, spessore=2.3)
    svg.testo(598, 200, f"F={fmt(forza)} N", colore=_VIOLA, dimensione=11)
    svg.freccia(330, 70, 470, 70, colore="#111111", spessore=1.6)
    svg.testo(478, 66, "verso del moto", colore="#111111", dimensione=10)
    return svg

def _fig_inclinato(massa: int, angolo: int, *, verso: str,
                   attrito: bool = False) -> SVG:
    """Piano inclinato: peso verticale, normale, componenti ed attrito."""
    svg = SVG(660, 350, f"Piano inclinato di {angolo} gradi")
    rad = math.radians(angolo)
    s, c = math.sin(rad), math.cos(rad)
    a = (60.0, 80.0)
    lunghezza = min(430.0, 215.0 / s)
    b = (a[0] + lunghezza * c, a[1] + lunghezza * s)
    svg.poligono([a, (a[0], b[1]), b], riempimento="#f3f3f3",
                 colore="#666666", spessore=1.4)
    svg.linea(20, b[1], 640, b[1], colore="#888888", spessore=1)
    contatto = (a[0] + 0.55 * lunghezza * c, a[1] + 0.55 * lunghezza * s)
    cx, cy = contatto[0] + 18 * s, contatto[1] - 18 * c
    vertici = [(cx + dx * c + dy * s, cy + dx * s - dy * c)
               for dx, dy in ((-28, -18), (28, -18), (28, 18), (-28, 18))]
    svg.poligono(vertici, riempimento="#d9e8f7", colore=_BLU, spessore=1.6)
    svg.testo(cx, cy + 3, f"m={massa} kg", colore=_BLU, dimensione=10)
    # Situazione fisica: piano, corpo e verso del moto. Le forze e le
    # componenti del peso stanno nel diagramma del corpo libero.
    mx, my = cx + 48 * s, cy - 48 * c
    if verso == "giu":
        ax2, ay2 = mx + 100 * c, my + 100 * s
        svg.freccia(mx, my, ax2, ay2, colore="#111111", spessore=1.6)
        svg.testo(ax2 + 8, ay2 - 6, "verso del moto", colore="#111111", dimensione=10)
    else:
        ax2, ay2 = mx - 100 * c, my - 100 * s
        svg.freccia(mx, my, ax2, ay2, colore="#111111", spessore=1.6)
        svg.testo(ax2 - 8, ay2 - 6, "verso del moto", colore="#111111",
                  ancoraggio="end", dimensione=10)
    svg.aggiungi(
        f"<path d='M {a[0] + 40:.3f},{a[1]:.3f} A 40,40 0 0,1 "
        f"{a[0] + 40 * c:.3f},{a[1] + 40 * s:.3f}' fill='none' "
        "stroke='#333333' stroke-width='1.3'/>"
    )
    svg.testo(a[0] + 55 * math.cos(rad / 2),
              a[1] + 55 * math.sin(rad / 2), "θ", dimensione=12)
    svg.testo(a[0], 42, f"θ={angolo}°", colore="#333333", dimensione=12)
    return svg


def _fig_ascensore(massa: int, verso: str) -> SVG:
    """Corpo in ascensore: tensione del cavo, peso, accelerazione."""
    svg = SVG(660, 350, "Corpo in ascensore")
    svg.rettangolo(190, 35, 280, 285, riempimento="#fafafa",
                   colore="#666666", spessore=1.4)
    svg.linea(330, 35, 330, 80, colore="#888888", spessore=1.4,
              tratteggio="4 3")
    svg.linea(330, 80, 330, 155, colore="#333333", spessore=1.6)
    svg.rettangolo(270, 135, 120, 110, riempimento="#e8f0fa",
                   colore=_BLU, spessore=1.5)
    svg.rettangolo(300, 155, 60, 60, riempimento="#d9e8f7",
                   colore=_BLU, spessore=1.6)
    svg.testo(330, 190, f"m={massa} kg", colore=_BLU, dimensione=11)
    # Situazione fisica: cabina e cavo. Tensione e peso sono nel corpo libero.
    if verso == "su":
        svg.freccia(520, 180, 520, 100, colore="#111111", spessore=1.6)
        svg.testo(530, 140, "verso del moto", colore="#111111", dimensione=10)
    else:
        svg.freccia(520, 100, 520, 180, colore="#111111", spessore=1.6)
        svg.testo(530, 140, "verso del moto", colore="#111111", dimensione=10)
    return svg


# ---------------------------------------------------------------------------
# Diagrammi del corpo libero: tutte le forze partono dal centro del corpo.
# La scena fisica resta nell'esercizio; qui compare solo il corpo isolato.
# ---------------------------------------------------------------------------


def _fbd_orizzontale(massa: int, *, forza=None, inclinata: str | None = None,
                     attrito: bool = False, angolo: int | None = None) -> SVG:
    centro = (300, 175)
    forze: list[dict] = [
        {"centro": centro, "dx": 0, "dy": 96, "etichetta": "P=mg", "colore": _ROSSO},
        {"centro": centro, "dx": 0, "dy": -96, "etichetta": "N", "colore": _VERDE},
    ]
    etichetta_f = f"F={fmt(forza)} N" if forza is not None else "F"
    if inclinata == "su":
        dx_f, dy_f = 145, -70
    elif inclinata == "giu":
        dx_f, dy_f = 145, 70
    else:
        dx_f, dy_f = 145, 0
    forze.append({"centro": centro, "dx": dx_f, "dy": dy_f,
                  "etichetta": etichetta_f, "colore": _VIOLA})
    if inclinata:
        forze.append({"centro": centro, "dx": 130, "dy": 0,
                      "etichetta": "Fx", "colore": _GRIGIO, "spessore": 1.5})
        forze.append({"centro": centro, "dx": 0, "dy": -62 if inclinata == "su" else 62,
                      "etichetta": "Fy", "colore": _GRIGIO, "spessore": 1.5})
    if attrito:
        forze.append({"centro": centro, "dx": -125, "dy": 0,
                      "etichetta": "Fa", "colore": _ARANCIO})
    svg = diagramma_corpo_libero(
        titolo=f"Corpo libero — piano orizzontale, m={massa} kg",
        corpi=[{"centro": centro, "etichetta": f"m={massa} kg"}],
        forze=forze,
        note=("Tutte le forze partono dal centro del corpo.",
              "P verticale verso il basso; N perpendicolare al piano."),
    )
    if inclinata and angolo is not None:
        rad = math.radians(angolo)
        r = 46.0
        segno = -1 if inclinata == "giu" else 1
        svg.aggiungi(
            f"<path d='M {centro[0] + r:.3f},{centro[1]:.3f} A {r:.3f},{r:.3f} 0 0,"
            f"{0 if segno > 0 else 1} {centro[0] + r * math.cos(rad):.3f},"
            f"{centro[1] + segno * r * math.sin(rad):.3f}' fill='none' "
            "stroke='#333333' stroke-width='1.3'/>"
        )
        svg.testo(centro[0] + r + 14, centro[1] + segno * (r / 2 + 6),
                  f"θ={angolo}°", dimensione=11)
    return svg


def _fbd_atwood(m1: int, m2: int, *, uguali: bool = False) -> SVG:
    c1, c2 = (185, 175), (475, 175)
    forze = [
        {"centro": c1, "dx": 0, "dy": -88, "etichetta": "T", "colore": _BLU},
        {"centro": c1, "dx": 0, "dy": 88, "etichetta": "m1·g", "colore": _ROSSO},
        {"centro": c2, "dx": 0, "dy": -88, "etichetta": "T", "colore": _BLU},
        {"centro": c2, "dx": 0, "dy": 88, "etichetta": "m2·g", "colore": _ROSSO},
    ]
    svg = diagramma_corpo_libero(
        titolo="Corpo libero — macchina di Atwood",
        corpi=[{"centro": c1, "etichetta": f"m1={m1} kg"},
               {"centro": c2, "etichetta": f"m2={m2} kg"}],
        forze=forze,
        note=("La tensione è lungo la fune ed ha lo stesso modulo nei due rami.",),
    )
    if uguali:
        svg.testo(330, 310, "a=0: equilibrio", dimensione=11)
    else:
        svg.freccia(80, 230, 80, 290, colore="#111111", spessore=1.6)
        svg.testo(70, 260, "a(m1)", ancoraggio="end", dimensione=10)
        svg.freccia(580, 290, 580, 230, colore="#111111", spessore=1.6)
        svg.testo(590, 260, "a(m2)", dimensione=10)
    return svg


def _fbd_tavolo(m1: int, m2: int, *, attrito: bool = False) -> SVG:
    c1, c2 = (205, 175), (470, 175)
    forze = [
        {"centro": c1, "dx": 0, "dy": -82, "etichetta": "N", "colore": _VERDE},
        {"centro": c1, "dx": 0, "dy": 82, "etichetta": "P1=m1g", "colore": _ROSSO},
        {"centro": c1, "dx": 118, "dy": 0, "etichetta": "T", "colore": _BLU},
        {"centro": c2, "dx": 0, "dy": -82, "etichetta": "T", "colore": _BLU},
        {"centro": c2, "dx": 0, "dy": 82, "etichetta": "P2=m2g", "colore": _ROSSO},
    ]
    if attrito:
        forze.append({"centro": c1, "dx": -112, "dy": 0,
                      "etichetta": "Fa", "colore": _ARANCIO})
    svg = diagramma_corpo_libero(
        titolo="Corpo libero — tavolo con massa sospesa",
        corpi=[{"centro": c1, "etichetta": f"m1={m1} kg"},
               {"centro": c2, "etichetta": f"m2={m2} kg"}],
        forze=forze,
        note=("T lungo la fune, lontano dal cavo disegnato nella scena.",
              "L'attrito è opposto al moto di m1." if attrito else "Piano senza attrito."),
    )
    svg.freccia(100, 290, 200, 290, colore="#111111", spessore=1.6)
    svg.testo(210, 294, "a(m1)", dimensione=10)
    svg.freccia(560, 245, 560, 300, colore="#111111", spessore=1.6)
    svg.testo(570, 276, "a(m2)", dimensione=10)
    return svg


def _fbd_due_corpi(m1: int, m2: int, forza: int, *, attrito: bool = False) -> SVG:
    c1, c2 = (170, 175), (490, 175)
    forze = [
        {"centro": c1, "dx": 0, "dy": -78, "etichetta": "N1", "colore": _VERDE},
        {"centro": c1, "dx": 0, "dy": 78, "etichetta": "m1·g", "colore": _ROSSO},
        {"centro": c1, "dx": 100, "dy": 0, "etichetta": "T", "colore": _BLU},
        {"centro": c2, "dx": 0, "dy": -78, "etichetta": "N2", "colore": _VERDE},
        {"centro": c2, "dx": 0, "dy": 78, "etichetta": "m2·g", "colore": _ROSSO},
        {"centro": c2, "dx": -96, "dy": 0, "etichetta": "T", "colore": _BLU},
        {"centro": c2, "dx": 124, "dy": 0, "etichetta": f"F={fmt(forza)} N",
         "colore": _VIOLA},
    ]
    if attrito:
        forze.append({"centro": c1, "dx": -130, "dy": 0,
                      "etichetta": "f1", "colore": _ARANCIO})
        forze.append({"centro": c2, "dx": -140, "dy": 0,
                      "etichetta": "f2", "colore": _ARANCIO})
    return diagramma_corpo_libero(
        titolo="Corpo libero — due corpi collegati",
        corpi=[{"centro": c1, "etichetta": f"m1={m1} kg"},
               {"centro": c2, "etichetta": f"m2={m2} kg"}],
        forze=forze,
        note=("T ha versi opposti sui due corpi; F è nel verso del moto.",
              "Gli attriti sono opposti al moto." if attrito else "Piano senza attrito."),
    )


def _fbd_inclinato(massa: int, angolo: int, *, verso: str,
                   attrito: bool = False, accelerazione: str | None = None) -> SVG:
    rad = math.radians(angolo)
    s, c = math.sin(rad), math.cos(rad)
    centro = (330, 165)
    forze = [
        {"centro": centro, "dx": 0, "dy": 96, "etichetta": "P=mg", "colore": _ROSSO},
        {"centro": centro, "dx": 82 * s, "dy": -82 * c,
         "etichetta": "N", "colore": _VERDE},
        {"centro": centro, "dx": 92 * c, "dy": 92 * s,
         "etichetta": "mg·sinθ", "colore": _VIOLA, "dimensione": 10},
        {"centro": centro, "dx": -58 * s, "dy": 58 * c,
         "etichetta": "mg·cosθ", "colore": _GRIGIO, "dimensione": 10},
    ]
    if attrito:
        segno = -1 if verso == "giu" else 1
        forze.append({
            "centro": centro, "dx": segno * 72 * c, "dy": segno * 72 * s,
            "etichetta": "Fa", "colore": _ARANCIO,
        })
    svg = diagramma_corpo_libero(
        titolo=f"Corpo libero — piano inclinato di {angolo}°, m={massa} kg",
        corpi=[{"centro": centro, "etichetta": f"m={massa} kg"}],
        forze=forze,
        assi={"centro": centro, "x": (c, s), "y": (s, -c),
              "etichetta_x": "parallelo", "etichetta_y": "normale",
              "lunghezza": 112},
        note=("Le componenti del peso seguono gli assi parallelo e normale.",
              f"θ={angolo}°; il moto è verso il basso" if verso == "giu"
              else f"θ={angolo}°; il moto è verso l'alto"),
    )
    # L'accelerazione non è una forza: freccia separata, coerente con la
    # seconda legge usata nelle formule (F13: corpo in salita, a verso il basso).
    verso_a = accelerazione or verso
    inizio_a = (95, 250)
    segno_a = 1 if verso_a == "giu" else -1
    fine_a = (inizio_a[0] + segno_a * 100 * c, inizio_a[1] + segno_a * 100 * s)
    svg.freccia(*inizio_a, *fine_a, colore="#111111", spessore=1.6)
    svg.testo(fine_a[0] + 8, fine_a[1] - 6, "a (non è una forza)",
              dimensione=10, colore="#111111")
    return svg


def _fbd_ascensore(massa: int, verso: str) -> SVG:
    centro = (300, 175)
    forze = [
        {"centro": centro, "dx": 0, "dy": -92, "etichetta": "T", "colore": _BLU},
        {"centro": centro, "dx": 0, "dy": 92, "etichetta": "P=mg", "colore": _ROSSO},
    ]
    svg = diagramma_corpo_libero(
        titolo=f"Corpo libero — ascensore, m={massa} kg",
        corpi=[{"centro": centro, "etichetta": f"m={massa} kg"}],
        forze=forze,
        note=("T lungo il cavo verso l'alto; P verticale verso il basso.",),
    )
    if verso == "su":
        svg.freccia(520, 280, 520, 210, colore="#111111", spessore=1.6)
    else:
        svg.freccia(520, 210, 520, 280, colore="#111111", spessore=1.6)
    svg.testo(532, 245, "a (non è una forza)", dimensione=10, colore="#111111")
    return svg


def _figura_html(svg: SVG) -> str:
    return f"<div class='v8-figura-fisica'>{svg.a_svg()}</div>"


def _intestazione(tipo: str, dati: dict, corpo: str, scena: str) -> str:
    """Il testo mostra la situazione fisica; la soluzione mostra il corpo libero."""
    return testo_con_caso(tipo, dati, f"{corpo}{_figura_html(scena)}")


def fis_f01() -> list[str]:
    """F1. Piano orizzontale senza attrito."""
    m, f = _parametri("F01", lambda: (random.choice(_MASSINE),
                                      random.choice(_FORZE)))
    a, n = f / m, m * G
    scena = _fig_orizzontale(m, forza=f)
    fbd = _fbd_orizzontale(m, forza=f)
    testo = _intestazione(
        "fis_F01", {"m": m, "F": f},
        f"<p>Un corpo di massa {m} kg è appoggiato su un piano orizzontale "
        f"senza attrito. Su di esso agisce una forza orizzontale di "
        f"{fmt(f)} N. Calcola l'accelerazione e la reazione normale "
        f"(g={_g()} m/s²).</p>", scena,
    )
    soluzione = (
        "<p>Diagramma del corpo libero (tutte le forze partono dal centro "
        "del corpo):</p>" + _figura_html(fbd)
        + passaggi(
            f"<b>Dati:</b> m={m} kg, F={fmt(f)} N, g={_g()} m/s²; piano "
            "senza attrito.",
            "<b>Scelta degli assi e dei versi:</b> asse x orizzontale "
            "positivo nel verso della forza F, asse y verticale positivo "
            "verso l'alto.",
            "<b>Schema delle forze:</b> F orizzontale nel verso positivo, "
            "P=mg verticale verso il basso, N perpendicolare al piano verso "
            "l'alto; non c'è attrito.",
            "<b>Seconda legge di Newton (asse x):</b> " + mml_eq("F=m*a") + ".",
            "<b>Sviluppo algebrico:</b> " + mml_eq("a=F/m") + ".",
            f"<b>Sostituzione numerica:</b> a={fmt(f)}/{m}="
            f"{fmt(a, 4)} m/s².",
            "<b>Asse verticale:</b> " + mml_eq("N-m*g=0") + ", quindi "
            + mml_eq("N=m*g") + f"={m}·{_g()}={fmt(n)} N.",
            f"<b>Risultato con unità:</b> a={fmt(a)} m/s²; N={fmt(n)} N.",
            f"<b>Verifica finale:</b> m·a={m}·{fmt(a, 6)}="
            f"{fmt(m * a, 6)} N=F; N−m·g={fmt(n)}−{fmt(n)}=0 N.",
        )
        + risultato(f"a={fmt(a)} m/s²; N={fmt(n)} N")
    )
    return [testo, soluzione]


def fis_f02() -> list[str]:
    """F2. Piano orizzontale con attrito dinamico."""
    m, f, mu = _parametri(
        "F02",
        lambda: (random.choice(_MASSINE), random.choice(_FORZE),
                 random.choice(_MU)),
        lambda v: v[1] > v[2] * v[0] * G + 2,
    )
    n, fa, a = m * G, mu * m * G, (f - mu * m * G) / m
    scena = _fig_orizzontale(m, forza=f, attrito=True)
    fbd = _fbd_orizzontale(m, forza=f, attrito=True)
    testo = _intestazione(
        "fis_F02", {"m": m, "F": f, "mu": mu},
        f"<p>Un corpo di massa {m} kg scorre su un piano orizzontale con "
        f"attrito dinamico di coefficiente {fmt(mu)}. Una forza orizzontale "
        f"di {fmt(f)} N lo spinge nel verso del moto. Calcola "
        f"l'accelerazione (g={_g()} m/s²).</p>", scena,
    )
    soluzione = (
        "<p>Diagramma del corpo libero (tutte le forze partono dal centro "
        "del corpo):</p>" + _figura_html(fbd)
        + passaggi(
            f"<b>Dati:</b> m={m} kg, F={fmt(f)} N, μ={fmt(mu)}, "
            f"g={_g()} m/s².",
            "<b>Assi e versi:</b> asse x positivo nel verso del moto e della "
            "forza F, asse y positivo verso l'alto.",
            "<b>Schema delle forze:</b> F nel verso del moto, attrito Fa "
            "opposto al moto, peso P=mg verso il basso, normale N "
            "perpendicolare al piano.",
            "<b>Reazione normale:</b> " + mml_eq("N-m*g=0") + ", quindi "
            + mml_eq("N=m*g") + f"={m}·{_g()}={fmt(n)} N.",
            "<b>Attrito dinamico:</b> " + mml_eq("Fa=mu*N")
            + f"={fmt(mu)}·{fmt(n)}={fmt(fa)} N.",
            "<b>Seconda legge di Newton:</b> " + mml_eq("F-Fa=m*a")
            + ", da cui " + mml_eq("a=(F-Fa)/m") + ".",
            f"<b>Sostituzione numerica:</b> a=({fmt(f)}−{fmt(fa)})/{m}="
            f"{fmt(a, 6)} m/s².",
            f"<b>Risultato con unità:</b> a={fmt(a)} m/s².",
            f"<b>Verifica finale:</b> F−Fa={fmt(f)}−{fmt(fa)}="
            f"{fmt(f - fa, 4)} N; m·a={m}·{fmt(a, 6)}="
            f"{fmt(m * a, 4)} N; i due membri coincidono.",
        )
        + risultato(f"a={fmt(a)} m/s²")
    )
    return [testo, soluzione]


def fis_f03() -> list[str]:
    """F3. Forza inclinata verso l'alto con attrito."""
    m, f, angolo, mu = _parametri(
        "F03",
        lambda: (random.choice(_MASSINE), random.choice(_FORZE),
                 random.choice(_ANGOLI), random.choice(_MU)),
        lambda v: (v[0] * G - v[1] * math.sin(math.radians(v[2]))) > 5
        and (v[1] * math.cos(math.radians(v[2]))
             - v[3] * (v[0] * G - v[1] * math.sin(math.radians(v[2])))) > 0.5,
    )
    rad = math.radians(angolo)
    fx, fy = f * math.cos(rad), f * math.sin(rad)
    p, n, fa = m * G, m * G - fy, mu * (m * G - fy)
    a = (fx - fa) / m
    scena = _fig_orizzontale(m, forza=f, inclinata="su", attrito=True, angolo=angolo)
    fbd = _fbd_orizzontale(m, forza=f, inclinata="su", attrito=True, angolo=angolo)
    testo = _intestazione(
        "fis_F03", {"m": m, "F": f, "angolo": angolo, "mu": mu},
        f"<p>Una forza di {fmt(f)} N è applicata con un'inclinazione di "
        f"{angolo}° verso l'alto a un corpo di massa {m} kg su un piano "
        f"orizzontale con attrito dinamico μ={fmt(mu)}. Calcola "
        f"l'accelerazione (g={_g()} m/s²).</p>", scena,
    )
    soluzione = (
        "<p>Diagramma del corpo libero (tutte le forze partono dal centro "
        "del corpo):</p>" + _figura_html(fbd)
        + passaggi(
            f"<b>Dati:</b> m={m} kg, F={fmt(f)} N, θ={angolo}°, "
            f"μ={fmt(mu)}, g={_g()} m/s².",
            "<b>Assi e versi:</b> asse x orizzontale positivo nel verso "
            "della componente Fx, asse y positivo verso l'alto.",
            "<b>Schema e scomposizione:</b> " + mml_eq("Fx=F*cos(theta)")
            + " e " + mml_eq("Fy=F*sin(theta)")
            + f": Fx={fmt(fx, 4)} N, Fy={fmt(fy, 4)} N. La componente Fy "
            "è diretta verso l'alto, Fx nel verso del moto.",
            f"<b>Peso:</b> P=mg={m}·{_g()}={fmt(p, 4)} N.",
            "<b>Reazione normale:</b> " + mml_eq("N+Fy-m*g=0")
            + ", quindi " + mml_eq("N=m*g-Fy")
            + f"={fmt(p, 4)}−{fmt(fy, 4)}={fmt(n, 4)} N, positiva.",
            "<b>Attrito dinamico:</b> " + mml_eq("Fa=mu*N")
            + f"={fmt(mu)}·{fmt(n, 4)}={fmt(fa, 4)} N, opposto al moto.",
            "<b>Seconda legge di Newton (asse x):</b> "
            + mml_eq("Fx-Fa=m*a") + ", da cui "
            + mml_eq("a=(Fx-Fa)/m") + ".",
            f"<b>Sostituzione numerica:</b> a=({fmt(fx, 4)}−{fmt(fa, 4)})/{m}"
            f"={fmt(a, 6)} m/s².",
            f"<b>Risultato con unità:</b> a={fmt(a)} m/s².",
            f"<b>Verifica finale:</b> Fx−Fa={fmt(fx, 6)}−{fmt(fa, 6)}="
            f"{fmt(fx - fa, 4)} N; m·a={m}·{fmt(a, 6)}="
            f"{fmt(m * a, 4)} N; inoltre N+Fy−mg={fmt(n + fy - p, 4)} N.",
        )
        + risultato(f"a={fmt(a)} m/s²")
    )
    return [testo, soluzione]


def fis_f04() -> list[str]:
    """F4. Forza inclinata verso il basso con attrito."""
    m, f, angolo, mu = _parametri(
        "F04",
        lambda: (random.choice(_MASSINE), random.choice(_FORZE),
                 random.choice(_ANGOLI), random.choice(_MU)),
        lambda v: (v[1] * math.cos(math.radians(v[2]))
                   - v[3] * (v[0] * G + v[1] * math.sin(math.radians(v[2])))) > 0.5,
    )
    rad = math.radians(angolo)
    fx, fy = f * math.cos(rad), f * math.sin(rad)
    p, n, fa = m * G, m * G + fy, mu * (m * G + fy)
    a = (fx - fa) / m
    scena = _fig_orizzontale(m, forza=f, inclinata="giu", attrito=True, angolo=angolo)
    fbd = _fbd_orizzontale(m, forza=f, inclinata="giu", attrito=True, angolo=angolo)
    testo = _intestazione(
        "fis_F04", {"m": m, "F": f, "angolo": angolo, "mu": mu},
        f"<p>Una forza di {fmt(f)} N è applicata con un'inclinazione di "
        f"{angolo}° verso il basso a un corpo di massa {m} kg su un piano "
        f"orizzontale con attrito dinamico μ={fmt(mu)}. Calcola "
        f"l'accelerazione (g={_g()} m/s²).</p>", scena,
    )
    soluzione = (
        "<p>Diagramma del corpo libero (tutte le forze partono dal centro "
        "del corpo):</p>" + _figura_html(fbd)
        + passaggi(
            f"<b>Dati:</b> m={m} kg, F={fmt(f)} N, θ={angolo}°, "
            f"μ={fmt(mu)}, g={_g()} m/s².",
            "<b>Assi e versi:</b> asse x orizzontale positivo nel verso "
            "della componente Fx, asse y positivo verso l'alto.",
            "<b>Schema e scomposizione:</b> " + mml_eq("Fx=F*cos(theta)")
            + " e " + mml_eq("Fy=F*sin(theta)")
            + f": Fx={fmt(fx, 4)} N, Fy={fmt(fy, 4)} N. La componente Fy "
            "è diretta verso il basso e aumenta la normale.",
            f"<b>Peso:</b> P=mg={m}·{_g()}={fmt(p, 4)} N.",
            "<b>Reazione normale:</b> " + mml_eq("N-m*g-Fy=0")
            + ", quindi " + mml_eq("N=m*g+Fy")
            + f"={fmt(p, 4)}+{fmt(fy, 4)}={fmt(n, 4)} N.",
            "<b>Attrito dinamico:</b> " + mml_eq("Fa=mu*N")
            + f"={fmt(mu)}·{fmt(n, 4)}={fmt(fa, 4)} N, opposto al moto.",
            "<b>Seconda legge di Newton (asse x):</b> "
            + mml_eq("Fx-Fa=m*a") + ", da cui "
            + mml_eq("a=(Fx-Fa)/m") + ".",
            f"<b>Sostituzione numerica:</b> a=({fmt(fx, 4)}−{fmt(fa, 4)})/{m}"
            f"={fmt(a, 6)} m/s².",
            f"<b>Risultato con unità:</b> a={fmt(a)} m/s².",
            f"<b>Verifica finale:</b> Fx−Fa={fmt(fx, 6)}−{fmt(fa, 6)}="
            f"{fmt(fx - fa, 4)} N; m·a={m}·{fmt(a, 6)}="
            f"{fmt(m * a, 4)} N; inoltre N−mg−Fy={fmt(n - p - fy, 4)} N.",
        )
        + risultato(f"a={fmt(a)} m/s²")
    )
    return [testo, soluzione]

def fis_f05() -> list[str]:
    """F5. Macchina di Atwood con masse diverse."""
    m1, m2 = _parametri(
        "F05",
        lambda: (random.choice((5, 6, 7, 8, 9, 10, 11, 12)),
                 random.choice((2, 3, 4, 5, 6, 7))),
        lambda v: v[0] > v[1],
    )
    a = (m1 - m2) * G / (m1 + m2)
    t1, t2 = m1 * (G - a), m2 * (G + a)
    scena = _fig_atwood(m1, m2)
    fbd = _fbd_atwood(m1, m2)
    testo = _intestazione(
        "fis_F05", {"m1": m1, "m2": m2},
        f"<p>Due masse di {m1} kg e {m2} kg sono collegate da una fune "
        f"ideale passante su una carrucola ideale. La massa di {m1} kg è "
        f"più pesante e scende. Calcola accelerazione e tensione "
        f"(g={_g()} m/s²).</p>", scena,
    )
    soluzione = (
        "<p>Diagramma del corpo libero (tutte le forze partono dal centro "
        "del corpo):</p>" + _figura_html(fbd)
        + passaggi(
            f"<b>Dati:</b> m1={m1} kg, m2={m2} kg, g={_g()} m/s²; fune e "
            "carrucola ideali.",
            "<b>Assi e versi:</b> per m1 asse verticale positivo verso il "
            "basso (m1 scende); per m2 asse verticale positivo verso "
            "l'alto (m2 sale). La tensione ha lo stesso modulo nei due rami.",
            "<b>Schema delle forze:</b> su m1 peso m1g verso il basso e T "
            "verso l'alto; su m2 peso m2g verso il basso e T verso l'alto.",
            "<b>Seconda legge di Newton:</b> " + mml_eq("m1*g-T=m1*a")
            + " per la massa che scende; " + mml_eq("T-m2*g=m2*a")
            + " per quella che sale.",
            "<b>Sviluppo algebrico:</b> sommando le due equazioni: "
            + mml_eq("(m1-m2)*g=(m1+m2)*a") + ", quindi "
            + mml_eq("a=(m1-m2)*g/(m1+m2)") + ".",
            f"<b>Sostituzione numerica:</b> a=({m1}−{m2})·{_g()}/"
            f"({m1}+{m2})={fmt(a, 6)} m/s².",
            "<b>Tensione:</b> " + mml_eq("T=m1*(g-a)")
            + f"={m1}·({_g()}−{fmt(a, 6)})={fmt(t1, 6)} N.",
            "<b>Verifica finale:</b> m1·g−T="
            f"{fmt(m1 * G - t1, 4)} N=m1·a={fmt(m1 * a, 4)} N; "
            f"T−m2·g={fmt(t2 - m2 * G, 4)} N=m2·a={fmt(m2 * a, 4)} N; "
            f"T=m2(g+a)={fmt(t2, 4)} N come dalla seconda equazione.",
            f"<b>Risultato con unità:</b> a={fmt(a)} m/s²; T={fmt(t1)} N.",
        )
        + risultato(f"a={fmt(a)} m/s²; T={fmt(t1)} N")
    )
    return [testo, soluzione]


def fis_f06() -> list[str]:
    """F6. Macchina di Atwood con masse uguali."""
    m = _parametri(
        "F06",
        lambda: (random.choice((3, 4, 5, 6, 7, 8, 9, 10, 11, 12,
                                14, 15, 16, 18, 20, 22, 24, 25, 28, 30)),),
    )[0]
    m1 = m2 = m
    a, t = 0.0, m * G
    scena = _fig_atwood(m1, m2, uguali=True)
    fbd = _fbd_atwood(m1, m2, uguali=True)
    testo = _intestazione(
        "fis_F06", {"m1": m1, "m2": m2},
        f"<p>Nella macchina di Atwood le due masse sono uguali e valgono "
        f"{m} kg. Fune e carrucola sono ideali. Calcola accelerazione e "
        f"tensione (g={_g()} m/s²).</p>", scena,
    )
    soluzione = (
        "<p>Diagramma del corpo libero (tutte le forze partono dal centro "
        "del corpo):</p>" + _figura_html(fbd)
        + passaggi(
            f"<b>Dati:</b> m1=m2={m} kg, g={_g()} m/s²; fune e carrucola "
            "ideali.",
            "<b>Assi e versi:</b> asse verticale positivo verso il basso "
            "per ciascuna massa; non c'è un verso di moto prevalente.",
            "<b>Schema delle forze:</b> peso m·g verso il basso e tensione "
            "T verso l'alto su entrambi i corpi.",
            "<b>Seconda legge di Newton:</b> " + mml_eq("m*g-T=m*a")
            + " e " + mml_eq("T-m*g=m*a") + ".",
            "<b>Sviluppo algebrico:</b> sommando: "
            + mml_eq("0=2*m*a") + ", quindi " + mml_eq("a=0") + ".",
            f"<b>Sostituzione numerica:</b> a=0 m/s²; T=mg="
            f"{m}·{_g()}={fmt(t)} N.",
            f"<b>Risultato con unità:</b> a={fmt(a)} m/s²; T={fmt(t)} N.",
            f"<b>Verifica finale:</b> m·g−T={fmt(m * G - t)} N=m·a="
            f"{fmt(m * a)} N; T−m·g={fmt(t - m * G)} N=m·a={fmt(m * a)} N.",
        )
        + risultato(f"a={fmt(a)} m/s²; T={fmt(t)} N")
    )
    return [testo, soluzione]


def fis_f07() -> list[str]:
    """F7. Tavolo e massa sospesa, senza attrito."""
    m1, m2 = _parametri(
        "F07",
        lambda: (random.choice((3, 5, 6, 7, 8, 9, 10)),
                 random.choice((2, 3, 4, 5, 6, 7))),
    )
    a, t = m2 * G / (m1 + m2), m1 * (m2 * G / (m1 + m2))
    scena = _fig_tavolo(m1, m2)
    fbd = _fbd_tavolo(m1, m2)
    testo = _intestazione(
        "fis_F07", {"m1": m1, "m2": m2},
        f"<p>Un corpo di massa {m1} kg è su un tavolo senza attrito ed è "
        f"collegato a una massa sospesa di {m2} kg da fune e carrucola "
        f"ideali. La massa sospesa scende. Calcola accelerazione e "
        f"tensione (g={_g()} m/s²).</p>", scena,
    )
    soluzione = (
        "<p>Diagramma del corpo libero (tutte le forze partono dal centro "
        "del corpo):</p>" + _figura_html(fbd)
        + passaggi(
            f"<b>Dati:</b> m1={m1} kg, m2={m2} kg, g={_g()} m/s²; piano "
            "senza attrito, fune e carrucola ideali.",
            "<b>Assi e versi:</b> asse orizzontale positivo verso la "
            "carrucola per il corpo sul tavolo; asse verticale positivo "
            "verso il basso per la massa sospesa, che scende.",
            "<b>Schema delle forze:</b> sul corpo sul tavolo T verso la "
            "carrucola, peso m1g e normale N; sulla massa sospesa peso "
            "m2g verso il basso e T verso l'alto, con la stessa tensione.",
            "<b>Seconda legge di Newton:</b> " + mml_eq("T=m1*a")
            + " per il corpo sul tavolo; " + mml_eq("m2*g-T=m2*a")
            + " per la massa sospesa.",
            "<b>Sviluppo algebrico:</b> sommando: "
            + mml_eq("m2*g=(m1+m2)*a") + ", quindi "
            + mml_eq("a=m2*g/(m1+m2)") + ".",
            f"<b>Sostituzione numerica:</b> a={m2}·{_g()}/({m1}+{m2})="
            f"{fmt(a, 6)} m/s².",
            "<b>Tensione:</b> " + mml_eq("T=m1*a")
            + f"={m1}·{fmt(a, 6)}={fmt(t, 6)} N.",
            f"<b>Risultato con unità:</b> a={fmt(a)} m/s²; T={fmt(t)} N.",
            f"<b>Verifica finale:</b> T={fmt(t, 6)} N=m1·a="
            f"{fmt(m1 * a, 6)} N; m2·g−T={fmt(m2 * G - t, 6)} N="
            f"m2·a={fmt(m2 * a, 6)} N.",
        )
        + risultato(f"a={fmt(a)} m/s²; T={fmt(t)} N")
    )
    return [testo, soluzione]


def fis_f08() -> list[str]:
    """F8. Tavolo e massa sospesa, con attrito dinamico."""
    m1, m2, mu = _parametri(
        "F08",
        lambda: (random.choice((4, 5, 6, 7, 8)),
                 random.choice((3, 4, 5, 6, 7, 8)), random.choice(_MU)),
        lambda v: v[1] * G > v[2] * v[0] * G + 2,
    )
    n, fa = m1 * G, mu * m1 * G
    a = (m2 * G - fa) / (m1 + m2)
    t = m1 * a + fa
    scena = _fig_tavolo(m1, m2, attrito=True)
    fbd = _fbd_tavolo(m1, m2, attrito=True)
    testo = _intestazione(
        "fis_F08", {"m1": m1, "m2": m2, "mu": mu},
        f"<p>Un corpo di massa {m1} kg è su un tavolo con attrito dinamico "
        f"μ={fmt(mu)} ed è collegato a una massa sospesa di {m2} kg da "
        f"fune e carrucola ideali. La massa sospesa scende. Calcola "
        f"accelerazione e tensione (g={_g()} m/s²).</p>", scena,
    )
    soluzione = (
        "<p>Diagramma del corpo libero (tutte le forze partono dal centro "
        "del corpo):</p>" + _figura_html(fbd)
        + passaggi(
            f"<b>Dati:</b> m1={m1} kg, m2={m2} kg, μ={fmt(mu)}, "
            f"g={_g()} m/s²; fune e carrucola ideali.",
            "<b>Assi e versi:</b> asse orizzontale positivo verso la "
            "carrucola per il corpo sul tavolo; asse verticale positivo "
            "verso il basso per la massa sospesa.",
            "<b>Schema delle forze:</b> sul corpo sul tavolo T verso la "
            "carrucola e attrito Fa opposto al moto; sulla massa sospesa "
            "peso m2g verso il basso e T verso l'alto.",
            "<b>Reazione normale e attrito:</b> " + mml_eq("N=m1*g")
            + f"={m1}·{_g()}={fmt(n)} N; " + mml_eq("Fa=mu*N")
            + f"={fmt(mu)}·{fmt(n)}={fmt(fa)} N.",
            "<b>Seconda legge di Newton:</b> " + mml_eq("T-Fa=m1*a")
            + " e " + mml_eq("m2*g-T=m2*a") + ".",
            "<b>Sviluppo algebrico:</b> sommando: "
            + mml_eq("m2*g-Fa=(m1+m2)*a") + ", da cui "
            + mml_eq("a=(m2*g-Fa)/(m1+m2)") + ".",
            f"<b>Sostituzione numerica:</b> a=({fmt(m2 * G)}−{fmt(fa)})/"
            f"({m1}+{m2})={fmt(a, 6)} m/s².",
            "<b>Tensione:</b> " + mml_eq("T=m1*a+Fa")
            + f"={m1}·{fmt(a, 6)}+{fmt(fa)}={fmt(t, 6)} N.",
            f"<b>Risultato con unità:</b> a={fmt(a)} m/s²; T={fmt(t)} N.",
            f"<b>Verifica finale:</b> T−Fa={fmt(t - fa, 6)} N="
            f"m1·a={fmt(m1 * a, 6)} N; m2·g−T={fmt(m2 * G - t, 6)} N="
            f"m2·a={fmt(m2 * a, 6)} N; m2·g={fmt(m2 * G)} N è maggiore "
            f"di Fa={fmt(fa)} N.",
        )
        + risultato(f"a={fmt(a)} m/s²; T={fmt(t)} N")
    )
    return [testo, soluzione]


def fis_f09() -> list[str]:
    """F9. Due corpi su piano orizzontale senza attrito."""
    m1, m2, f = _parametri(
        "F09",
        lambda: (random.choice((3, 4, 5, 6, 7, 8)),
                 random.choice((2, 3, 4, 5, 6, 7)),
                 random.choice((20, 25, 30, 35, 40, 45, 50))),
    )
    a, t = f / (m1 + m2), m1 * (f / (m1 + m2))
    scena = _fig_due_corpi(m1, m2, f)
    fbd = _fbd_due_corpi(m1, m2, f)
    testo = _intestazione(
        "fis_F09", {"m1": m1, "m2": m2, "F": f},
        f"<p>Due corpi di masse {m1} kg e {m2} kg sono collegati da una "
        f"fune ideale su un piano orizzontale senza attrito. La forza "
        f"F={fmt(f)} N agisce verso destra sul corpo di massa {m2} kg. "
        f"Calcola accelerazione e tensione.</p>", scena,
    )
    soluzione = (
        "<p>Diagramma del corpo libero (tutte le forze partono dal centro "
        "del corpo):</p>" + _figura_html(fbd)
        + passaggi(
            f"<b>Dati:</b> m1={m1} kg, m2={m2} kg, F={fmt(f)} N; piano "
            "senza attrito, fune ideale.",
            "<b>Assi e versi:</b> asse x orizzontale positivo verso destra "
            "per entrambi i corpi, cioè nel verso di F.",
            "<b>Schema delle forze:</b> F verso destra su m2; tensione T "
            "verso destra su m1 e verso sinistra su m2; pesi e normali "
            "si annullano sull'asse verticale.",
            "<b>Seconda legge di Newton per il sistema:</b> "
            + mml_eq("F=(m1+m2)*a") + ", da cui "
            + mml_eq("a=F/(m1+m2)") + ".",
            f"<b>Sostituzione numerica:</b> a={fmt(f)}/({m1}+{m2})="
            f"{fmt(a, 6)} m/s².",
            "<b>Tensione dal corpo 1:</b> " + mml_eq("T=m1*a")
            + f"={m1}·{fmt(a, 6)}={fmt(t, 6)} N.",
            f"<b>Risultato con unità:</b> a={fmt(a)} m/s²; T={fmt(t)} N.",
            f"<b>Verifica finale:</b> (m1+m2)·a={m1 + m2}·{fmt(a, 6)}="
            f"{fmt((m1 + m2) * a, 6)} N=F; T={fmt(t, 6)} N=m1·a; "
            f"F−T={fmt(f - t, 6)} N=m2·a={fmt(m2 * a, 6)} N.",
        )
        + risultato(f"a={fmt(a)} m/s²; T={fmt(t)} N")
    )
    return [testo, soluzione]


def fis_f10() -> list[str]:
    """F10. Due corpi su piano orizzontale con attrito dinamico."""
    m1, m2, f, mu = _parametri(
        "F10",
        lambda: (random.choice((3, 4, 5, 6, 7, 8)),
                 random.choice((2, 3, 4, 5, 6, 7)),
                 random.choice((25, 30, 35, 40, 45, 50, 55)),
                 random.choice((0.10, 0.15, 0.20))),
        lambda v: v[2] > v[3] * (v[0] + v[1]) * G + 2,
    )
    f1, f2 = mu * m1 * G, mu * m2 * G
    a = (f - f1 - f2) / (m1 + m2)
    t = m1 * a + f1
    scena = _fig_due_corpi(m1, m2, f, attrito=True)
    fbd = _fbd_due_corpi(m1, m2, f, attrito=True)
    testo = _intestazione(
        "fis_F10", {"m1": m1, "m2": m2, "F": f, "mu": mu},
        f"<p>Due corpi di masse {m1} kg e {m2} kg sono collegati da una "
        f"fune ideale su un piano orizzontale con attrito dinamico "
        f"comune μ={fmt(mu)}. La forza F={fmt(f)} N agisce verso destra "
        f"sul corpo di massa {m2} kg. Calcola accelerazione e tensione "
        f"(g={_g()} m/s²).</p>", scena,
    )
    soluzione = (
        "<p>Diagramma del corpo libero (tutte le forze partono dal centro "
        "del corpo):</p>" + _figura_html(fbd)
        + passaggi(
            f"<b>Dati:</b> m1={m1} kg, m2={m2} kg, F={fmt(f)} N, "
            f"μ={fmt(mu)}, g={_g()} m/s².",
            "<b>Assi e versi:</b> asse x positivo verso destra per entrambi "
            "i corpi, nel verso di F e del moto.",
            "<b>Schema delle forze:</b> F verso destra su m2; tensioni T "
            "opposte sui due corpi; attriti f1 e f2 verso sinistra, "
            "opposti al moto; pesi e normali si annullano in verticale.",
            "<b>Attriti dinamici:</b> " + mml_eq("f1=mu*m1*g")
            + f"={fmt(mu)}·{m1}·{_g()}={fmt(f1)} N; " + mml_eq("f2=mu*m2*g")
            + f"={fmt(mu)}·{m2}·{_g()}={fmt(f2)} N.",
            "<b>Seconda legge di Newton per il sistema:</b> "
            + mml_eq("F-f1-f2=(m1+m2)*a") + ", quindi "
            + mml_eq("a=(F-f1-f2)/(m1+m2)") + ".",
            f"<b>Sostituzione numerica:</b> a=({fmt(f)}−{fmt(f1)}−"
            f"{fmt(f2)})/({m1}+{m2})={fmt(a, 6)} m/s².",
            "<b>Tensione dal corpo 1:</b> " + mml_eq("T-f1=m1*a")
            + ", quindi " + mml_eq("T=m1*a+f1")
            + f"={m1}·{fmt(a, 6)}+{fmt(f1)}={fmt(t, 6)} N.",
            f"<b>Risultato con unità:</b> a={fmt(a)} m/s²; T={fmt(t)} N.",
            f"<b>Verifica finale:</b> F−f1−f2={fmt(f - f1 - f2, 6)} N="
            f"(m1+m2)·a={fmt((m1 + m2) * a, 6)} N; T−f1="
            f"{fmt(t - f1, 6)} N=m1·a={fmt(m1 * a, 6)} N; "
            f"F−T−f2={fmt(f - t - f2, 6)} N=m2·a={fmt(m2 * a, 6)} N.",
        )
        + risultato(f"a={fmt(a)} m/s²; T={fmt(t)} N")
    )
    return [testo, soluzione]

def fis_f11() -> list[str]:
    """F11. Piano inclinato senza attrito."""
    m, angolo = _parametri(
        "F11",
        lambda: (random.choice((3, 4, 6, 7, 8, 9, 10, 12)),
                 random.choice(_ANGOLI)),
    )
    rad = math.radians(angolo)
    p = m * G
    p_par, p_perp = m * G * math.sin(rad), m * G * math.cos(rad)
    n, a = p_perp, G * math.sin(rad)
    scena = _fig_inclinato(m, angolo, verso="giu")
    fbd = _fbd_inclinato(m, angolo, verso="giu", accelerazione="giu")
    testo = _intestazione(
        "fis_F11", {"m": m, "angolo": angolo, "verso": "giu"},
        f"<p>Un corpo di massa {m} kg scende senza attrito su un piano "
        f"inclinato di {angolo}°. Calcola l'accelerazione lungo il piano "
        f"e la reazione normale (g={_g()} m/s²).</p>", scena,
    )
    soluzione = (
        "<p>Diagramma del corpo libero (tutte le forze partono dal centro "
        "del corpo):</p>" + _figura_html(fbd)
        + passaggi(
            f"<b>Dati:</b> m={m} kg, θ={angolo}°, g={_g()} m/s²; piano "
            "senza attrito, corpo in discesa.",
            "<b>Assi e versi:</b> asse parallelo al piano positivo verso "
            "il basso lungo la superficie; asse perpendicolare positivo "
            "lontano dal piano.",
            "<b>Schema e scomposizione del peso:</b> P=mg è verticale "
            "verso il basso; " + mml_eq("Ppar=m*g*sin(theta)")
            + " è lungo il piano verso il basso; "
            + mml_eq("Pperp=m*g*cos(theta)") + " è perpendicolare al piano.",
            f"<b>Valori:</b> P={m}·{_g()}={fmt(p, 4)} N; "
            f"Ppar={fmt(p_par, 4)} N; Pperp={fmt(p_perp, 4)} N.",
            "<b>Seconda legge di Newton:</b> sull'asse parallelo "
            + mml_eq("m*a=m*g*sin(theta)")
            + "; sull'asse perpendicolare " + mml_eq("N-m*g*cos(theta)=0")
            + ".",
            "<b>Sviluppo algebrico:</b> " + mml_eq("a=g*sin(theta)")
            + " e " + mml_eq("N=m*g*cos(theta)") + ".",
            f"<b>Sostituzione numerica:</b> a={_g()}·sin({angolo}°)="
            f"{fmt(a, 6)} m/s²; N={m}·{_g()}·cos({angolo}°)="
            f"{fmt(n, 6)} N.",
            f"<b>Risultato con unità:</b> a={fmt(a)} m/s²; N={fmt(n)} N.",
            f"<b>Verifica finale:</b> m·a={m}·{fmt(a, 6)}="
            f"{fmt(m * a, 6)} N=Ppar={fmt(p_par, 6)} N; "
            f"N={fmt(n, 6)} N=Pperp={fmt(p_perp, 6)} N.",
        )
        + risultato(f"a={fmt(a)} m/s²; N={fmt(n)} N")
    )
    return [testo, soluzione]


def fis_f12() -> list[str]:
    """F12. Piano inclinato con attrito, corpo in discesa."""
    m, angolo, mu = _parametri(
        "F12",
        lambda: (random.choice((4, 5, 6, 7, 8, 9)),
                 random.choice((20, 25, 30, 35, 40)),
                 random.choice((0.10, 0.15, 0.20, 0.25))),
        lambda v: math.sin(math.radians(v[1]))
        > v[2] * math.cos(math.radians(v[1])),
    )
    rad = math.radians(angolo)
    p, p_par, p_perp = m * G, m * G * math.sin(rad), m * G * math.cos(rad)
    n, fa = p_perp, mu * p_perp
    a = (p_par - fa) / m
    scena = _fig_inclinato(m, angolo, verso="giu", attrito=True)
    fbd = _fbd_inclinato(m, angolo, verso="giu", attrito=True, accelerazione="giu")
    testo = _intestazione(
        "fis_F12", {"m": m, "angolo": angolo, "mu": mu, "verso": "giu"},
        f"<p>Un corpo di massa {m} kg scende su un piano inclinato di "
        f"{angolo}° con attrito dinamico μ={fmt(mu)}. Calcola "
        f"l'accelerazione verso il basso (g={_g()} m/s²).</p>", scena,
    )
    soluzione = (
        "<p>Diagramma del corpo libero (tutte le forze partono dal centro "
        "del corpo):</p>" + _figura_html(fbd)
        + passaggi(
            f"<b>Dati:</b> m={m} kg, θ={angolo}°, μ={fmt(mu)}, "
            f"g={_g()} m/s²; corpo in discesa.",
            "<b>Assi e versi:</b> asse parallelo positivo verso il basso "
            "lungo il piano; asse perpendicolare positivo lontano dal piano.",
            "<b>Schema e scomposizione:</b> P=mg verticale verso il basso, "
            + mml_eq("Ppar=m*g*sin(theta)") + " lungo il piano verso il basso, "
            + mml_eq("Pperp=m*g*cos(theta)") + " perpendicolare al piano; "
            "l'attrito è verso l'alto lungo il piano, opposto al moto.",
            f"<b>Valori:</b> P={fmt(p, 4)} N; Ppar={fmt(p_par, 4)} N; "
            f"N=Pperp={fmt(n, 4)} N; Fa=μN={fmt(fa, 4)} N.",
            "<b>Seconda legge di Newton:</b> " + mml_eq("m*g*sin(theta)-Fa=m*a")
            + "; sull'asse perpendicolare " + mml_eq("N-m*g*cos(theta)=0")
            + ".",
            "<b>Sviluppo algebrico:</b> "
            + mml_eq("a=(m*g*sin(theta)-Fa)/m")
            + ", con " + mml_eq("Fa=mu*m*g*cos(theta)") + ".",
            f"<b>Sostituzione numerica:</b> a=({fmt(p_par, 4)}−"
            f"{fmt(fa, 4)})/{m}={fmt(a, 6)} m/s².",
            f"<b>Risultato con unità:</b> a={fmt(a)} m/s² verso il basso "
            "lungo il piano.",
            f"<b>Verifica finale:</b> mg·sinθ−Fa={fmt(p_par - fa, 6)} N="
            f"m·a={fmt(m * a, 6)} N; N−mg·cosθ={fmt(n - p_perp, 4)} N; "
            f"a positivo perché mg·sinθ={fmt(p_par, 4)} N è maggiore di "
            f"Fa={fmt(fa, 4)} N.",
        )
        + risultato(f"a={fmt(a)} m/s²")
    )
    return [testo, soluzione]


def fis_f13() -> list[str]:
    """F13. Piano inclinato con attrito, corpo in salita."""
    m, angolo, mu = _parametri(
        "F13",
        lambda: (random.choice((4, 5, 6, 7, 8, 9)),
                 random.choice((20, 25, 30, 35, 40)),
                 random.choice((0.10, 0.15, 0.20, 0.25))),
    )
    rad = math.radians(angolo)
    p, p_par, p_perp = m * G, m * G * math.sin(rad), m * G * math.cos(rad)
    n, fa = p_perp, mu * p_perp
    a = (p_par + fa) / m
    scena = _fig_inclinato(m, angolo, verso="su", attrito=True)
    fbd = _fbd_inclinato(m, angolo, verso="su", attrito=True, accelerazione="giu")
    testo = _intestazione(
        "fis_F13", {"m": m, "angolo": angolo, "mu": mu, "verso": "su"},
        f"<p>Un corpo di massa {m} kg sta salendo su un piano inclinato di "
        f"{angolo}° con attrito dinamico μ={fmt(mu)}, senza forze esterne "
        f"applicate. Calcola l'accelerazione (g={_g()} m/s²).</p>", scena,
    )
    soluzione = (
        "<p>Diagramma del corpo libero (tutte le forze partono dal centro "
        "del corpo):</p>" + _figura_html(fbd)
        + passaggi(
            f"<b>Dati:</b> m={m} kg, θ={angolo}°, μ={fmt(mu)}, "
            f"g={_g()} m/s²; corpo in salita, nessuna forza esterna.",
            "<b>Assi e versi:</b> asse parallelo positivo verso il basso "
            "lungo il piano, cioè opposto al moto iniziale; asse "
            "perpendicolare positivo lontano dal piano.",
            "<b>Schema e scomposizione:</b> P=mg verticale verso il basso; "
            + mml_eq("Ppar=m*g*sin(theta)") + " è diretto verso il basso lungo "
            "il piano; " + mml_eq("Pperp=m*g*cos(theta)")
            + " è perpendicolare al piano. Il corpo sale, quindi l'attrito "
            "è anch'esso verso il basso lungo il piano.",
            f"<b>Valori:</b> P={fmt(p, 4)} N; Ppar={fmt(p_par, 4)} N; "
            f"N=Pperp={fmt(n, 4)} N; Fa=μN={fmt(fa, 4)} N.",
            "<b>Seconda legge di Newton:</b> "
            + mml_eq("m*g*sin(theta)+Fa=m*a")
            + "; sull'asse perpendicolare " + mml_eq("N-m*g*cos(theta)=0")
            + ".",
            "<b>Sviluppo algebrico:</b> "
            + mml_eq("a=(m*g*sin(theta)+Fa)/m")
            + ", con " + mml_eq("Fa=mu*m*g*cos(theta)") + ".",
            f"<b>Sostituzione numerica:</b> a=({fmt(p_par, 4)}+"
            f"{fmt(fa, 4)})/{m}={fmt(a, 6)} m/s².",
            f"<b>Risultato con unità:</b> a={fmt(a)} m/s² verso il basso "
            "lungo il piano.",
            f"<b>Verifica finale:</b> mg·sinθ+Fa={fmt(p_par + fa, 6)} N="
            f"m·a={fmt(m * a, 6)} N; N−mg·cosθ={fmt(n - p_perp, 4)} N; "
            "l'attrito è opposto al moto in salita, non alla sola forza peso.",
        )
        + risultato(f"a={fmt(a)} m/s²")
    )
    return [testo, soluzione]


def fis_f14() -> list[str]:
    """F14. Corpo in ascensore con accelerazione verso l'alto."""
    m, a = _parametri(
        "F14",
        lambda: (random.choice((45, 50, 55, 65, 70, 75, 80)),
                 random.choice((0.50, 1.00, 2.00, 2.50, 3.00))),
    )
    p, t = m * G, m * (G + a)
    scena = _fig_ascensore(m, "su")
    fbd = _fbd_ascensore(m, "su")
    testo = _intestazione(
        "fis_F14", {"m": m, "a": a},
        f"<p>Un corpo di massa {m} kg è in un ascensore che accelera "
        f"verso l'alto con a={fmt(a)} m/s². Calcola la tensione T del cavo "
        f"di sostegno (g={_g()} m/s²).</p>", scena,
    )
    soluzione = (
        "<p>Diagramma del corpo libero (tutte le forze partono dal centro "
        "del corpo):</p>" + _figura_html(fbd)
        + passaggi(
            f"<b>Dati:</b> m={m} kg, a={fmt(a)} m/s² verso l'alto, "
            f"g={_g()} m/s².",
            "<b>Assi e versi:</b> asse verticale positivo verso l'alto, "
            "coincidente con il verso dell'accelerazione.",
            "<b>Schema delle forze:</b> tensione T del cavo verso l'alto e "
            "peso P=mg verticale verso il basso.",
            f"<b>Peso:</b> P=mg={m}·{_g()}={fmt(p)} N.",
            "<b>Seconda legge di Newton:</b> " + mml_eq("T-m*g=m*a")
            + ", da cui " + mml_eq("T=m*(g+a)") + ".",
            f"<b>Sostituzione numerica:</b> T={m}·({_g()}+{fmt(a)})="
            f"{fmt(t, 6)} N.",
            f"<b>Risultato con unità:</b> T={fmt(t)} N.",
            f"<b>Verifica finale:</b> T−mg={fmt(t - p, 6)} N="
            f"m·a={m}·{fmt(a)} ={fmt(m * a, 6)} N.",
        )
        + risultato(f"T={fmt(t)} N")
    )
    return [testo, soluzione]


def fis_f15() -> list[str]:
    """F15. Corpo in ascensore con accelerazione verso il basso."""
    m, a = _parametri(
        "F15",
        lambda: (random.choice((45, 50, 55, 65, 70, 75, 80)),
                 random.choice((0.50, 1.00, 2.00, 2.50, 3.00))),
        lambda v: v[1] < G,
    )
    p, t = m * G, m * (G - a)
    scena = _fig_ascensore(m, "giu")
    fbd = _fbd_ascensore(m, "giu")
    testo = _intestazione(
        "fis_F15", {"m": m, "a": a},
        f"<p>Un corpo di massa {m} kg è in un ascensore che accelera "
        f"verso il basso con a={fmt(a)} m/s², minore di g={_g()} m/s². "
        f"Calcola la tensione T del cavo di sostegno.</p>", scena,
    )
    soluzione = (
        "<p>Diagramma del corpo libero (tutte le forze partono dal centro "
        "del corpo):</p>" + _figura_html(fbd)
        + passaggi(
            f"<b>Dati:</b> m={m} kg, a={fmt(a)} m/s² verso il basso, "
            f"g={_g()} m/s², con a&lt;g.",
            "<b>Assi e versi:</b> asse verticale positivo verso il basso, "
            "coincidente con il verso dell'accelerazione.",
            "<b>Schema delle forze:</b> peso P=mg verticale verso il basso "
            "e tensione T del cavo verso l'alto.",
            f"<b>Peso:</b> P=mg={m}·{_g()}={fmt(p)} N.",
            "<b>Seconda legge di Newton:</b> " + mml_eq("m*g-T=m*a")
            + ", da cui " + mml_eq("T=m*(g-a)") + ".",
            f"<b>Sostituzione numerica:</b> T={m}·({_g()}−{fmt(a)})="
            f"{fmt(t, 6)} N.",
            f"<b>Risultato con unità:</b> T={fmt(t)} N.",
            f"<b>Verifica finale:</b> mg−T={fmt(p - t, 6)} N="
            f"m·a={m}·{fmt(a)} ={fmt(m * a, 6)} N; T positivo perché "
            f"a={fmt(a)} m/s² è minore di g={_g()} m/s².",
        )
        + risultato(f"T={fmt(t)} N")
    )
    return [testo, soluzione]
