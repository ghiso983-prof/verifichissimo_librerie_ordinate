"""Generatori matematici V8 per la libreria unica di collaudo.

Ogni funzione restituisce ``[testo, soluzione]`` con HTML inline.  Il testo
comincia sempre dal commento ``testo_con_caso`` e la soluzione contiene un
unico marcatore ``data-v8='risultato'``.  I risultati marcati sono ASCII:
``sqrt(...)``, ``U``, ``+oo``, ``-oo``, ``<=`` e ``>=``.
"""

from __future__ import annotations

import math
import os
import random
import re
import sys
from fractions import Fraction
from typing import Any, Iterable

# La cartella ``metodi`` è già in sys.path nell'applicazione; le righe
# seguenti rendono il modulo importabile anche nei controlli da riga di comando.
_CARTELLA_METODI = os.path.dirname(os.path.abspath(__file__))
_RADICE_PROGETTO = os.path.dirname(_CARTELLA_METODI)
for _percorso in (_RADICE_PROGETTO, _CARTELLA_METODI):
    if _percorso not in sys.path:
        sys.path.insert(0, _percorso)

from collaudo_v8_comune import (  # noqa: E402
    fmt,
    frazione_html,
    mml,
    mml_eq,
    nuovo_valore,
    passaggi,
    risultato,
    testo_con_caso,
)
from Frazioni import (  # noqa: E402
    FrazioneAlgebrica,
    elimina_denominatori,
    elimina_denominatori_strutturato,
    fattori_da_barrare,
    interseconda_condizioni,
    mcm_strutturato,
    nodo_fattore,
    risolvi_equazione_fratta,
    scomponi,
    studia_segno,
)
from Frazioni.risolutori import da_espressione  # noqa: E402
from Grafica import IntervalloGrafico, tabella_segni_insiemi  # noqa: E402
from Motore import espressioni, equazioni, parse  # noqa: E402
from Motore import Granularita  # noqa: E402
from Motore import CATEGORIE as CATEGORIE_MOTORE  # noqa: E402
from Motore.mathml import ANN_BARRATO, mathml as mathml_nodo, render as render_mml  # noqa: E402
from Motore.protocolli import (  # noqa: E402
    protocollo_frazionaria, protocollo_primo_grado, protocollo_secondo_grado,
    protocollo_semplificazione, serializza_studio_segno,
)
from Motore.nodi import (  # noqa: E402
    Gruppo, Numero, Operazione, Variabile, sostituisci_variabile,
    testo as testo_nodo, valore_esatto,
)
from metodi import frac, polix, semplifica_radice  # noqa: E402


# ---------------------------------------------------------------------------
# Insiemi di valori già usati (una famiglia per tipologia)
# ---------------------------------------------------------------------------

_USATI_A: set[str] = set()
_USATI_B: set[tuple[str, str]] = set()
_USATI_C: set[tuple[str, str]] = set()
_USATI_D: set[tuple[str, bool]] = set()
_USATI_E: set[tuple[str, str]] = set()
_USATI_F: set[tuple[str, str]] = set()
_USATI_G: set[tuple[str, str]] = set()
_USATI_H: set[tuple[str, str]] = set()

_OP_MML = {"=": "=", "<": "<", ">": ">", "<=": "≤", ">=": "≥"}
_OP_INVERSO = {"<": ">", ">": "<", "<=": ">=", ">=": "<=", "=": "="}


# ---------------------------------------------------------------------------
# Formattazione condivisa
# ---------------------------------------------------------------------------


def _frazione_ascii(valore: Any) -> str:
    """Rappresentazione esatta ASCII di un numero razionale."""
    if isinstance(valore, Fraction):
        frazione = valore
    elif isinstance(valore, frac):
        frazione = Fraction(valore.segno * valore.n, valore.d)
    else:
        frazione = Fraction(str(valore))
    return str(frazione)


def _par(valore: Any) -> str:
    testo_valore = _frazione_ascii(valore)
    return f"({testo_valore})" if testo_valore.startswith("-") else testo_valore


def _ripulisci_testo(espressione: str) -> str:
    """Elimina le sequenze ``+-``/``--`` prodotte dal testo dell'AST."""
    precedente = None
    corrente = str(espressione)
    while precedente != corrente:
        precedente = corrente
        corrente = (
            corrente.replace("+ -", "-").replace("- +", "-")
            .replace("+-", "-").replace("-+", "-").replace("--", "+")
        )
    return corrente


def _mml(espressione: str) -> str:
    """MathML dei renderer comuni, con input ASCII lato chiamante."""
    convertita = (
        str(espressione)
        .replace("<=", "≤")
        .replace(">=", "≥")
    )
    convertita = re.sub(r"sqrt\((\d+)\)", r"√(\1)", convertita)
    convertita = re.sub(r"sqrt\((\d+/\d+)\)", r"√(\1)", convertita)
    return mml(convertita)


def _mml_eq(sinistra: str, operatore: str, destra: str) -> str:
    simbolo = _OP_MML.get(operatore, operatore)
    return mml_eq(f"{sinistra}{simbolo}{destra}")


def _mml_equazione(equazione_testo: str) -> str:
    """Converte un'equazione/disequazione ASCII nel renderer MathML comune."""
    for operatore in ("<=", ">=", "<", ">", "="):
        if operatore in equazione_testo:
            sinistra, destra = equazione_testo.split(operatore, 1)
            return _mml_eq(sinistra, operatore, destra)
    return _mml(equazione_testo)


def _mml_nodo(nodo: Any) -> str:
    """MathML di un nodo del motore, senza doppi segni nel rendering."""
    try:
        return _mml(_ripulisci_testo(testo_nodo(nodo)))
    except Exception:
        return espressioni.da_nodo(nodo).a_mathml()


def _mml_diretto(nodo: Any, annotazioni: dict[tuple[int, ...], str] | None = None) -> str:
    """MathML del nodo senza passare per la forma testuale ASCII."""
    return "<math>" + render_mml(nodo, annotazioni) + "</math>"


def _mml_uguale(etichetta: str, nodo: Any,
                annotazioni: dict[tuple[int, ...], str] | None = None) -> str:
    return (
        "<math><mi>" + etichetta + "</mi><mo>=</mo>"
        + render_mml(nodo, annotazioni) + "</math>"
    )


def _mml_condizioni(condizioni: Iterable[str]) -> str:
    parti: list[str] = []
    for condizione in condizioni:
        if "≠" in condizione:
            sinistra, destra = condizione.split("≠", 1)
            parti.append(render_mml(parse(sinistra)) + "<mo>≠</mo>" + render_mml(parse(destra)))
        else:
            parti.append(render_mml(parse(condizione)))
    return "<math>" + "<mo>;</mo>".join(parti) + "</math>"


