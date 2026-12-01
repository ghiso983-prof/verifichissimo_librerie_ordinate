"""Rappresentazione matematica e formattazione HTML/MathML di Verifichissimo.

Questo modulo non esegue algoritmi di calcolo: riceve valori e strutture
matematiche già calcolati e li trasforma in frammenti di presentazione.

Le funzioni storiche sono mantenute come API pubbliche per le librerie JSON.
"""

from __future__ import annotations

import re
from typing import Any, Iterable

from Motore.mathml import mathml_equazione, sistema
from .calcoli import (
    FrazioneAlgebrica,
    _come_frac,
    frac,
    grand,
    polix,
)


# ---------------------------------------------------------------------------
# Primitive MathML legacy
# ---------------------------------------------------------------------------

def mn(valore: Any) -> str:
    return "<mn>" + str(valore) + "</mn>"


def mo(valore: Any) -> str:
    return "<mo>" + str(valore) + "</mo>"


def mi(valore: Any) -> str:
    return "<mi>" + str(valore) + "</mi>"


def riga(contenuto: Any) -> str:
    return "<mrow>" + str(contenuto) + "</mrow>"


def mat(contenuto: Any) -> str:
    return "<math>" + str(contenuto) + "</math>"


def parentesi(contenuto: Any) -> str:
    """Racchiude il contenuto tra parentesi tonde MathML."""
    return mo("(") + str(contenuto) + mo(")")


def potenza(base: Any, esponente: Any) -> str:
    """Scrive una potenza; l'esponente può essere già MathML."""
    exp = str(esponente)
    if not exp.lstrip().startswith("<"):
        exp = mn(exp)
    return "<msup>" + str(base) + exp + "</msup>"


def potenza2(base: Any, esponente: Any) -> str:
    """Alias storico di potenza()."""
    return potenza(base, esponente)


def frazione(numeratore: Any, denominatore: Any) -> str:
    return "<mfrac>" + str(numeratore) + str(denominatore) + "</mfrac>"


def radice(indice: Any, radicando: Any) -> str:
    return "<mroot>" + str(radicando) + str(indice) + "</mroot>"


def radiceq(radicando: Any) -> str:
    return "<msqrt>" + str(radicando) + "</msqrt>"


def ugu(sinistra: Any, destra: Any) -> str:
    return riga(sinistra) + mo("=") + riga(destra)


def spazio() -> str:
    return "<span class='bianco'></span>"


def span(contenuto: Any) -> str:
    return "<span class='dimi2'>" + str(contenuto) + "</span>"


def logb(base: Any, argomento: Any) -> str:
    return "<msub>" + mo("log") + mn(str(base)) + "</msub>" + parentesi(riga(argomento))


def l(indice: int) -> str:
    lettere_esercizi = ["a", "b", "c", "d", "e"]
    return " " + lettere_esercizi[indice] + ") "


# ---------------------------------------------------------------------------
# Conversione di oggetti matematici in MathML
# ---------------------------------------------------------------------------

def frazione_mathml(numeratore: Any, denominatore: Any) -> str:
    return frazione(numero_mathml(numeratore), numero_mathml(denominatore))


def numero_mathml(valore: Any) -> str:
    if isinstance(valore, frac):
        return frac_mathml(valore)
    if isinstance(valore, (int, float)):
        return mn(valore)
    # fractions.Fraction e oggetti numerici equivalenti
    if hasattr(valore, "numerator") and hasattr(valore, "denominator"):
        return frazione(mn(valore.numerator), mn(valore.denominator))
    if hasattr(valore, "m"):
        return str(valore.m)
    if hasattr(valore, "numeratore") and hasattr(valore, "denominatore"):
        return frazione(mn(valore.numeratore), mn(valore.denominatore))
    return mn(valore)


def frac_mathml(valore: frac) -> str:
    if valore.d == 1:
        return mn(valore.n)
    return frazione(mn(valore.n), mn(valore.d))


