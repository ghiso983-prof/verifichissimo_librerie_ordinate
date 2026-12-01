"""Supporto comune ai generatori della libreria di collaudo V8.

Il modulo non contiene logica didattica: fornisce solo marcatori stabili,
formattazione Italiana dei numeri e accesso ai renderer già presenti in V7.
"""

from __future__ import annotations

import html
import json
from typing import Any, Callable, Iterable

from Motore import parse
from Motore.mathml import mathml, mathml_equazione


def _notazione_utente(valore: Any) -> Any:
    """Uniforma il prodotto a ``⋅`` in ogni stringa destinata all'utente."""
    if isinstance(valore, str):
        return valore.replace("*", "⋅")
    if isinstance(valore, dict):
        return {chiave: _notazione_utente(v) for chiave, v in valore.items()}
    if isinstance(valore, (list, tuple)):
        return [_notazione_utente(v) for v in valore]
    return valore


def marca_caso(tipo: str, dati: dict[str, Any]) -> str:
    """Commento HTML con i dati iniziali, usato dal verificatore indipendente.

    Il marcatori è dato macchina e resta in notazione ASCII: la notazione
    visuale ``⋅`` è applicata soltanto al testo mostrato all'utente.
    """
    payload = json.dumps(
        {"tipo": tipo, "dati": dati},
        ensure_ascii=False, sort_keys=True, separators=(",", ":"),
    )
    return f"<!--V8CASO {html.escape(payload, quote=True)}-->"


def testo_con_caso(tipo: str, dati: dict[str, Any], corpo: str) -> str:
    return marca_caso(tipo, dati) + corpo


def risultato(valore: Any) -> str:
    """Risultato finale marcato, con confronto stabile nel verificatore."""
    testo = _notazione_utente(str(valore))
    return f"<span data-v8='risultato'>{html.escape(testo)}</span>"


def passaggi(*righe: str) -> str:
    elementi = "".join(f"<li>{_notazione_utente(riga)}</li>" for riga in righe)
    return f"<ol class='passaggi-v8'>{elementi}</ol>"


def fmt(valore: float | int, decimali: int = 2) -> str:
    """Formattazione numerica Italiana: virgola come separatore decimale."""
    return f"{float(valore):.{decimali}f}".replace(".", ",")


def mml(espressione: str) -> str:
    return mathml(parse(espressione))


def mml_eq(equazione: str) -> str:
    sinistra, operatore, destra = _split_equazione(equazione)
    return mathml_equazione(parse(sinistra), operatore, parse(destra))


def _split_equazione(equazione: str) -> tuple[str, str, str]:
    for operatore in ("≤", "≥", "<", ">", "="):
        if operatore in equazione:
            sinistra, destra = equazione.split(operatore, 1)
            return sinistra.strip(), operatore, destra.strip()
    raise ValueError(f"Equazione/disequazione non riconosciuta: {equazione}")


def nuovo_valore(genera: Callable[[], Any], usati: Iterable[Any],
                  tentativi: int = 80) -> Any:
    """Restituisce un valore non ancora usato, rigenerando se necessario."""
    gia_usati = set(usati)
    for _ in range(tentativi):
        valore = genera()
        if valore not in gia_usati:
            return valore
    return genera()


def frazione_html(numeratore: int, denominatore: int) -> str:
    if denominatore == 1:
        return f"<mn>{numeratore}</mn>"
    return f"<mfrac><mn>{numeratore}</mn><mn>{denominatore}</mn></mfrac>"


def radice_html(radicando: int) -> str:
    return f"<msqrt><mn>{radicando}</mn></msqrt>"
