"""Caricamento sicuro e controllato delle librerie in formato JSON.

Il generatore resta codice Python, ma viene letto dal JSON, validato,
compilato ed eseguito in memoria: non vengono creati file .py intermedi.
"""

from __future__ import annotations

import hashlib
import importlib
import json
import re
from pathlib import Path
from typing import Any, Callable

from Configurazione.livelli_libreria import (
    chiave_livello,
    etichetta_livello,
    livello_valido,
)
from Configurazione.modelli import InfoEsercizio, InfoLibreria
from Configurazione.sicurezza_librerie import (
    MODULI_CONSENTITI,
    builtins_limitati,
    percorso_consentito,
)

SCHEMA_VERSION = "1.1"
SCHEMA_VERSIONI_COMPATIBILI = frozenset({"1.0", "1.1"})

REGEX_ID = re.compile(r"^[A-Za-z0-9_.-]+$")
REGEX_ENTRY_POINT = re.compile(
    r"^[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*$"
)

DESCRIZIONI_GENERICHE = frozenset(
    {
        "descrizione non disponibile",
        "esercizio di matematica",
        "generazione di esercizi",
        "esercizio di livello base",
    }
)


class ErroreLibreriaJSON(ValueError):
    """Sollevata quando un file JSON non è una libreria valida e attendibile."""


def carica_dati(percorso: Path) -> dict[str, Any]:
    """Legge un file JSON di libreria, con errori espliciti e leggibili."""
    try:
        testo = percorso.read_text(encoding="utf-8")
    except OSError as exc:
        raise ErroreLibreriaJSON(f"Impossibile leggere {percorso.name}: {exc}") from exc
    try:
        dati = json.loads(testo)
    except json.JSONDecodeError as exc:
        raise ErroreLibreriaJSON(f"JSON non valido in {percorso.name}: {exc}") from exc
    if not isinstance(dati, dict):
        raise ErroreLibreriaJSON(f"{percorso.name}: atteso un oggetto JSON.")
    return dati