def frac_testo(valore: frac, con_segno: bool = False, html: bool = False) -> str:
    if valore.d == 1:
        nome = str(valore.n)
    elif html:
        nome = (
            "<span class='fr'><span>" + str(valore.n)
            + "</span><span class='fd'>" + str(valore.d)
            + "</span></span>"
        )
    else:
        nome = f"{valore.n}/{valore.d}"
    if con_segno:
        return ("&minus;" if valore.segno < 0 else "+") + nome
    return ("&minus;" if valore.segno < 0 else "") + nome


def frac_con_segno_mathml(valore: frac, esplicito: bool = False) -> str:
    corpo = frac_mathml(valore)
    if valore.segno < 0:
        return mo("&minus;") + corpo
    if esplicito:
        return mo("+") + corpo
    return corpo


def polinomio_mathml(polinomio: Any) -> str:
    """Rappresenta un polinomio senza chiedere al modello di calcolo di scriversi."""
    if isinstance(polinomio, FrazioneAlgebrica):
        return frazione_algebrica_mathml(polinomio)
    if not isinstance(polinomio, polix):
        if hasattr(polinomio, "m"):
            return str(polinomio.m)
        return numero_mathml(polinomio)

    termini = []
    for grado in range(polinomio.grado, -1, -1):
        coeff = polinomio.p[grado]
        if coeff.n == 0:
            continue
        if not termini:
            termini.append(smono1(coeff, "x", grado))
        else:
            termini.append(smono(coeff, "x", grado))
    return "".join(termini) if termini else mn("0")


def frazione_algebrica_mathml(valore: FrazioneAlgebrica) -> str:
    denominatori = []
    for fattore in valore.fattori_denominatore:
        parte = polinomio_mathml(fattore)
        denominatori.append(parentesi(riga(parte)) if fattore.grado > 0 else parte)
    denominatore = "".join(denominatori) if denominatori else mn("1")
    return frazione(riga(polinomio_mathml(valore.n)), riga(denominatore))


def grandezza_unita_mathml(unita: Iterable[int]) -> str:
    nomi = ["m", "Kg", "s", "K", "A"]
    vettore = list(unita)
    numeratore = ""
    denominatore = ""
    ha_positivi = any(i > 0 for i in vettore)
    ha_negativi = any(i < 0 for i in vettore)
    for esponente, nome in zip(vettore, nomi):
        if esponente > 0:
            numeratore += mi(nome) if esponente == 1 else potenza(mi(nome), mn(str(esponente)))
        elif esponente < 0:
            valore = abs(esponente)
            denominatore += mi(nome) if valore == 1 else potenza(mi(nome), mn(str(valore)))
    if ha_negativi and ha_positivi:
        return frazione(riga(numeratore), riga(denominatore))
    if ha_negativi:
        return frazione(riga(mn("1")), riga(denominatore))
    if ha_positivi:
        return riga(numeratore)
    return ""


def grandezza_valore_mathml(valore: grand) -> str:
    return mn(str(valore.val)) + grandezza_unita_mathml(valore.u)


def grandezza_scientifica_mathml(valore: grand) -> str:
    return scr_sci(valore.sc, valore.po) + grandezza_unita_mathml(valore.u)


# ---------------------------------------------------------------------------
# Normalizzazione e annotazioni
# ---------------------------------------------------------------------------

def normalizza_matematica_html(contenuto: Any) -> str:
    """Normalizza le graffe MathML e il simbolo di prodotto nell'HTML."""
    testo = "" if contenuto is None else str(contenuto)
    testo = testo.replace(
        "<mfenced open='{' close=''><mtable>",
        "<mo>{</mo><mtable>",
    )
    testo = testo.replace(
        '<mfenced open="{" close=""><mtable>',
        "<mo>{</mo><mtable>",
    )
    testo = testo.replace("</mtable></mfenced></mrow>", "</mtable></mrow>")
    testo = re.sub(r"<mfenced(?:\s[^>]*)?>", "<mo>(</mo>", testo)
    testo = testo.replace("</mfenced>", "<mo>)</mo>")

    def _prodotto_uniforme(match: re.Match) -> str:
        interno = match.group(2)
        interno = interno.replace("&times;", "⋅").replace("&middot;", "⋅")
        interno = interno.replace("×", "⋅").replace("·", "⋅")
        if interno.strip() == "*":
            interno = "⋅"
        return match.group(1) + interno + match.group(3)

    testo = re.sub(
        r"(<mo\b[^>]*>)(.*?)(</mo>)",
        _prodotto_uniforme,
        testo,
        flags=re.S | re.I,
    )
    return testo.replace("&times;", "⋅").replace("&middot;", "⋅")


