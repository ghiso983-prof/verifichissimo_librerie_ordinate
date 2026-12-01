"""Compatibilità con la classe ``frac`` già presente in Verifichissimo.

Il motore non duplica gli algoritmi della classe: li richiama tramite import
locale e converte soltanto il valore esatto in ``fractions.Fraction``.
"""

from __future__ import annotations

from fractions import Fraction
from typing import Any


def classe_frac() -> type:
    # `metodi` è usato sia come pacchetto sia come modulo: l'import dal nome
    # esposto funziona in entrambi i casi (Cartella principale o cartella metodi).
    from metodi import frac
    return frac


def da_frac(valore: Any) -> Fraction:
    """Converte un ``frac`` (o un numero) in frazione esatta senza ridurlo."""
    if isinstance(valore, Fraction):
        return valore
    if hasattr(valore, "_frazione"):
        return Fraction(valore._frazione())
    if hasattr(valore, "n") and hasattr(valore, "d"):
        segno = getattr(valore, "segno", 1)
        return Fraction(segno * int(valore.n), int(valore.d))
    return Fraction(valore)


def a_frac(valore: Any) -> Any:
    """Crea un ``frac`` mediante il costruttore esistente (nessuna duplicazione)."""
    frazione = da_frac(valore)
    return classe_frac()(frazione.numerator, frazione.denominator)


def semplifica_frac(valore: Any) -> Any:
    """Usa ``frac.semplifica()``: restituisce una nuova istanza, non muta l'originale."""
    return a_frac(valore).semplifica()


def html_annotato(frazione_semplificata: Any, lato_n: str = "destra",
                  lato_d: str = "destra") -> str:
    """MathML barrato della frazione, prodotto dalla classe ``frac``."""
    return frazione_semplificata.m_semplificazione(lato_n, lato_d)


def verifica_base() -> dict[str, Any]:
    """Controlli minimi di compatibilità, usati anche dai test."""
    frac = classe_frac()
    originale = frac(2, 4)
    ridotta = originale.semplifica()
    return {
        "originale_n": originale.n,
        "originale_d": originale.d,
        "ridotta_n": ridotta.n,
        "ridotta_d": ridotta.d,
        "originale_invariata": originale.n == 2 and originale.d == 4,
        "valore_originale": da_frac(originale),
        "valore_ridotto": da_frac(ridotta),
    }
