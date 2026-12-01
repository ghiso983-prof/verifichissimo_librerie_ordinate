"""Costruisce le due librerie di collaudo V8: matematica e fisica.

Non modifica i generatori: crea soltanto i JSON letti dalla funzione reale
``Verifichissimo → Testa libreria``. Ogni esercizio ha un solo generatore e
il codice embedded è un semplice adattatore alla funzione corrispondente.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "Dati" / "Librerie"

CONFIGURAZIONI = {
    "matematica": {
        "nome": "collaudo_v8_matematica",
        "modulo": "collaudo_v8_matematica",
        "destinazione": BASE / "Matematica" / "Numeri casuali" / "collaudo_v8_matematica.json",
        "sorgente": "Dati/Librerie/Matematica/Numeri casuali/collaudo_v8_matematica.json",
        "descrizione": "Libreria di collaudo V8 - sola matematica: 8 tipologie, un generatore ciascuna.",
        "tipi": [
            ("mat_A", "mat_A", "Espressioni numeriche con frazioni e parentesi"),
            ("mat_B", "mat_B", "Frazioni letterali e termini simili"),
            ("mat_C", "mat_C", "Equazioni di primo grado con frazioni"),
            ("mat_D", "mat_D", "Equazioni razionali e condizioni di esistenza"),
            ("mat_E", "mat_E", "Equazioni di secondo grado passo passo"),
            ("mat_F", "mat_F", "Disequazioni di primo grado"),
            ("mat_G", "mat_G", "Disequazioni di secondo grado"),
            ("mat_H", "mat_H", "Disequazioni razionali"),
        ],
    },
    "fisica": {
        "nome": "collaudo_v8_fisica",
        "modulo": "collaudo_v8_fisica",
        "destinazione": BASE / "Fisica" / "Numeri casuali" / "collaudo_v8_fisica.json",
        "sorgente": "Dati/Librerie/Fisica/Numeri casuali/collaudo_v8_fisica.json",
        "descrizione": "Libreria di collaudo V8 - sola fisica: 15 tipologie, un generatore ciascuna.",
        "tipi": [
            (f"fis_F{i:02d}", f"fis_f{i:02d}", desc)
            for i, desc in enumerate(
                [
                    "Piano orizzontale senza attrito",
                    "Piano orizzontale con attrito dinamico",
                    "Forza inclinata verso l'alto con attrito",
                    "Forza inclinata verso il basso con attrito",
                    "Macchina di Atwood con masse diverse",
                    "Macchina di Atwood con masse uguali",
                    "Tavolo e massa sospesa senza attrito",
                    "Tavolo e massa sospesa con attrito",
                    "Due corpi su piano orizzontale senza attrito",
                    "Due corpi su piano orizzontale con attrito",
                    "Piano inclinato senza attrito",
                    "Piano inclinato con attrito in discesa",
                    "Piano inclinato con attrito in salita",
                    "Ascensore in salita",
                    "Ascensore in discesa",
                ],
                start=1,
            )
        ],
    },
}


def costruisci(chiave: str) -> Path:
    cfg = CONFIGURAZIONI[chiave]
    nome = cfg["nome"]
    esercizi = []
    for indice, (tipo, funzione, descrizione) in enumerate(cfg["tipi"], start=1):
        codice = (
            f"from metodi.{cfg['modulo']} import {funzione}\n\n"
            f"def es{indice}():\n"
            f"    return {funzione}()\n"
        )
        esercizi.append(
            {
                "id": f"{nome}.livellobase.es{indice}",
                "name": f"{tipo}: {descrizione}",
                "level": "livellobase",
                "description": f"Collaudo V8 - {tipo}: {descrizione}. Dati casuali a ogni generazione.",
                "parameters": [],
                "fields": [],
                "source": {
                    "file": cfg["sorgente"],
                    "symbol": f"es{indice}",
                },
                "generator": {
                    "language": "python",
                    "entry_point": f"es{indice}",
                    "code": codice,
                    "dependencies": [{"module": "metodi"}],
                },
            }
        )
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
        json.dumps(libreria, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"{destinazione}: {len(esercizi)} esercizi")
    return destinazione


def main() -> None:
    for chiave in ("matematica", "fisica"):
        costruisci(chiave)


if __name__ == "__main__":
    main()