def valida_libreria(
    dati: dict[str, Any],
    percorso: Path,
    radici: tuple[Path, ...],
) -> list[dict[str, Any]]:
    """Valida schema, provenienza e campi di tutti gli esercizi."""
    if not percorso_consentito(percorso, radici):
        raise ErroreLibreriaJSON(
            f"Libreria fuori dalle cartelle autorizzate: {percorso}"
        )
    if dati.get("schema_version") not in SCHEMA_VERSIONI_COMPATIBILI:
        raise ErroreLibreriaJSON(
            f"{percorso.name}: schema_version non supportata "
            f"({dati.get('schema_version')!r}); attese "
            f"{sorted(SCHEMA_VERSIONI_COMPATIBILI)!r}."
        )

    libreria = dati.get("library")
    if not isinstance(libreria, dict):
        raise ErroreLibreriaJSON(f"{percorso.name}: manca l'oggetto 'library'.")
    for chiave in ("id", "name"):
        valore = libreria.get(chiave)
        if not isinstance(valore, str) or not valore.strip():
            raise ErroreLibreriaJSON(f"{percorso.name}: library.{chiave} non valido.")

    methods = dati.get("methods")
    if methods is not None:
        if not isinstance(methods, dict):
            raise ErroreLibreriaJSON(f"{percorso.name}: 'methods' deve essere un oggetto.")
        if methods.get("language") != "python":
            raise ErroreLibreriaJSON(f"{percorso.name}: linguaggio methods non supportato.")
        codice_methods = methods.get("code")
        if not isinstance(codice_methods, str) or not codice_methods.strip():
            raise ErroreLibreriaJSON(f"{percorso.name}: methods.code mancante o vuoto.")
        dipendenze_methods = methods.get("dependencies", [])
        if not isinstance(dipendenze_methods, list):
            raise ErroreLibreriaJSON(f"{percorso.name}: methods.dependencies deve essere un elenco.")
        for dipendenza in dipendenze_methods:
            if not isinstance(dipendenza, dict):
                raise ErroreLibreriaJSON(f"{percorso.name}: dipendenza methods non valida.")
            modulo = str(dipendenza.get("module", "")).split(".")[0]
            if modulo not in MODULI_CONSENTITI:
                raise ErroreLibreriaJSON(
                    f"{percorso.name}: dipendenza methods non consentita: {modulo}"
                )
        try:
            compile(codice_methods, str(percorso), "exec")
        except SyntaxError as exc:
            raise ErroreLibreriaJSON(
                f"{percorso.name}: methods.code non compilabile: {exc}"
            ) from exc

    esercizi = dati.get("exercises")
    if not isinstance(esercizi, list) or not esercizi:
        raise ErroreLibreriaJSON(f"{percorso.name}: 'exercises' deve essere un elenco non vuoto.")

    visti: set[str] = set()
    for indice, esercizio in enumerate(esercizi):
        if not isinstance(esercizio, dict):
            raise ErroreLibreriaJSON(f"{percorso.name}: esercizio {indice} non valido.")
        id_es = esercizio.get("id")
        if not isinstance(id_es, str) or not REGEX_ID.fullmatch(id_es):
            raise ErroreLibreriaJSON(f"{percorso.name}: id esercizio non valido in posizione {indice + 1}: {id_es!r}")
        if id_es in visti:
            raise ErroreLibreriaJSON(f"{percorso.name}: esercizio duplicato in posizione {indice + 1}")
        visti.add(id_es)

        livello = esercizio.get("level")
        if not livello_valido(livello):
            raise ErroreLibreriaJSON(f"{percorso.name}: livello non valido: {livello!r}")

        descrizione = esercizio.get("description")
        if not isinstance(descrizione, str) or not descrizione.strip():
            raise ErroreLibreriaJSON(f"{percorso.name}: descrizione mancante in posizione {indice + 1}")
        if descrizione.strip().lower() in DESCRIZIONI_GENERICHE:
            raise ErroreLibreriaJSON(f"{percorso.name}: descrizione generica in posizione {indice + 1}")

        # Il campo 'name' è già previsto dallo schema delle librerie V5:
        # contiene il nome breve mostrato in interfaccia. Le librerie senza
        # questo campo restano caricabili e usano la descrizione come fallback.
        nome_breve = esercizio.get("name")
        if nome_breve is not None:
            if not isinstance(nome_breve, str) or not nome_breve.strip():
                raise ErroreLibreriaJSON(
                    f"{percorso.name}: name non valido in posizione {indice + 1}"
                )
            if "\n" in nome_breve or "\r" in nome_breve:
                raise ErroreLibreriaJSON(
                    f"{percorso.name}: name deve essere una sola riga in posizione {indice + 1}"
                )

        for chiave in ("parameters", "fields"):
            if not isinstance(esercizio.get(chiave), list):
                raise ErroreLibreriaJSON(
                    f"{percorso.name}: {chiave} deve essere un elenco in posizione {indice + 1}"
                )

        sorgente = esercizio.get("source")
        if not isinstance(sorgente, dict):
            raise ErroreLibreriaJSON(f"{percorso.name}: source mancante in posizione {indice + 1}")
        percorso_sorgente = sorgente.get("file")
        if not isinstance(percorso_sorgente, str) or not percorso_sorgente:
            raise ErroreLibreriaJSON(f"{percorso.name}: source.file mancante in posizione {indice + 1}")
        sorgente_percorso = Path(percorso_sorgente)
        if not sorgente_percorso.is_absolute():
            radice_librerie = radici[0] if radici else Path(__file__).resolve().parent.parent / "Dati" / "Librerie"
            radice_app = radice_librerie.parents[1] if radice_librerie.name.casefold() == "librerie" else Path(__file__).resolve().parent.parent
            sorgente_percorso = radice_app / sorgente_percorso
        if not percorso_consentito(sorgente_percorso, radici):
            raise ErroreLibreriaJSON(
                f"{percorso.name}: sorgente fuori dalle cartelle autorizzate: "
                f"{percorso_sorgente}"
            )

        generatore = esercizio.get("generator")
        if not isinstance(generatore, dict):
            raise ErroreLibreriaJSON(f"{percorso.name}: generator mancante in posizione {indice + 1}")
        if generatore.get("language") != "python":
            raise ErroreLibreriaJSON(f"{percorso.name}: linguaggio non supportato in posizione {indice + 1}")
        entry_point = generatore.get("entry_point")
        if not isinstance(entry_point, str) or not REGEX_ENTRY_POINT.fullmatch(entry_point):
            raise ErroreLibreriaJSON(f"{percorso.name}: entry_point non valido in posizione {indice + 1}")
        codice = generatore.get("code")
        if not isinstance(codice, str) or not codice.strip():
            raise ErroreLibreriaJSON(f"{percorso.name}: codice generatore vuoto in posizione {indice + 1}")
        dipendenze = generatore.get("dependencies", [])
        if not isinstance(dipendenze, list):
            raise ErroreLibreriaJSON(f"{percorso.name}: dependencies non valido in posizione {indice + 1}")
        for dipendenza in dipendenze:
            if not isinstance(dipendenza, dict):
                raise ErroreLibreriaJSON(
                    f"{percorso.name}: dipendenza non valida in posizione {indice + 1}"
                )
            modulo = str(dipendenza.get("module", "")).split(".")[0]
            if modulo not in MODULI_CONSENTITI:
                raise ErroreLibreriaJSON(
                    f"{percorso.name}: dipendenza non consentita in posizione {indice + 1}: {modulo}"
                )
        try:
            compile(codice, str(percorso), "exec")
        except SyntaxError as exc:
            raise ErroreLibreriaJSON(
                f"{percorso.name}: codice generatore non compilabile in posizione {indice + 1}: {exc}"
            ) from exc
    return esercizi


