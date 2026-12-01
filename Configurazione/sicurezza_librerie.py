"""Regole comuni di sicurezza per il caricamento delle librerie.

Il codice Python delle librerie viene compilato ed eseguito in memoria. Questo
modulo raccoglie l'allowlist dei moduli, i builtins consentiti e i controlli sui
percorsi, condivisi dal caricatore JSON storico e dal formato VLB.
"""

from __future__ import annotations

import builtins
import importlib
from pathlib import Path
from typing import Any

MODULI_CONSENTITI = frozenset(
    {"random", "math", "fractions", "itertools", "functools", "metodi",
     "Motore", "Frazioni", "Grafica"}
)

# Builtins effettivamente usati dai generatori reali, più il minimo necessario
# alla definizione delle classi e alla gestione degli errori.
BUILTINS_CONSENTITI = (
    "__build_class__",
    "__import__",
    "abs",
    "all",
    "any",
    "assert",
    "bool",
    "dict",
    "enumerate",
    "float",
    "format",
    "int",
    "isinstance",
    "len",
    "list",
    "locals",
    "max",
    "min",
    "object",
    "range",
    "round",
    "set",
    "sorted",
    "staticmethod",
    "str",
    "sum",
    "tuple",
    "zip",
    "AssertionError",
    "Exception",
    "ImportError",
    "IndexError",
    "KeyError",
    "RuntimeError",
    "TypeError",
    "ValueError",
    "ZeroDivisionError",
)


def import_limitato(
    name: str,
    globals: dict[str, Any] | None = None,
    locals: dict[str, Any] | None = None,
    fromlist: tuple[str, ...] = (),
    level: int = 0,
) -> Any:
    """Consente soltanto gli import dichiarati e necessari ai generatori."""
    if level or name.split(".")[0] not in MODULI_CONSENTITI:
        raise ImportError(f"Import non consentito in una libreria: {name}")
    return importlib.import_module(name)


def builtins_limitati() -> dict[str, Any]:
    """Restituisce i builtins ammessi nel namespace di una libreria."""
    risultato = {
        nome: getattr(builtins, nome)
        for nome in BUILTINS_CONSENTITI
        if nome != "__import__" and hasattr(builtins, nome)
    }
    risultato["__import__"] = import_limitato
    return risultato


def percorso_consentito(percorso: Path, radici: tuple[Path, ...]) -> bool:
    """Vero se il percorso risolto ricade in una delle radici autorizzate."""
    try:
        risolto = percorso.resolve()
    except OSError:
        return False
    return any(
        risolto == radice.resolve() or radice.resolve() in risolto.parents
        for radice in radici
    )


def modulo_consentito(nome: str) -> bool:
    """Vero se la radice del modulo è nell'allowlist."""
    return bool(nome) and nome.split(".")[0] in MODULI_CONSENTITI