def _prodotto_node(coefficiente: Any, fattori: Iterable[Any]) -> Any:
    parti: list[Any] = []
    coeff = Fraction(coefficiente)
    if coeff != 1 or not fattori:
        parti.append(Numero(coeff))
    parti.extend(fattori)
    if not parti:
        return Numero(1)
    if len(parti) == 1:
        return parti[0]
    return Operazione("*", tuple(parti))


def _termino(coefficiente: Any, parte: str = "", primo: bool = False) -> str:
    """Termine ASCII con segno già assorbito, senza ``+ -``."""
    coeff = Fraction(str(coefficiente)) if not isinstance(coefficiente, Fraction) else coefficiente
    if coeff == 0:
        return ""
    segno = "-" if coeff < 0 else ("" if primo else "+")
    assoluto = abs(coeff)
    valore = _frazione_ascii(assoluto)
    if parte == "x":
        corpo = "x" if assoluto == 1 else f"{valore}*x"
    elif parte == "x^2":
        corpo = "x^2" if assoluto == 1 else f"{valore}*x^2"
    elif parte:
        corpo = f"{valore}*{parte}"
    else:
        corpo = valore
    return segno + corpo


def _somma_termini(termini: Iterable[tuple[Any, str]]) -> str:
    parti: list[str] = []
    for coefficiente, parte in termini:
        termine = _termino(coefficiente, parte, primo=not parti)
        if termine:
            parti.append(termine)
    return "".join(parti) or "0"


def _polinomio_ascii(polinomio: polix) -> str:
    """Polinomio ASCII con ``*x`` esplicito e frazioni già ridotte."""
    coefficienti = [Fraction(str(c)) for c in polinomio.p]
    termini: list[tuple[Fraction, str]] = []
    for grado in range(len(coefficienti) - 1, -1, -1):
        coeff = coefficienti[grado]
        if coeff == 0:
            continue
        parte = "" if grado == 0 else ("x" if grado == 1 else f"x^{grado}")
        termini.append((coeff, parte))
    return _somma_termini(termini)


def _polinomio_di(espressione_testo: str) -> polix:
    return polix.parse(_ripulisci_testo(espressione_testo))


def _mcm_denominatori(*valori: Any) -> int:
    denominatori = [Fraction(str(v)).denominator for v in valori]
    return math.lcm(*denominatori) if denominatori else 1


def _radici_ascii(radici: Iterable[Any]) -> list[str]:
    risultato: list[str] = []
    for radice in radici:
        testo_radice = str(radice)
        testo_radice = re.sub(r"(?<![\d/])1(?=√)", "", testo_radice)
        # La forma ASCII deve restare valida per il valutatore indipendente:
        # le parentesi del numeratore non vengono consumate dal radicando.
        testo_radice = re.sub(r"(\d+)\s*√\s*\(\s*(\d+)\s*\)", r"\1*sqrt(\2)", testo_radice)
        testo_radice = re.sub(r"√\s*\(\s*(\d+)\s*\)", r"sqrt(\1)", testo_radice)
        testo_radice = re.sub(r"(\d+)\s*√\s*(\d+)", r"\1*sqrt(\2)", testo_radice)
        testo_radice = re.sub(r"√\s*(\d+)", r"sqrt(\1)", testo_radice)
        risultato.append(testo_radice)
    return risultato


def _formatta_intervallo(inizio: Any, fine: Any, aperto_inizio: bool,
                         aperto_fine: bool) -> str:
    sinistra = "-oo" if inizio is None else _frazione_ascii(inizio)
    destra = "+oo" if fine is None else _frazione_ascii(fine)
    aperto_sx = "(" if aperto_inizio else "["
    aperto_dx = ")" if aperto_fine else "]"
    return f"{aperto_sx}{sinistra};{destra}{aperto_dx}"


def _intervallo_ascii(intervallo: Any) -> str:
    return _formatta_intervallo(
        intervallo.inizio, intervallo.fine,
        intervallo.aperto_inizio, intervallo.aperto_fine,
    )


def _unita_intervalli(parti: list[list[Any]]) -> str:
    """Unisce intervalli consecutivi chiusi sullo stesso estremo."""
    uniti: list[list[Any]] = []
    for corrente in parti:
        if uniti:
            precedente = uniti[-1]
            if (precedente[1] is not None and corrente[0] is not None
                    and precedente[1] == corrente[0]
                    and not precedente[3] and not corrente[2]):
                uniti[-1] = [precedente[0], corrente[1],
                             precedente[2], corrente[3]]
                continue
        uniti.append(corrente)
    elementi = [_formatta_intervallo(*parte) for parte in uniti]
    return "U".join(elementi) if elementi else "impossibile"


def _intervalli_ascii(intervalli: Iterable[Any]) -> str:
    """Formatta gli intervalli restituiti dal risolutore dei segni."""
    parti: list[list[Any]] = [
        [i.inizio, i.fine, i.aperto_inizio, i.aperto_fine] for i in intervalli
    ]
    return _unita_intervalli(parti)


def _soluzione_intervalli(studio: Any) -> str:
    """Soluzione marcata, inclusi gli zeri isolati con disequazioni non strette.

    ``StudioSegno`` restituisce intervalli aperti attorno agli zeri a
    molteplicità pari: in ``≤`` e ``≥`` lo zero stesso soddisfa comunque la
    disequazione e va quindi aggiunto come intervallo degenere ``[z;z]``.
    """
    parti: list[list[Any]] = [
        [i.inizio, i.fine, i.aperto_inizio, i.aperto_fine] for i in studio.soluzione
    ]
    if studio.operatore in ("≤", "≥"):
        vietati = set(studio.zeri_denominatore)
        for zero in studio.zeri_numeratore:
            if zero in vietati:
                continue
            if any(p[0] == zero and p[1] == zero
                   and not p[2] and not p[3] for p in parti):
                continue
            parti.append([zero, zero, False, False])
        parti.sort(key=lambda p: (
            p[0] is None,
            p[0] if p[0] is not None else Fraction(0),
            p[1] is None,
            p[1] if p[1] is not None else Fraction(0),
        ))
    return _unita_intervalli(parti)


def _risultato_ascii(valore: Any) -> str:
    """Marcatore finale: il prodotto è sempre ``⋅``, anche nei risultati."""
    testo = str(valore).replace("*", "⋅")
    return f"<span data-v8='risultato'>{testo}</span>"


