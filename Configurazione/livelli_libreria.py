"""Ordinamento ed etichette comuni dei livelli delle librerie."""

from __future__ import annotations

import re


def livello_valido(nome: str) -> bool:
    """Vero se il nome del livello è una stringa stampabile non vuota."""
    if not isinstance(nome, str):
        return False
    testo = nome.strip()
    return (
        bool(testo)
        and testo == nome
        and len(testo) <= 120
        and all(carattere.isprintable() for carattere in testo)
    )


def chiave_livello(nome: str) -> int:
    """Chiave numerica di ordinamento per un nome di livello."""
    n = nome.lower().strip()
    if "base" in n or n == "0":
        return -1
    m = re.search(r"\d+", n)
    return int(m.group()) if m else 999


def etichetta_livello(nome: str) -> str:
    """Etichetta leggibile mostrata per un nome di livello."""
    n = nome.lower().strip()
    if "base" in n or n == "0":
        return "Livello Base"
    m = re.search(r"\d+", n)
    return f"Livello {m.group()}" if m else f"Livello {nome}"