class EsecutoreGeneratori:
    """Compila una volta il codice della libreria e risolve gli entry point."""

    def __init__(self) -> None:
        self._namespace: dict[tuple[str, str], dict[str, Any]] = {}

    def ottieni_namespace(self, percorso: Path, dati: dict[str, Any]) -> dict[str, Any]:
        payload = json.dumps(dati, ensure_ascii=False, sort_keys=True)
        chiave = (str(percorso), hashlib.sha256(payload.encode("utf-8")).hexdigest())
        if chiave in self._namespace:
            return self._namespace[chiave]
        namespace: dict[str, Any] = {
            "__name__": f"_libreria_json_{percorso.stem}",
            "__file__": str(percorso.with_suffix(".py")),
            "__builtins__": builtins_limitati(),
        }

        def prepara_dipendenze(sezione: dict[str, Any] | None) -> None:
            if not isinstance(sezione, dict):
                return
            for dipendenza in sezione.get("dependencies", []) or []:
                if not isinstance(dipendenza, dict):
                    continue
                modulo_nome = str(dipendenza.get("module", "")).strip()
                if not modulo_nome:
                    continue
                modulo = importlib.import_module(modulo_nome)
                namespace[modulo_nome.split(".")[0]] = importlib.import_module(modulo_nome.split(".")[0])

        methods = dati.get("methods")
        if methods is not None:
            prepara_dipendenze(methods)
            try:
                compilato_methods = compile(
                    str(methods["code"]),
                    str(percorso),
                    "exec",
                )
                exec(compilato_methods, namespace)
            except Exception as exc:
                nome = str(dati.get("library", {}).get("name") or percorso.stem)
                raise ErroreLibreriaJSON(
                    f"Errore nella sezione methods della libreria "
                    f"{nome!r}: {type(exc).__name__}: {exc}"
                ) from exc
        self._namespace[chiave] = namespace
        return namespace

    def funzione(
        self,
        percorso: Path,
        generatore: dict[str, Any],
        dati_libreria: dict[str, Any],
        id_es: str,
        etichetta: str = "",
    ) -> Callable[[], Any]:
        codice = str(generatore["code"])
        namespace_base = self.ottieni_namespace(percorso, dati_libreria)
        namespace = dict(namespace_base)
        prepara_generatore = dict(generatore)
        for dipendenza in prepara_generatore.get("dependencies", []) or []:
            if not isinstance(dipendenza, dict):
                continue
            modulo_nome = str(dipendenza.get("module", "")).strip()
            if modulo_nome:
                namespace[modulo_nome.split(".")[0]] = importlib.import_module(modulo_nome.split(".")[0])
        try:
            compilato_generatore = compile(codice, str(percorso), "exec")
            exec(compilato_generatore, namespace)
        except SyntaxError as exc:
            raise ErroreLibreriaJSON(
                f"Libreria {percorso.stem!r}, esercizio {id_es}: "
                f"errore di compilazione del generatore: {exc}"
            ) from exc
        except Exception as exc:
            raise ErroreLibreriaJSON(
                f"Libreria {percorso.stem!r}, esercizio {id_es}: "
                f"errore durante l'esecuzione del generatore: "
                f"{type(exc).__name__}: {exc}"
            ) from exc
        parti = str(generatore["entry_point"]).split(".")
        obiettivo: Any = namespace.get(parti[0])
        for parte in parti[1:]:
            obiettivo = getattr(obiettivo, parte, None) if obiettivo is not None else None
            if obiettivo is None:
                raise ErroreLibreriaJSON(
                    f"{percorso.name}: entry_point "
                    f"{generatore['entry_point']!r} non trovato per {etichetta or id_es}"
                )
        if not callable(obiettivo):
            raise ErroreLibreriaJSON(
                f"{percorso.name}: entry_point non richiamabile per {etichetta or id_es}"
            )
        return obiettivo