LATI_ANNOTAZIONE = ("destra", "sinistra")


def _controlla_lato(lato: Any) -> str:
    lato = str(lato).casefold()
    if lato not in LATI_ANNOTAZIONE:
        raise ValueError("Il lato deve essere 'destra' oppure 'sinistra'.")
    return lato


def numero_semplificato(valore: Any, risultato: Any, tipo: str = "apice",
                        lato: str = "destra") -> str:
    """Numero barrato con il valore risultante collocato in apice o pedice."""
    tipo = str(tipo).casefold()
    if tipo not in ("apice", "pedice"):
        raise ValueError("Il tipo deve essere 'apice' oppure 'pedice'.")
    lato = _controlla_lato(lato)
    base = (
        "<mtext><span style='display:inline-block;position:relative;"
        "padding:0 2px;'>"
        f"{valore}"
        "<span class='barra-semplificazione' style='position:absolute;"
        "left:-1px;right:-1px;top:52%;height:2px;background:black;"
        "transform:rotate(-24deg);transform-origin:center;"
        "pointer-events:none;'></span></span></mtext>"
    )
    esito = mn(risultato)
    if lato == "destra":
        return f"<msup>{base}{esito}</msup>" if tipo == "apice" else f"<msub>{base}{esito}</msub>"
    if tipo == "apice":
        return f"<mmultiscripts>{base}<none/><none/><mprescripts/><none/>{esito}</mmultiscripts>"
    return f"<mmultiscripts>{base}<none/><none/><mprescripts/>{esito}<none/></mmultiscripts>"


def frazione_annotata(n: Any, d: Any, n_risultato: Any = None,
                      d_risultato: Any = None, lato_n: str = "destra",
                      lato_d: str = "destra") -> str:
    numeratore = mn(n) if n_risultato is None else numero_semplificato(n, n_risultato, "apice", lato_n)
    denominatore = mn(d) if d_risultato is None else numero_semplificato(d, d_risultato, "pedice", lato_d)
    return frazione(numeratore, denominatore)


def prodotto_annotato(parti: Iterable[Any], risultato: Any = None,
                      operatore: str = "⋅") -> str:
    testo = mo(operatore).join(str(parte) for parte in parti)
    if risultato is not None:
        testo += mo("=") + str(getattr(risultato, "m", risultato))
    return riga(testo)


# ---------------------------------------------------------------------------
# Monomi, binomi e notazioni specifiche
# ---------------------------------------------------------------------------

def _scrivi_monomio(num: Any, lettera: str = "", grado: int = 0,
                     aggiungi_piu: bool = False) -> str:
    coeff = _come_frac(num)
    if coeff.n == 0:
        return ""
    segno = mo("&minus;") if coeff.segno < 0 else (mo("+") if aggiungi_piu else "")
    ha_parte_letterale = bool(lettera) and grado > 0
    coefficiente = "" if ha_parte_letterale and coeff.n == 1 and coeff.d == 1 else frac_mathml(coeff)
    if not ha_parte_letterale:
        parte_letterale = ""
    elif grado == 1:
        parte_letterale = mi(lettera)
    else:
        parte_letterale = potenza(mi(lettera), mn(str(grado)))
    return segno + coefficiente + parte_letterale


def smono(num: Any, let: str, pot: int) -> str:
    return _scrivi_monomio(num, let, pot, aggiungi_piu=True)