def _dati_protocollo(protocollo: Any) -> dict[str, Any]:
    """Dati del protocollo effettivamente eseguito dal motore."""
    return {
        "tipo": protocollo.tipo,
        "famiglia_protocollo": protocollo.famiglia,
        "equazione_motore": protocollo.equazione,
        "risolutore": protocollo.risolutore,
        "condizioni": list(protocollo.condizioni),
        "verifiche": dict(protocollo.verifiche),
        "soluzioni": list(protocollo.soluzioni),
        "calcoli": protocollo.calcoli,
        "passaggi": [
            {
                "categoria": passaggio.categoria,
                "descrizione": passaggio.descrizione,
                "testo": passaggio.testo,
                "dati": passaggio.dati,
            }
            for passaggio in protocollo.passaggi
        ],
    }


def _seppara_frazione(frazione_testo: str) -> tuple[str, str]:
    """Suddivide ``(numeratore)/(denominatore)`` senza contare le parentesi interne."""
    testo = frazione_testo.strip()
    profondita = 0
    chiusura = None
    for indice, carattere in enumerate(testo):
        if carattere == "(":
            profondita += 1
        elif carattere == ")":
            profondita -= 1
            if profondita == 0:
                chiusura = indice
                break
    if chiusura is None or testo[chiusura + 1:chiusura + 3] != "/(":
        raise ValueError(f"Frazione non riconosciuta: {frazione_testo}")
    return testo[1:chiusura], testo[chiusura + 2:]


def _righe_passaggi(righe: Iterable[str]) -> str:
    """Scarta righe vuote o ripetute mantenendo l'ordine."""
    pulite: list[str] = []
    viste: set[str] = set()
    for riga in righe:
        contenuto = str(riga).strip()
        if not contenuto or contenuto in viste or "None" in contenuto:
            continue
        viste.add(contenuto)
        pulite.append(contenuto)
    return passaggi(*pulite)


def _x_più(valore: Any) -> str:
    f = Fraction(str(valore))
    if f == 0:
        return "x"
    return f"x+{_frazione_ascii(f)}" if f > 0 else f"x-{_frazione_ascii(-f)}"


def _x_meno(valore: Any) -> str:
    f = Fraction(str(valore))
    if f == 0:
        return "x"
    return f"x-{_frazione_ascii(f)}" if f > 0 else f"x+{_frazione_ascii(-f)}"


def _valore_membro(equazione: equazioni, lato: str, valore: Fraction) -> Fraction:
    radice = equazione.sinistra.radice if lato == "sinistra" else equazione.destra.radice
    sostituita = sostituisci_variabile(radice, "x", Numero(Fraction(valore)))
    return espressioni(sostituita).valore_esatto()


def _passaggi_numerici(espressione_testo: str, modalita: str) -> tuple[list[Any], Fraction]:
    espr = espressioni(espressione_testo)
    granularita = (
        Granularita.raggruppati(CATEGORIE_MOTORE)
        if modalita == "multi"
        else Granularita.uno(CATEGORIE_MOTORE)
    )
    sequenza = espr.semplifica_passaggi(granularita, massimo_passaggi=80)
    valore = espr.risultato()
    if not isinstance(valore, Fraction):
        raise ValueError("L'espressione numerica non ha un valore esatto.")
    return sequenza, valore


# ---------------------------------------------------------------------------
# mat_A — espressioni numeriche
# ---------------------------------------------------------------------------


def _genera_A_testo() -> str:
    k1 = random.randint(2, 4)
    n1 = k1 * random.randint(1, 3)
    d1 = k1 * random.randint(1, 3)
    k2 = random.randint(2, 4)
    n2 = k2 * random.randint(1, 3)
    d2 = k2 * random.randint(1, 3)
    p, q, r = random.randint(2, 8), random.randint(2, 9), random.randint(2, 9)
    u, v = random.randint(2, 9), random.randint(2, 9)
    t = random.randint(2, 9)
    w = random.randint(2, 9)
    while w == t:
        w = random.randint(2, 9)
    base, esponente = random.randint(2, 6), random.choice((2, 3))
    return (
        f"(({n1}/{d1})*(({p}+({q}-{r}))+({u}-{v})))"
        f"-(({n2}/{d2})/({t}-{w}))+({base}^{esponente})"
    )


def mat_A() -> list[str]:
    """Espressioni numeriche risolte dal motore, con passaggi reali."""
    variante = random.choice(("uno", "multi"))
    espr = ""
    protocollo: Any = None
    for _ in range(240):
        candidata = nuovo_valore(_genera_A_testo, _USATI_A)
        try:
            candidato = protocollo_semplificazione(candidata, variante, "mat_A")
        except Exception:
            continue
        if variante == "multi" and len(candidato.passaggi) < 3:
            continue
        espr, protocollo = candidata, candidato
        break
    if protocollo is None:
        variante = "uno"
        espr = nuovo_valore(_genera_A_testo, _USATI_A)
        protocollo = protocollo_semplificazione(espr, variante, "mat_A")
    _USATI_A.add(espr)

    corpo = f"<p>Valuta l'espressione numerica seguente ({variante} operazione/i per passaggio).</p>"
    corpo += f"<p>{_mml(espr)}</p>"
    soluzione = (
        "<p>Svolgimento ordinato dei calcoli:</p>"
        + protocollo.html()
        + "<p>Risultato finale: " + _risultato_ascii(protocollo.soluzioni[0]) + "</p>"
    )
    dati = {
        "variante": variante,
        "espressione": espr,
        "protocollo": _dati_protocollo(protocollo),
    }
    return [testo_con_caso("mat_A", dati, corpo), soluzione]


# ---------------------------------------------------------------------------
# mat_B — frazioni letterali e termini simili
# ---------------------------------------------------------------------------


def _frazione_grezza() -> tuple[int, int]:
    denominatore = random.choice((2, 3, 4, 5, 6, 8, 9, 12))
    numeratore = random.randint(1, 4 * denominatore)
    if math.gcd(numeratore, denominatore) == 1 and random.random() < 0.65:
        fattore = random.choice((2, 3))
        numeratore *= fattore
        denominatore *= fattore
    return numeratore, denominatore


