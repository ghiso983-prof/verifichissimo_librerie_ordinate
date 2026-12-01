"""Rigenera il file .vlib della libreria somme/prodotti dal JSON di riferimento.

Uso:
    python tests/genera_vlib_somme_prodotti.py
    python tests/genera_vlib_somme_prodotti.py --check

Il codice dei metodi viene estratto con ``ast.get_source_segment``: non viene
riscritto. Gli import verso i moduli di progetto vengono mappati sui nuovi
moduli condivisi ``metodi.calcoli`` e ``metodi.visualizzazione``.
"""

from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path
from typing import Any

RADICE = Path(__file__).resolve().parent.parent
RIFERIMENTO = RADICE / "tests" / "riferimenti" / "somme_prodotti_interi_modello_estendibile.json"
USCITA = (
    RADICE
    / "Dati"
    / "Librerie"
    / "Matematica"
    / "Numeri casuali"
    / "somme_prodotti_interi_modello_estendibile.vlib"
)

MODULI_PROGETTO = {
    "metodi": "metodi.calcoli",
    "metodi.metodi": "metodi.calcoli",
    "metodi.metodi_visualizzazione": "metodi.visualizzazione",
}

GRUPPI = {
    "numero": "Modello matematico",
    "_p_somma": "Algebra canonica",
    "_valore_intero_elemento": "Valutazione numerica",
    "_mostra_razionale": "Rappresentazione MathML",
    "genera_intero": "Generazione",
    "_nega_elemento": "Svolgimento didattico",
}


def _testo(valore: str) -> str:
    return json.dumps(valore, ensure_ascii=False)


def _dato(valore: Any) -> str:
    if valore is True:
        return "true"
    if valore is False:
        return "false"
    if isinstance(valore, str):
        return _testo(valore)
    return repr(valore)


def _import(codice: str) -> tuple[list[str], list[str]]:
    """Restituisce (dipendenze standard, righe METODI ESTERNI)."""
    dipendenze: list[str] = []
    esterni: list[str] = []
    for nodo in ast.parse(codice).body:
        if isinstance(nodo, ast.Import):
            for alias in nodo.names:
                dipendenze.append(f"IMPORTA {alias.name}")
        elif isinstance(nodo, ast.ImportFrom):
            modulo = nodo.module or ""
            nomi = [alias.name for alias in nodo.names]
            if modulo.split(".")[0] in MODULI_PROGETTO:
                destinazione = MODULI_PROGETTO.get(modulo, modulo)
                for nome in nomi:
                    esterni.append(f"METODO {nome} DA {destinazione}")
            else:
                dipendenze.append(f"DA {modulo} IMPORTA {', '.join(nomi)}")
    return dipendenze, esterni


def _argomenti_crea_esercizio(codice: str) -> list[str]:
    for nodo in ast.parse(codice).body:
        if isinstance(nodo, ast.FunctionDef) and nodo.name == "crea_esercizio":
            return [arg.arg for arg in nodo.args.posonlyargs + nodo.args.args]
    raise SystemExit("crea_esercizio non trovato nel codice della libreria")


def _valori_esercizio(codice: str, simbolo: str, nomi: list[str]) -> dict[str, Any]:
    albero = ast.parse(codice)
    classe = next(
        (nodo for nodo in albero.body if isinstance(nodo, ast.ClassDef) and nodo.name == "livellobase"),
        None,
    )
    if classe is None:
        raise SystemExit("classe livellobase non trovata")
    nome_metodo = simbolo.rsplit(".", 1)[-1]
    metodo = next(
        (nodo for nodo in classe.body if isinstance(nodo, ast.FunctionDef) and nodo.name == nome_metodo),
        None,
    )
    if metodo is None:
        raise SystemExit(f"metodo {nome_metodo!r} non trovato in livellobase")
    ritorno = next((nodo for nodo in ast.walk(metodo) if isinstance(nodo, ast.Return)), None)
    if ritorno is None or not isinstance(ritorno.value, ast.Call):
        raise SystemExit(f"metodo {nome_metodo!r}: atteso 'return crea_esercizio(...)'")
    chiamata = ritorno.value
    if not isinstance(chiamata.func, ast.Name) or chiamata.func.id != "crea_esercizio":
        raise SystemExit(f"metodo {nome_metodo!r}: chiamata inattesa")
    valori: dict[str, Any] = {}
    for nome, argomento in zip(nomi, chiamata.args):
        try:
            valori[nome] = ast.literal_eval(argomento)
        except (ValueError, SyntaxError):
            valori[nome] = ast.unparse(argomento)
    for parola in chiamata.keywords:
        if parola.arg is None:
            raise SystemExit(f"metodo {nome_metodo!r}: argomenti ** non supportati")
        try:
            valori[parola.arg] = ast.literal_eval(parola.value)
        except (ValueError, SyntaxError):
            valori[parola.arg] = ast.unparse(parola.value)
    mancanti = [nome for nome in nomi if nome not in valori]
    if mancanti:
        raise SystemExit(f"metodo {nome_metodo!r}: argomenti mancanti {mancanti}")
    return valori