def genera_contesto_v10(radice: Path, librerie: Any = None) -> str:
    """Genera il contesto tecnico per librerie didattiche e di collaudo.

    Include la struttura realmente caricata, la sintassi del formato VLB, lo
    schema JSON storico e il sorgente dei moduli matematici rilevanti.
    """
    radice = Path(radice).resolve()
    parti = [
        "# Verifichissimo Riordinato - Contesto tecnico per librerie",
        "",
        "## Architettura effettiva",
        "- Entry point: `verifichissimo.py`.",
        "- Librerie VLB: `Dati/Librerie/<Materia>/<Tipo>/<Nome>.vlib`.",
        "- Librerie JSON storiche: `Dati/Librerie/<Materia>/<Tipo>/<Nome>.json`.",
        "- Caricamento: `services/services.py` -> `Configurazione/gestore_librerie.py`",
        "  -> `Configurazione/librerie_vlib.py` oppure `librerie_json.py`",
        "  -> `motore_esercizi.py`.",
        "- Calcolo: `metodi/calcoli.py`, `metodi/svolgimento.py`, `metodi/generazione.py`, `Motore/`, `Frazioni/risolutori.py`.",
        "- Rappresentazione: `metodi/visualizzazione.py`, `Motore/mathml.py`.",
        "",
        "## Formato VLB (.vlib)",
        "Sezioni: `LIBRERIA`, `NOME`, `DESCRIZIONE`, `VERSIONE`, `DIPENDENZE`,",
        "`METODI INTERNI`, `METODI ESTERNI`, `ESERCIZIO` (`DESCRIZIONE`, `LIVELLO`,",
        "`DATI`, `CODICE`) e `FINE LIBRERIA`.",
        "Ogni metodo interno è un blocco `METODO <nome>` con `CODICE ... FINE CODICE`.",
        "I metodi esterni sono dichiarati `METODO <nome> DA <modulo>` e risolti",
        "all'import. Il codice di ogni esercizio definisce `genera(dati)` e riceve il",
        "dizionario della sezione `DATI`.",
        "",
        "## Schema JSON storico",
        "`library`, `methods`, `exercises`, `level`, `name`, `description`, `parameters`,",
        "`fields`, `source`, `generator.language`, `generator.entry_point`,",
        "`generator.code`, `generator.dependencies`, `methods.language`,",
        "`methods.dependencies` e `methods.code`.",
        "",
        "## Metodi condivisi",
        "Nel formato VLB i metodi interni sono definiti una volta per libreria; i",
        "metodi esterni sono risolti dai moduli condivisi. Nelle librerie JSON schema",
        "1.1, `methods.code` viene eseguito una sola volta per caricamento.",
        "",
        "## Generatori",
        "Il codice è compilato in memoria, senza `eval` e senza scrivere file. Gli",
        "import sono limitati ai moduli consentiti. Ogni generatore è richiamabile",
        "senza argomenti e restituisce `[testo_esercizio, svolgimento, risultato]`.",
        "",
    ]
    sorgenti = [
        "metodi/calcoli.py",
        "metodi/svolgimento.py",
        "metodi/generazione.py",
        "metodi/visualizzazione.py",
        "Motore/nodi.py",
        "Motore/mathml.py",
        "Motore/equazioni.py",
        "Frazioni/risolutori.py",
        "Configurazione/librerie_vlib.py",
        "Configurazione/librerie_json.py",
    ]
    for relativo in sorgenti:
        percorso = radice / relativo
        if percorso.is_file():
            testo = percorso.read_text(encoding="utf-8")
            parti.append(f"## Sorgente: {relativo}\n```python\n{testo[:16000]}\n```")
    if librerie:
        parti.append("\n## Librerie effettivamente caricate")
        for lib in librerie:
            parti.append(f"- {lib.materia}/{lib.nome}: {lib.percorso}")
    return "\n".join(parti)