def smono1(num: Any, let: str, pot: int) -> str:
    return _scrivi_monomio(num, let, pot, aggiungi_piu=False)


def bi(coeff_x: Any, termine_noto: Any) -> str:
    a = _come_frac(coeff_x)
    b = _come_frac(termine_noto)
    if a.n == 0:
        return riga(smono1(b, "", 0))
    return riga(smono1(a, "x", 1) + smono(b, "", 0))


def bi2(coeff_x: Any, termine_noto: Any) -> str:
    a = _come_frac(coeff_x)
    b = _come_frac(termine_noto)
    if a.n == 0:
        return riga(smono1(b, "", 0))
    return riga(smono(a, "x", 1) + smono(b, "", 0))


def scrivisegno(segno: int, dove: int) -> str:
    return mo("+") if int(segno) * int(dove) == 1 else mo("&minus;")


def soluzioni(coeff_x: Any, termine_noto: Any) -> str:
    """Compatibilità: rappresenta in MathML la soluzione di ax+b>0."""
    from .metodi import risolvi_disequazione_lineare
    risultato = risolvi_disequazione_lineare(coeff_x, termine_noto)
    insieme_reali = "<mi mathvariant='double-struck'>R</mi>"
    if risultato["tipo"] == "tutti":
        return mi("x") + mo("&isin;") + insieme_reali
    if risultato["tipo"] == "nessuno":
        return mi("x") + mo("&notin;") + insieme_reali
    limite = frac_con_segno_mathml(risultato["limite"])
    return mi("x") + mo(risultato["operatore"]) + riga(limite)


def scr_sci(val: Any, esponente: int) -> str:
    mantissa = round(val, 2)
    esponente = int(esponente)
    if abs(mantissa) >= 10:
        mantissa /= 10
        esponente += 1
    coefficiente = mn(f"{mantissa:.2f}")
    if esponente == 0:
        return coefficiente
    if esponente == 1:
        return coefficiente + mo("⋅") + mn("10")
    return coefficiente + mo("⋅") + potenza(mn("10"), mn(str(esponente)))


def m_sp(n: int) -> str:
    """Spazio MathML invisibile, mantenuto per compatibilità."""
    return "<mphantom><mi>" + ("a" * int(n)) + "</mi></mphantom>"


# ---------------------------------------------------------------------------
# API di rappresentazione già introdotte in V10
# ---------------------------------------------------------------------------

def intervallo_mathml(inizio: Any = None, fine: Any = None,
                      aperto_inizio: bool = True,
                      aperto_fine: bool = True) -> str:
    sinistra = mo("(" if aperto_inizio else "[")
    valore_inizio = mi("−∞") if inizio is None else numero_mathml(inizio)
    separatore = mo(";")
    valore_fine = mi("+∞") if fine is None else numero_mathml(fine)
    destra = mo(")" if aperto_fine else "]")
    return mat(riga(sinistra + valore_inizio + separatore + valore_fine + destra))


def equazione_mathml(sinistra: Any, operatore: str, destra: Any) -> str:
    return mathml_equazione(sinistra, operatore, destra)


def sistema_mathml(righe: Iterable[Any] | Any) -> str:
    return sistema(righe)


__all__ = [
    "mn", "mo", "mi", "riga", "mat", "parentesi", "potenza", "potenza2",
    "frazione", "radice", "radiceq", "ugu", "spazio", "span", "logb", "l",
    "numero_mathml", "frazione_mathml", "polinomio_mathml", "intervallo_mathml",
    "equazione_mathml", "sistema_mathml", "normalizza_matematica_html",
    "numero_semplificato", "frazione_annotata", "prodotto_annotato",
    "smono", "smono1", "bi", "bi2", "scrivisegno", "soluzioni", "scr_sci",
    "m_sp", "frac_mathml", "frac_con_segno_mathml", "frac_testo", "frazione_algebrica_mathml",
    "grandezza_unita_mathml", "grandezza_valore_mathml",
    "grandezza_scientifica_mathml",
]