def genera_testo(percorso_riferimento: Path) -> str:
    dati = json.loads(percorso_riferimento.read_text(encoding="utf-8"))
    libreria = dati["library"]
    esercizi = dati["exercises"]
    codice = esercizi[0]["generator"]["code"]

    dipendenze, esterni = _import(codice)
    albero = ast.parse(codice)
    funzioni = [
        nodo
        for nodo in albero.body
        if isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef))
    ]
    nomi_crea = _argomenti_crea_esercizio(codice)

    righe: list[str] = [
        f"LIBRERIA {libreria['id']}",
        f"  NOME {_testo(libreria['name'])}",
        f"  DESCRIZIONE {_testo(libreria['description'])}",
        "  VERSIONE 1",
        "",
        "  DIPENDENZE",
    ]
    righe.extend(f"    {voce}" for voce in dipendenze)
    righe.extend(["  FINE DIPENDENZE", "", "  METODI INTERNI"])

    gruppi_visti: set[str] = set()
    for funzione in funzioni:
        gruppo = GRUPPI.get(funzione.name)
        if gruppo and gruppo not in gruppi_visti:
            if gruppi_visti and righe[-1] != "":
                righe.append("")
            righe.append(f"    # --- {gruppo} ---")
            gruppi_visti.add(gruppo)
        sorgente = ast.get_source_segment(codice, funzione)
        if sorgente is None:
            raise SystemExit(f"sorgente non disponibile per {funzione.name!r}")
        righe.extend(
            [
                f"    METODO {funzione.name}",
                "      CODICE",
                sorgente,
                "FINE CODICE",
                "    FINE METODO",
            ]
        )
    righe.extend(["  FINE METODI INTERNI", "", "  METODI ESTERNI"])
    righe.extend(f"    {voce}" for voce in esterni)
    righe.extend(["  FINE METODI ESTERNI", ""])

    for esercizio in esercizi:
        valori = _valori_esercizio(
            codice,
            esercizio.get("source", {}).get("symbol", ""),
            nomi_crea,
        )
        righe.extend(
            [
                f"  ESERCIZIO {esercizio['name']}",
                f"    DESCRIZIONE {_testo(esercizio['description'])}",
                f"    LIVELLO {esercizio['level']}",
                "    DATI",
            ]
        )
        righe.extend(f"      {nome} = {_dato(valore)}" for nome, valore in valori.items())
        righe.extend(
            [
                "    FINE DATI",
                "    CODICE",
                "def genera(dati):",
                "    return crea_esercizio("
                + ", ".join(f'dati["{nome}"]' for nome in valori)
                + ")",
                "FINE CODICE",
                "  FINE ESERCIZIO",
                "",
            ]
        )
    righe.append("FINE LIBRERIA")
    return "\n".join(righe) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--riferimento", type=Path, default=RIFERIMENTO)
    parser.add_argument("--uscita", type=Path, default=USCITA)
    parser.add_argument("--check", action="store_true", help="confronta senza scrivere")
    argomenti = parser.parse_args()

    testo = genera_testo(argomenti.riferimento)
    if argomenti.check:
        esistente = argomenti.uscita.read_text(encoding="utf-8") if argomenti.uscita.exists() else ""
        if testo != esistente:
            print(f"DIVERSO: {argomenti.uscita}")
            return 1
        print(f"IDENTICO: {argomenti.uscita}")
        return 0
    argomenti.uscita.write_text(testo, encoding="utf-8")
    print(f"scritto: {argomenti.uscita}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