def _genera_B() -> tuple[str, str]:
    variante = random.choice(("raccolta", "opposti", "coefficienti", "distribuzione", "segni"))
    n1, d1 = _frazione_grezza()
    n2, d2 = _frazione_grezza()
    n3, d3 = _frazione_grezza()
    n4, d4 = _frazione_grezza()
    f1, f2, f3, f4 = (f"{n1}/{d1}", f"{n2}/{d2}", f"{n3}/{d3}", f"{n4}/{d4}")
    if variante == "raccolta":
        espr = f"{f1}*x+{f2}*x+{f3}-{f4}"
    elif variante == "opposti":
        espr = f"{f1}*x+{f2}*x-{f2}*x+{f3}-{f4}"
    elif variante == "coefficienti":
        espr = f"{f1}*x-{f2}*x+{f3}"
    elif variante == "distribuzione":
        espr = f"({f1})*(x+{f3})-{f2}*x+{f4}"
    else:
        espr = f"-{f1}*x+{f2}*x-{f3}+{f4}"
    return espr, variante


def _frazioni_esplicite(espressione: str) -> list[tuple[int, int]]:
    coppie: list[tuple[int, int]] = []
    viste: set[tuple[int, int]] = set()
    for numeratore, denominatore in re.findall(r"(?<![\d/])(\d+)/(\d+)", espressione):
        coppia = (int(numeratore), int(denominatore))
        if coppia not in viste:
            viste.add(coppia)
            coppie.append(coppia)
    return coppie


def mat_B() -> list[str]:
    """Semplificazione esplicita di frazioni letterali e termini simili."""
    espr = ""
    for _ in range(200):
        candidata, variante_candidata = nuovo_valore(_genera_B, _USATI_B)
        try:
            polinomio = _polinomio_di(candidata)
        except Exception:
            continue
        coefficienti = [Fraction(str(c)) for c in polinomio.p]
        if len(coefficienti) < 2 or coefficienti[-1] == 0 or coefficienti[0] == 0:
            continue
        espr, variante_scelta = candidata, variante_candidata
        break
    else:
        espr, variante_scelta = "2/4*x+2/6*x+3/4-1/2", "raccolta"
    _USATI_B.add((espr, variante_scelta))

    protocollo = protocollo_semplificazione(espr, "uno", "mat_B")
    soluzione = (
        "<p>Semplificazione effettuata dal motore, con frazioni e termini simili:</p>"
        + protocollo.html()
        + "<p>Risultato marcato: " + _risultato_ascii(protocollo.soluzioni[0]) + "</p>"
    )
    dati = {
        "espressione": espr,
        "struttura": variante_scelta,
        "protocollo": _dati_protocollo(protocollo),
    }
    return [testo_con_caso(
        "mat_B", dati,
        "<p>Semplifica i termini simili:</p><p>" + _mml(espr) + "</p>",
    ), soluzione]


# ---------------------------------------------------------------------------
# mat_C — equazioni di primo grado
# ---------------------------------------------------------------------------


def _genera_C() -> tuple[str, str]:
    variante = random.choice(("determinata", "determinata", "determinata", "identita", "impossibile"))
    A = Fraction(random.randint(1, 4), random.choice((2, 3, 4)))
    Q = Fraction(random.randint(1, 4), random.choice((2, 3, 4)))
    while A == Q:
        Q = Fraction(random.randint(1, 4), random.choice((2, 3, 4)))
    P = Fraction(random.randint(1, 4), random.choice((2, 3, 4)))
    R = Fraction(random.randint(1, 4), random.choice((2, 3, 4)))
    S = Fraction(random.randint(1, 4), random.choice((2, 3, 4)))
    V = Fraction(random.randint(1, 4), random.choice((2, 3, 4)))
    sinistra = f"({A})*({_x_più(P)})-({Q})*({_x_meno(R)})"

    if variante == "determinata":
        B = Fraction(random.randint(1, 4), random.choice((2, 3, 4)))
        if A - Q - B == 0:
            B += Fraction(1, 2)
        destra = f"({B})*({_x_più(S)})" + _termino(V, "", primo=False)
    else:
        B = A - Q
        costante_uguale = A * P + Q * R
        D = costante_uguale - B * S
        if variante == "impossibile":
            D += Fraction(random.choice((-3, -2, -1, 1, 2, 3)), random.choice((2, 3, 4)))
        destra = f"({B})*({_x_più(S)})" + _termino(D, "", primo=False)
    return f"{sinistra}={destra}", variante


def _verifica_equazione(equazione_testo: str, valore: Fraction) -> tuple[Fraction, Fraction]:
    eq = equazioni.da_testo(equazione_testo)
    return (
        _valore_membro(eq, "sinistra", valore),
        _valore_membro(eq, "destra", valore),
    )


def mat_C() -> list[str]:
    """Equazioni di primo grado risolte dal motore, con passaggi reali."""
    equazione_testo = ""
    variante = "determinata"
    protocollo: Any = None
    for _ in range(160):
        candidata, tipo = nuovo_valore(_genera_C, _USATI_C)
        try:
            candidato = protocollo_primo_grado(equazioni.da_testo(candidata))
        except Exception:
            continue
        equazione_testo, variante, protocollo = candidata, tipo, candidato
        break
    else:
        equazione_testo = "(3/4)*(x+1/2)-(1/2)*(x-1/3)=(1/4)*(x+2/3)+1/2"
        variante = "determinata"
        protocollo = protocollo_primo_grado(equazioni.da_testo(equazione_testo))
    _USATI_C.add((equazione_testo, variante))

    marcato = ";".join(protocollo.soluzioni)
    soluzione = (
        f"<p>Risoluzione effettuata dal motore (variante {variante}):</p>"
        + protocollo.html()
        + "<p>Risultato marcato: " + _risultato_ascii(marcato) + "</p>"
    )
    dati = {"equazione": equazione_testo, "protocollo": _dati_protocollo(protocollo)}
    return [testo_con_caso(
        "mat_C", dati,
        "<p>Risolvi l'equazione:</p><p>" + _mml_equazione(equazione_testo) + "</p>",
    ), soluzione]


# ---------------------------------------------------------------------------
# mat_D — equazioni razionali di primo grado
# ---------------------------------------------------------------------------


def _genera_D() -> tuple[str, bool]:
    a = random.randint(-4, 4)
    b = random.randint(-5, 5)
    while b == a:
        b = random.randint(-5, 5)
    s = random.randint(-4, 4)
    u = random.randint(-4, 4)
    denominatore = s - b - u + a
    if denominatore == 0:
        return "", False
    soluzione = Fraction(s * b - u * a, denominatore)
    if soluzione in (Fraction(a), Fraction(b)):
        return "", False
    eliminazione = random.choice((False, True))
    sinistra = f"({_x_più(s)})/({_x_meno(a)})"
    destra = f"({_x_più(u)})/({_x_meno(b)})"
    return f"{sinistra}={destra}", eliminazione