ESECUTORE = EsecutoreGeneratori()


def carica_libreria(
    materia: str,
    percorso: Path,
    gestore: Any,
    radici: tuple[Path, ...],
) -> InfoLibreria:
    """Costruisce un'InfoLibreria partendo da un JSON validato."""
    dati = carica_dati(percorso)
    esercizi = valida_libreria(dati, percorso, radici)
    nome_lib = percorso.stem
    info_lib = InfoLibreria(nome=nome_lib, materia=materia, percorso=percorso)

    raggruppati: dict[str, list[tuple[str, dict[str, Any]]]] = {}
    for esercizio in esercizi:
        livello = str(esercizio["level"]).lower()
        raggruppati.setdefault(livello, []).append((esercizio["id"], esercizio))

    for livello in sorted(raggruppati, key=chiave_livello):
        etichetta = etichetta_livello(livello)
        lista: list[InfoEsercizio] = []
        for _, esercizio in sorted(
            raggruppati[livello],
            key=lambda coppia: int(re.search(r"es(\d+)$", coppia[0]).group(1)),
        ):
            id_es = str(esercizio["id"]).rsplit(".", 1)[-1]
            numero = int(re.search(r"es(\d+)$", id_es).group(1))
            generatore = esercizio["generator"]
            descrizione = gestore.ottieni_descrizione(
                nome_lib,
                livello,
                id_es,
                str(esercizio["description"]),
            )
            nome_breve = str(esercizio.get("name") or "").strip()
            if not nome_breve:
                nome_breve = descrizione.split(".", 1)[0].strip() or id_es.upper()
            lista.append(
                InfoEsercizio(
                    id_esercizio=id_es,
                    numero=numero,
                    livello=livello,
                    etichetta_livello=etichetta,
                    funzione=ESECUTORE.funzione(
                        percorso, generatore, dati, id_es, nome_breve
                    ),
                    materia=materia,
                    libreria=nome_lib,
                    percorso_file=percorso,
                    descrizione=descrizione,
                    nome=nome_breve,
                )
            )
        info_lib.livelli[etichetta] = lista
    return info_lib
