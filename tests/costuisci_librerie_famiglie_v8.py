"""Costruisce le due librerie V8 di collaudo matematico a 25 famiglie.

Le librerie «collaudo_v8_interi» e «collaudo_v8_frazioni» usano gli stessi
25 generatori con variante diversa. Il codice embedded nei JSON è un
semplice adattatore alla funzione pubblica ``metodi.collaudo_v8_famiglie.genera``.
Nessuna libreria esistente viene sovrascritta.
"""

from __future__ import annotations

import json
from pathlib import Path

from costuisci_libreria_v8 import BASE

CONFIGURAZIONI = {
    "interi": {
        "nome": "collaudo_v8_interi",
        "variante": "interi",
        "destinazione": BASE / "Matematica" / "Numeri casuali" / "collaudo_v8_interi.json",
        "descrizione": (
            "Collaudo matematico V8 - Interi: 25 famiglie, numeri di partenza "
            "compresi tra -9 e 9."
        ),
        "pref": "mat_I",
    },
    "frazioni": {
        "nome": "collaudo_v8_frazioni",
        "variante": "frazioni",
        "destinazione": BASE / "Matematica" / "Numeri casuali" / "collaudo_v8_frazioni.json",
        "descrizione": (
            "Collaudo matematico V8 - Frazioni: 25 famiglie, aritmetica esatta "
            "con numeratori -9..9 e denominatori 2..9."
        ),
        "pref": "mat_Z",
    },
}

FAMIGLIE = [
    "Somma/differenza di frazioni con denominatori lineari distinti",
    "Frazioni con coefficienti numerici nei denominatori",
    "Denominatori con fattori ripetuti",
    "Quadratica scomponibile e fattore lineare comune",
    "Numeratore di secondo grado e denominatore scomponibile",
    "Quadrato perfetto al denominatore",
    "Quadratico irriducibile e quadratico scomponibile",
    "Somma di tre o quattro frazioni algebriche",
    "Equazione con due frazioni e denominatori distinti",
    "Equazione con quadratica scomponibile e fattore comune",
    "Soluzione esclusa dalle condizioni di esistenza",
    "Equazione di primo grado con parentesi annidate",
    "Equazione di secondo grado con parentesi annidate e prodotti",
    "Equazione quadratica a due soluzioni reali distinte",
    "Equazione quadratica a soluzione doppia",
    "Equazione quadratica senza soluzioni reali",
    "Disequazione razionale con uno zero e un polo",
    "Disequazione con differenze di quadrati",
    "Disequazione ridotta a confronto numerico vero",
    "Disequazione ridotta a confronto numerico falso o non stretto",
    "Disequazione fattorizzata con due zeri semplici",
    "Disequazione fattorizzata con zero doppio",
    "Disequazione razionale con quattro punti critici",
    "Disequazione con fattore comune",
    "Disequazione con zero doppio e polo doppio",
]


def costruisci(chiave: str) -> Path:
    cfg = CONFIGURAZIONI[chiave]
    nome = cfg["nome"]
    esercizi = []
    for indice, descrizione in enumerate(FAMIGLIE, start=1):
        tipo = f"{cfg['pref']}{indice:02d}"
        codice = (
            "from metodi.collaudo_v8_famiglie import genera\n\n"
            f"def es{indice}():\n"
            f'    return genera("{cfg["variante"]}", {indice})\n'
        )
        esercizi.append({
            "id": f"{nome}.livellobase.es{indice}",
            "name": f"{tipo}: {descrizione}",
            "level": "livellobase",
            "description": (
                f"Collaudo matematico V8 - {tipo}: {descrizione}. "
                "Dati casuali a ogni generazione."
            ),
            "parameters": [],
            "fields": [],
            "source": {
                "file": (
                    "Dati/Librerie/Matematica/Numeri casuali/"
                    f"{nome}.json"
                ),
                "symbol": f"es{indice}",
            },
            "generator": {
                "language": "python",
                "entry_point": f"es{indice}",
                "code": codice,
                "dependencies": [{"module": "metodi"}],
            },
        })
    libreria = {
        "schema_version": "1.0",
        "library": {
            "id": nome,
            "name": nome,
            "description": cfg["descrizione"],
        },
        "exercises": esercizi,
    }
    destinazione = cfg["destinazione"]
    destinazione.parent.mkdir(parents=True, exist_ok=True)
    destinazione.write_text(
        json.dumps(libreria, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"{destinazione}: {len(esercizi)} esercizi")
    return destinazione


def main() -> None:
    for chiave in ("interi", "frazioni"):
        costruisci(chiave)


if __name__ == "__main__":
    main()