def mat_D() -> list[str]:
    """Equazioni fratte risolte dal motore, con CE, scomposizione e MCM."""
    equazione_testo = ""
    eliminazione = False
    protocollo: Any = None
    for _ in range(220):
        candidata, elim = nuovo_valore(_genera_D, _USATI_D)
        if not candidata:
            continue
        esito = risolvi_equazione_fratta(candidata, eliminare_denominatori=elim)
        if esito.stato != "determinata" or not esito.soluzioni:
            continue
        try:
            candidato = protocollo_frazionaria(equazioni.da_testo(candidata))
        except Exception:
            continue
        if len(candidato.soluzioni) != 1:
            continue
        equazione_testo, eliminazione, protocollo = candidata, elim, candidato
        break
    else:
        equazione_testo, eliminazione = "(x+3)/(x-2)=(x+5)/(x-4)", True
        protocollo = protocollo_frazionaria(equazioni.da_testo(equazione_testo))
    _USATI_D.add((equazione_testo, eliminazione))

    eq = equazioni.da_testo(equazione_testo)
    sinistra_txt = str(eq.sinistra)
    destra_txt = str(eq.destra)
    marcato = ";".join(protocollo.soluzioni)
    soluzione = (
        "<p>Risoluzione effettuata dal motore con studio dei denominatori:</p>"
        + protocollo.html()
        + "<p>Risultato marcato: " + _risultato_ascii(marcato) + "</p>"
    )
    dati = {
        "equazione": equazione_testo,
        "eliminazione": eliminazione,
        "protocollo": _dati_protocollo(protocollo),
    }
    corpo = (
        "<p>Risolvi l'equazione razionale</p><p>"
        + _mml_eq(sinistra_txt, "=", destra_txt)
        + "</p>"
    )
    return [testo_con_caso("mat_D", dati, corpo), soluzione]


# ---------------------------------------------------------------------------
# mat_E / mat_G — analisi quadratica condivisa
# ---------------------------------------------------------------------------


def _analisi_quadratica(equazione_testo: str) -> dict[str, Any]:
    """Riutilizza polix e il motore: nessun risolutore nuovo."""
    sinistra_testo, destra_testo = equazione_testo.split("=", 1)
    sinistra = _polinomio_di(sinistra_testo)
    destra = _polinomio_di(destra_testo)
    differenza = sinistra - destra
    coefficienti = [Fraction(str(c)) for c in differenza.p]
    while len(coefficienti) < 3:
        coefficienti.append(Fraction(0))
    a, b, c = coefficienti[2], coefficienti[1], coefficienti[0]
    delta = b * b - 4 * a * c
    radici = differenza.radici_reali() if not differenza.is_zero else []
    righe: list[str] = []

    righe.append(
        "1. Sviluppo di prodotti e parentesi: "
        + _mml_eq(_polinomio_ascii(sinistra), "=", _polinomio_ascii(destra))
    )
    righe.append(
        "2. Forma normale: "
        + _mml_eq(_polinomio_ascii(differenza), "=", "0")
    )
    righe.append(
        "3. Coefficienti: "
        + _mml_eq("a", "=", _frazione_ascii(a))
        + " "
        + _mml_eq("b", "=", _frazione_ascii(b))
        + " "
        + _mml_eq("c", "=", _frazione_ascii(c))
    )
    righe.append("4. Discriminante: " + _mml_eq("Delta", "=", "b^2-4*a*c"))
    righe.append(
        "5. Sostituzione dei coefficienti: "
        + _mml_eq("Delta", "=", f"({_par(b)})^2-4*({_par(a)})*({_par(c)})")
    )
    righe.append(
        "6. Calcolo del discriminante: "
        + _mml_eq("Delta", "=", _frazione_ascii(delta))
    )

    if a == 0:
        righe.append(
            "7. Formula di secondo grado: con a=0 non si applica; "
            + _mml_eq("x", "=", "-c/b")
            + " (equazione di primo grado)."
        )
        righe.append(
            "8. Sostituzione nella formula lineare: "
            + _mml_eq("x", "=", f"-({_par(c)})/({_par(b)})")
        )
    else:
        righe.append(
            "7. Formula quadratica: "
            + _mml_eq("x_1", "=", "(-b-sqrt(Delta))/(2*a)")
            + " "
            + _mml_eq("x_2", "=", "(-b+sqrt(Delta))/(2*a)")
        )
        righe.append(
            "8. Sostituzione nella formula: "
            + _mml_eq("x_1", "=", f"(-({_par(b)})-sqrt({_par(delta)}))/(2*({_par(a)}))")
            + " "
            + _mml_eq("x_2", "=", f"(-({_par(b)})+sqrt({_par(delta)}))/(2*({_par(a)}))")
        )

    radici_ascii = _radici_ascii(radici)
    if radici_ascii:
        righe.append(
            "9. Radici: "
            + " ".join(_mml_eq(f"x_{indice}", "=", radice) for indice, radice in enumerate(radici_ascii, 1))
        )
    else:
        righe.append("9. Radici: nessuna radice reale perché il discriminante è negativo.")

    if delta > 0:
        f = frac(delta)
        if f.radic():
            righe.append(
                "10. Radicali esatti: "
                + _mml_eq(f"sqrt({_frazione_ascii(delta)})", "=",
                          _frazione_ascii(Fraction(str(f.rad_sem()[0]))))
            )
        else:
            esterno, interno = f.rad_sem()
            righe.append(
                "10. Radicali esatti: "
                + _mml_eq(f"sqrt({_frazione_ascii(delta)})", "=",
                          f"{_frazione_ascii(esterno)}*sqrt({_frazione_ascii(interno)})")
            )
    else:
        righe.append("10. Radicali esatti: non compaiono radicali reali da semplificare.")

    righe.append(
        "11. Soluzioni: "
        + (";".join(radici_ascii).replace("sqrt(", "√(") if radici_ascii else "nessuna soluzione reale")
    )
    return {
        "sinistra": sinistra,
        "destra": destra,
        "differenza": differenza,
        "a": a,
        "b": b,
        "c": c,
        "delta": delta,
        "radici": radici_ascii,
        "righe": righe,
    }


