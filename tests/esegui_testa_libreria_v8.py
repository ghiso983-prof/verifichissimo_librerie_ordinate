"""Esegue la funzione reale 'Testa libreria' per una libreria di collaudo.

Usa ``V2Services`` esattamente come la GUI e poi ``motore_esercizi.genera_esercizi``.
L'HTML prodotto in Output viene copiato in tests/risultati con un nome stabile.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import random
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from motore_esercizi import genera_esercizi  # noqa: E402
from services.services import V2Services  # noqa: E402

LIBRERIE = (
    "collaudo_v8_matematica",
    "collaudo_v8_fisica",
    "collaudo_v8_interi",
    "collaudo_v8_frazioni",
)
PREFISSI = {"Matematica": "mat_", "Fisica": "fis_"}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--quantita", type=int, default=10)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--nome", required=True)
    parser.add_argument("--libreria", required=True, choices=LIBRERIE)
    args = parser.parse_args()

    random.seed(args.seed)
    services = V2Services()
    lib = next((x for x in services.gestore.librerie if x.nome == args.libreria), None)
    if lib is None or getattr(lib, "errore", None):
        raise SystemExit(f"Libreria {args.libreria} non caricata: {getattr(lib, 'errore', None)}")

    esercizi = [es for livello in lib.livelli.values() for es in livello]
    prefisso = PREFISSI.get(lib.materia)
    if prefisso is None:
        raise SystemExit(f"Materia non riconosciuta per {args.libreria}: {lib.materia}")
    estranei = [es.nome for es in esercizi if not es.nome.startswith(prefisso)]
    if estranei:
        raise SystemExit(f"Esercizi di disciplina sbagliata in {args.libreria}: {estranei}")

    generatori = {
        f"{lib.nome}_{es.id_esercizio}_{indice}": es.funzione
        for indice, es in enumerate(esercizi)
    }
    quantita = {nome: args.quantita for nome in generatori}
    percorso = genera_esercizi(
        generatori,
        quantita,
        20,
        services.cartella_output(),
        f"test_{lib.nome}.html",
    )
    destinazione = ROOT / "tests" / "risultati" / f"{args.nome}.html"
    destinazione.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(percorso, destinazione)
    print(
        f"libreria={lib.nome} materia={lib.materia} seed={args.seed} "
        f"quantita={args.quantita} esercizi={len(esercizi)} "
        f"output={percorso} copia={destinazione}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
