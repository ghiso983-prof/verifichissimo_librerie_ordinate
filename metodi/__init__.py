"""API pubblica del pacchetto metodi.

Le quattro famiglie richieste sono:

- ``calcoli``: frazioni, radici, polinomi e frazioni algebriche;
- ``svolgimento``: fattorizzazione, radici e disequazioni;
- ``generazione``: numeri e coefficienti casuali;
- ``visualizzazione``: rappresentazione MathML/HTML.

Le API storiche restano disponibili da ``import metodi`` e i percorsi
``metodi.metodi`` / ``metodi.metodi_visualizzazione`` sono mantenuti come
alias per le librerie JSON e i collaudi esistenti.
"""

import sys as _sys

from . import calcoli as _calcoli
from . import generazione as _generazione
from . import svolgimento as _svolgimento
from . import visualizzazione as _visualizzazione
from .calcoli import *  # noqa: F401,F403
from .generazione import *  # noqa: F401,F403
from .svolgimento import *  # noqa: F401,F403
from .visualizzazione import *  # noqa: F401,F403

# Ordine storico delle API di calcolo, mantenuto per compatibilita.
_ALL_LEGACY = [
    "macs", "nmax", "lettere", "nprimi", "mcd", "frac",
    "radicabile", "semplifica_radice", "inv", "frin",
    "semplifica_termini_incrociati", "rr", "ran", "rnum", "geso",
    "dividi", "oper", "operinv", "op", "frs", "fracas", "rnfr",
    "sci", "grand", "polix", "FrazioneAlgebrica", "fraz_alg",
    "somma_frazioni", "polinomio_da_espressione",
    "risolvi_disequazione_lineare",
]

for _modulo in (_svolgimento, _generazione):
    for _nome in _modulo.__all__:
        if not hasattr(_calcoli, _nome):
            setattr(_calcoli, _nome, getattr(_modulo, _nome))

_calcoli.__all__ = list(_ALL_LEGACY)

# Alias dei vecchi moduli: il codice esistente continua a importarli.
_sys.modules[__name__ + ".metodi"] = _calcoli
_sys.modules[__name__ + ".metodi_visualizzazione"] = _visualizzazione
metodi = _calcoli
metodi_visualizzazione = _visualizzazione

__all__ = list(_ALL_LEGACY) + list(_visualizzazione.__all__)