def _genera_E() -> tuple[str, str]:
    variante = random.choice((
        "razionale", "razionale", "irrazionale", "pura", "spuria",
        "delta_nullo", "delta_negativo", "x2_due_membri",
    ))
    if variante in ("razionale", "x2_due_membri"):
        r1 = Fraction(random.randint(-4, 4), random.choice((1, 2)))
        r2 = Fraction(random.randint(-4, 4), random.choice((1, 2)))
        while r2 == r1:
            r2 = Fraction(random.randint(-4, 4), random.choice((1, 2)))
        fattore1 = polix([-r1, 1])
        fattore2 = polix([-r2, 1])
        bersaglio = random.choice((1, 2, 3)) * fattore1 * fattore2
        if variante == "razionale":
            equazione = _polinomio_ascii(bersaglio) + "=0"
        else:
            spostamento = polix([random.randint(-3, 3), random.randint(-3, 3),
                                 random.choice((-2, -1, 1, 2))])
            sinistra = bersaglio + spostamento
            equazione = _polinomio_ascii(sinistra) + "=" + _polinomio_ascii(spostamento)
    elif variante == "irrazionale":
        b = random.randint(1, 6)
        c = random.randint(1, 6)
        delta = b * b - 4 * c
        if delta <= 0 or math.isqrt(delta) ** 2 == delta:
            return _genera_E()
        equazione = _polinomio_ascii(polix([c, b, 1])) + "=0"
    elif variante == "pura":
        a = random.randint(1, 3)
        c = -random.randint(2, 12)
        equazione = _polinomio_ascii(polix([c, 0, a])) + "=0"
    elif variante == "spuria":
        a = random.randint(1, 4)
        b = random.choice([n for n in range(-6, 7) if n != 0])
        equazione = _polinomio_ascii(polix([0, b, a])) + "=0"
    elif variante == "delta_nullo":
        a = random.randint(1, 3)
        radice = Fraction(random.randint(-4, 4), random.choice((1, 2)))
        fattore = polix([-radice, 1])
        equazione = _polinomio_ascii(a * fattore * fattore) + "=0"
    elif variante == "delta_negativo":
        a = random.randint(1, 3)
        b = random.randint(-3, 3)
        c = random.randint(1, 6)
        while b * b - 4 * a * c >= 0:
            c += 1
        equazione = _polinomio_ascii(polix([c, b, a])) + "=0"
    else:  # scorta: ogni variante prevista deve avere il coefficiente a non nullo
        a = random.choice((-2, -1, 1, 2))
        b = random.choice([n for n in range(-6, 7) if n != 0])
        c = random.randint(-6, 6)
        equazione = _polinomio_ascii(polix([c, b, a])) + "=0"
    return equazione, variante


def mat_E() -> list[str]:
    """Equazioni di secondo grado: forma normale, a/b/c, Δ, formula e soluzioni."""
    equazione_testo = ""
    variante = ""
    protocollo: Any = None
    for _ in range(200):
        candidata, tipo = nuovo_valore(_genera_E, _USATI_E)
        if "=0" not in candidata:
            continue
        sinistra_testo, destra_testo = candidata.split("=", 1)
        forma = espressioni(sinistra_testo).forma_normale().sottrai(
            espressioni(destra_testo).forma_normale()
        )
        if forma.classifica() != "secondo_grado":
            continue
        try:
            candidato = protocollo_secondo_grado(equazioni.da_testo(candidata))
        except Exception:
            continue
        equazione_testo, variante, protocollo = candidata, tipo, candidato
        break
    else:
        equazione_testo, variante = "x^2-5*x+6=0", "razionale"
        protocollo = protocollo_secondo_grado(equazioni.da_testo(equazione_testo))
    _USATI_E.add((equazione_testo, variante))

    marcato = ";".join(protocollo.soluzioni) or "nessuna soluzione reale"
    soluzione = (
        f"<p>Analisi completa dell'equazione di secondo grado (variante {variante}):</p>"
        + protocollo.html()
        + "<p>Risultato marcato: " + _risultato_ascii(marcato) + "</p>"
    )
    corpo = (
        "<p>Risolvi l'equazione di secondo grado:</p><p>"
        + _mml_equazione(equazione_testo)
        + "</p>"
    )
    dati = {
        "equazione": equazione_testo,
        "variante": variante,
        "protocollo": _dati_protocollo(protocollo),
    }
    return [testo_con_caso("mat_E", dati, corpo), soluzione]


# ---------------------------------------------------------------------------
# mat_F — disequazioni di primo grado
# ---------------------------------------------------------------------------


def _genera_F() -> tuple[str, str]:
    operatore = random.choice(("<", ">", "<=", ">="))
    tipo = random.choice(("normale", "inversione", "tutti", "impossibile"))
    A = Fraction(random.randint(1, 6), random.choice((2, 3, 4, 5)))
    B = Fraction(random.randint(1, 6), random.choice((2, 3, 4, 5)))
    C = Fraction(random.randint(0, 6), random.choice((2, 3, 4, 5)))
    D = Fraction(random.randint(0, 6), random.choice((2, 3, 4, 5)))
    if tipo == "normale":
        C = A - Fraction(random.randint(1, 5), random.choice((2, 3, 4)))
    elif tipo == "inversione":
        C = A + Fraction(random.randint(1, 5), random.choice((2, 3, 4)))
    else:
        C = A
        if operatore in ("<=", ">=") and random.random() < 0.30:
            # Caso limite esatto: la disuguaglianza non stretta è vera.
            D = B
        elif tipo == "tutti":
            D = B + (-Fraction(1, 2) if operatore in (">", ">=") else Fraction(1, 2))
        else:
            D = B + (Fraction(1, 2) if operatore in (">", ">=") else -Fraction(1, 2))
    sinistra = _somma_termini([(A, "x"), (B, "")])
    destra = _somma_termini([(C, "x"), (D, "")])
    return f"{sinistra}{operatore}{destra}", operatore


