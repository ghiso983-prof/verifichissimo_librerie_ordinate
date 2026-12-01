"""API pubblica del pacchetto metodi.

Il calcolo è definito in ``metodi.py``; la rappresentazione in
``metodi_visualizzazione.py``. Le API storiche restano disponibili da
``import metodi`` per mantenere compatibili le librerie JSON esistenti.
"""

from . import metodi as _calcolo
from . import metodi_visualizzazione as _visualizzazione
from .metodi import *  # noqa: F401,F403
from .metodi_visualizzazione import *  # noqa: F401,F403

__all__ = list(_calcolo.__all__) + list(_visualizzazione.__all__)