def mat_F() -> list[str]:
    """Disequazioni di primo grado, con inversione e tabella del segno SVG."""
    disequazione = ""
    operatore = ""
    for _ in range(200):
        candidata, op = nuovo_valore(_genera_F, _USATI_F)
        disequazione, operatore = candidata, op
        break
    else:
        disequazione, operatore = "3/2*x+1/2>5/2*x-1/3", ">"
    _USATI_F.add((disequazione, operatore))

    sinistra_testo, destra_testo = disequazione.split(operatore)
    sinistra = _polinomio_di(sinistra_testo)
    destra = _polinomio_di(destra_testo)
    differenza = sinistra - destra
    coeff = [Fraction(str(c)) for c in differenza.p]
    q = coeff[0]
    k = coeff[1] if len(coeff) > 1 else Fraction(0)

    eq = equazioni.da_testo(f"{sinistra_testo}{_OP_MML[operatore]}{destra_testo}")
    righe = [
        "1. Disequazione iniziale: " + _mml_eq(sinistra_testo, operatore, destra_testo),
        "2. Portiamo tutto a sinistra: " + _mml_eq(_polinomio_ascii(differenza), operatore, "0"),
    ]
    righe.append(
        "3. Trasformazioni del motore: "
        + _ripulisci_testo("; ".join(p.descrizione for p in eq.passaggi()))
    )
    if k == 0:
        # Confronto tra soli numeri esatti: <, >, ≤ e ≥ inclusi i casi di
        # uguaglianza (confronto esatto, mai approssimato).
        sempre_vera = {
            "<": q < 0, "<=": q <= 0, ">": q > 0, ">=": q >= 0,
        }[operatore]
        if sempre_vera:
            righe.append(
                "4. L'incognita si annulla e la disuguaglianza numerica è sempre vera."
            )
            righe.append("5. Insieme soluzione: tutti i reali.")
            marcato = "tutti i reali"
        else:
            righe.append(
                "4. L'incognita si annulla e la disuguaglianza numerica è sempre falsa."
            )
            righe.append("5. Insieme soluzione vuoto.")
            marcato = "impossibile"
        righe.append(
            "6. Non c'è alcuna soglia in x: l'insieme soluzione non dipende da x."
        )
        _intervalli: list[IntervalloGrafico] = (
            [IntervalloGrafico(None, None, True, True)] if sempre_vera else []
        )
    else:
        op_isolato = operatore
        op_finale = _OP_INVERSO[operatore] if k < 0 else operatore
        soglia = -q / k
        righe.append(
            "4. Isolamento del termine in x: "
            + _mml_eq(_termino(k, "x", primo=True), op_isolato, _frazione_ascii(-q))
        )
        righe.append(
            "5. Divisione per "
            + _frazione_ascii(abs(k))
            + (" con inversione del verso, perché il coefficiente è negativo."
               if k < 0 else ", senza inversione del verso.")
        )
        righe.append(
            "6. Soluzione: "
            + _mml_eq("x", op_finale, _frazione_ascii(soglia))
        )
        chiuso = op_finale in ("<=", ">=")
        if op_finale in ("<", "<="):
            _intervalli = [IntervalloGrafico(None, soglia, True, not chiuso, "soluzione")]
        else:
            _intervalli = [IntervalloGrafico(soglia, None, not chiuso, True, "soluzione")]
        marcato = f"x{op_finale}{_frazione_ascii(soglia)}"

    # Tabella comune del segno: una riga di segni per insieme soluzione,
    # con numeri e pallini una sola volta in alto.
    studio = interseconda_condizioni(
        studia_segno(_polinomio_ascii(differenza), _OP_MML[operatore])
    )
    tabella = tabella_segni_insiemi(
        [_intervalli], nomi=["S"],
        titolo="Studio del segno — disequazione di primo grado",
    )
    righe.append("7. Tabella semplice dello studio del segno (SVG inline): " + tabella.a_svg())
    soluzione = (
        "<p>Risoluzione della disequazione di primo grado:</p>"
        + _righe_passaggi(righe)
        + "<p>Risultato marcato: " + _risultato_ascii(marcato) + "</p>"
    )
    corpo = (
        "<p>Risolvi la disequazione:</p><p>"
        + _mml_eq(sinistra_testo, operatore, destra_testo)
        + "</p>"
    )
    dati = {
        "disequazione": disequazione,
        "operatore": operatore,
        "studio": serializza_studio_segno(studio),
    }
    return [testo_con_caso("mat_F", dati, corpo), soluzione]


# ---------------------------------------------------------------------------
# mat_G — disequazioni di secondo grado
# ---------------------------------------------------------------------------


def _genera_G() -> tuple[str, str]:
    operatore = random.choice(("<", ">", "<=", ">="))
    tipo = random.choice(("due_radici", "radice_doppia", "senza_radici"))
    if tipo == "due_radici":
        r1 = Fraction(random.randint(-4, 4), random.choice((1, 2)))
        r2 = Fraction(random.randint(-4, 4), random.choice((1, 2)))
        while r2 == r1:
            r2 = Fraction(random.randint(-4, 4), random.choice((1, 2)))
        polinomio = random.choice((1, 2, 3)) * polix([-r1, 1]) * polix([-r2, 1])
    elif tipo == "radice_doppia":
        radice = Fraction(random.randint(-4, 4), random.choice((1, 2)))
        fattore = polix([-radice, 1])
        polinomio = random.choice((1, 2)) * fattore * fattore
    else:
        polinomio = random.choice((1, 2)) * polix([1, 0, 1])
    return _polinomio_ascii(polinomio) + operatore + "0", operatore


def mat_G() -> list[str]:
    """Disequazioni quadratiche: prima l'equazione con 11 passaggi, poi i segni."""
    disequazione = ""
    operatore = ""
    for _ in range(200):
        candidata, op = nuovo_valore(_genera_G, _USATI_G)
        disequazione, operatore = candidata, op
        break
    else:
        disequazione, operatore = "x^2-5*x+6<=0", "<="
    _USATI_G.add((disequazione, operatore))

    polinomio_testo, _ = disequazione.split(operatore)
    equazione_associata = polinomio_testo + "=0"
    protocollo = protocollo_secondo_grado(equazioni.da_testo(equazione_associata))
    studio = interseconda_condizioni(studia_segno(polinomio_testo, _OP_MML[operatore]))
    tabella = tabella_segni_insiemi(
        studio.soluzione, nomi=["S"],
        titolo="Studio del segno — disequazione di secondo grado",
    )

    righe = []
    prima_fase = (
        "<p><strong>Prima fase — equazione associata "
        + _mml_eq(polinomio_testo, '=', '0')
        + " risolta dal motore:</strong></p>"
        + protocollo.html()
    )
    righe.append("<strong>Seconda fase — studio del segno senza scorciatoie grafiche:</strong>")
    righe.append("12. Tabella semplice dello studio del segno (numeri, pallini e segni): " + tabella.a_svg())
    righe.append(
        "13. Zeri del polinomio: "
        + (", ".join(_frazione_ascii(z) for z in studio.zeri_numeratore) or "nessuno")
        + "; estremi critici: "
        + (", ".join(_frazione_ascii(p) for p in studio.punti) or "nessuno")
    )
    righe.append(
        "14. Analisi degli intervalli: "
        + "; ".join(
            f"{_intervallo_ascii(i)}: segno {' positivo' if i.segno_frazione > 0 else ' negativo' if i.segno_frazione < 0 else ' nullo'}"
            for i in studio.intervalli
        )
    )
    righe.append(
        "15. Estremi inclusi o esclusi: "
        + "; ".join(
            f"{_frazione_ascii(i.fine)} {'chiuso' if not i.aperto_fine else 'aperto'}"
            for i in studio.intervalli if i.fine is not None
        )
        + "; "
        + "; ".join(
            f"{_frazione_ascii(i.inizio)} {'chiuso' if not i.aperto_inizio else 'aperto'}"
            for i in studio.intervalli if i.inizio is not None
        )
    )
    righe.append(
        "16. Soluzione letta dagli intervalli con segno resolutivo: "
        + _soluzione_intervalli(studio)
    )

    marcato = _soluzione_intervalli(studio)
    soluzione = (
        "<p>Risoluzione completa della disequazione di secondo grado:</p>"
        + prima_fase
        + _righe_passaggi(righe)
        + "<p>Risultato marcato: " + _risultato_ascii(marcato) + "</p>"
    )
    corpo = (
        "<p>Risolvi la disequazione partendo dall'equazione associata:</p><p>"
        + _mml_eq(polinomio_testo, operatore, "0")
        + "</p>"
    )
    dati = {
        "disequazione": disequazione,
        "operatore": operatore,
        "protocollo": _dati_protocollo(protocollo),
        "studio": serializza_studio_segno(studio),
    }
    return [testo_con_caso("mat_G", dati, corpo), soluzione]


# ---------------------------------------------------------------------------
# mat_H — disequazioni razionali
# ---------------------------------------------------------------------------


def _fattore_lineare(radice: Fraction) -> str:
    f = Fraction(radice)
    return _termino(f.denominator, "x", primo=True) + _termino(-f.numerator, "", primo=False)


def _genera_H() -> tuple[str, str]:
    operatore = random.choice(("<", ">", "<=", ">="))
    numeri = [Fraction(v, random.choice((1, 2, 3)))
              for v in range(-5, 6) if v != 0]
    random.shuffle(numeri)
    radici: list[Fraction] = []
    poli: list[Fraction] = []
    for valore in numeri:
        if len(radici) == 2 and len(poli) == 2:
            break
        if len(radici) < 2 and (valore not in radici) and (valore not in poli):
            radici.append(valore)
        elif len(poli) < 2 and (valore not in radici) and (valore not in poli):
            poli.append(valore)
    numero_radici = random.choice((1, 2))
    numero_poli = random.choice((1, 2))
    radici = radici[:numero_radici]
    poli = poli[:numero_poli]
    num_fattori = "(".join([]) or "*".join(f"({_fattore_lineare(r)})" for r in radici)
    den_fattori = "*".join(f"({_fattore_lineare(p)})" for p in poli)
    return f"({num_fattori})/({den_fattori}){operatore}0", operatore


def mat_H() -> list[str]:
    """Disequazioni razionali: condizioni, segno, intervalli e grafico SVG."""
    disequazione = ""
    operatore = ""
    for _ in range(200):
        candidata, op = nuovo_valore(_genera_H, _USATI_H)
        studio_prova = studia_segno(candidata.split(op)[0], _OP_MML[op])
        if studio_prova.note or not studio_prova.intervalli:
            continue
        disequazione, operatore = candidata, op
        break
    else:
        disequazione, operatore = "(2*x-1)*(x+3)/((3*x+2)*(x-2))>0", ">"
    _USATI_H.add((disequazione, operatore))

    frazione_testo, _ = disequazione.split(operatore)
    studio = interseconda_condizioni(studia_segno(frazione_testo, _OP_MML[operatore]))
    numeratore_testo, denominatore_testo = _seppara_frazione(frazione_testo)
    tabella = tabella_segni_insiemi(
        studio.soluzione, poli=studio.zeri_denominatore, nomi=["S"],
        titolo="Studio del segno — disequazione razionale",
    )

    righe = [
        "1. Condizioni di esistenza (poli esclusi, mai cancellati): "
        + ", ".join(studio.condizioni)
    ]
    righe.append("2. Disequazione originaria: " + _mml_eq(frazione_testo, operatore, "0"))
    righe.append(
        "3. Scomposizione esplicita: numeratore = "
        + _mml(numeratore_testo)
        + "; denominatore = "
        + _mml(denominatore_testo)
    )
    righe.append(
        "4. Zeri del numeratore: "
        + (", ".join(_frazione_ascii(z) for z in studio.zeri_numeratore) or "nessuno")
        + "; poli (zeri del denominatore): "
        + (", ".join(_frazione_ascii(p) for p in studio.zeri_denominatore) or "nessuno")
    )
    righe.append("5. Tabella semplice dello studio del segno (numeri, pallini e segni): " + tabella.a_svg())
    righe.append(
        "6. Intervalli determinati da zeri e poli: "
        + "; ".join(
            f"{_intervallo_ascii(i)}: numeratore "
            f"{'+' if i.segno_numeratore > 0 else '-' if i.segno_numeratore < 0 else '0'}, "
            f"denominatore {'+' if i.segno_denominatore > 0 else '-' if i.segno_denominatore < 0 else '0'}, "
            f"frazione {'+' if i.segno_frazione > 0 else '-' if i.segno_frazione < 0 else '0'}"
            for i in studio.intervalli
        )
    )
    righe.append(
        "7. Estremi: gli zeri sono ammessi solo con segno non restrittivo; "
        "i poli restano sempre esclusi dalle condizioni originarie."
    )
    righe.append(
        "8. Soluzione dopo l'intersezione con le condizioni di esistenza: "
        + _soluzione_intervalli(studio)
    )
    if studio.confronto_numerico:
        righe.append(
            "8b. Il confronto è diventato numerico: la soluzione è S=R se è vero, "
            "S=∅ se è falso, poi si interseca con le condizioni originarie."
        )

    marcato = _soluzione_intervalli(studio)
    soluzione = (
        "<p>Risoluzione razionale con studio del segno:</p>"
        + _righe_passaggi(righe)
        + "<p>Risultato marcato: " + _risultato_ascii(marcato) + "</p>"
    )
    corpo = (
        "<p>Risolvi la disequazione razionale:</p><p>"
        + _mml_eq(frazione_testo, operatore, "0")
        + "</p><p>Le condizioni di esistenza vanno scritte prima dello studio del segno.</p>"
    )
    dati = {
        "disequazione": disequazione,
        "operatore": operatore,
        "studio": serializza_studio_segno(studio),
    }
    return [testo_con_caso("mat_H", dati, corpo), soluzione]


__all__ = ["mat_A", "mat_B", "mat_C", "mat_D", "mat_E", "mat_F", "mat_G", "mat_H"]
