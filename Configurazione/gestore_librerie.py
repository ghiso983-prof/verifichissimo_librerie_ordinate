"""Caricamento, ispezione e gestione delle librerie di esercizi."""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Any

from Configurazione.livelli_libreria import chiave_livello, etichetta_livello
from Configurazione.modelli import InfoEsercizio, InfoLibreria

REGEX_ESERCIZIO = re.compile(r"^es(\d+)$")


class GestoreLibrerie:
    def __init__(self, cartella_base: Path | None = None) -> None:
        if cartella_base is None:
            self.cartella_base = Path(__file__).resolve().parent.parent
        else:
            self.cartella_base = cartella_base

        self.cartella_librerie = self.cartella_base / "Librerie Esercizi"
        self.file_descrizioni = self.cartella_base / "Configurazione" / "descrizioni.json"
        self.descrizioni_cache: dict[str, Any] = {}
        self.librerie: list[InfoLibreria] = []
        self.errori_caricamento: list[dict[str, str]] = []
        self.radici_librerie_extra: tuple[Path, ...] = ()

        self._assicura_sys_path()
        self.carica_descrizioni()
        self.scansiona_librerie()

    def _assicura_sys_path(self) -> None:
        """Assicura che la radice sia nel sys.path per importare il package metodi."""
        # La radice contiene il package ``metodi``. Aggiungere anche
        # ``<radice>/metodi`` farebbe importare ``metodi.py`` come modulo
        # top-level, saltando ``metodi/__init__.py`` e le API visualizzazione.
        percorsi = [str(self.cartella_base)]
        for p in percorsi:
            if p not in sys.path:
                sys.path.insert(0, p)

    def radici_librerie_consentite(self) -> tuple[Path, ...]:
        """Cartelle da cui è consentito caricare librerie JSON."""
        radici = [self.cartella_base / "Dati" / "Librerie"]
        radici.extend(self.radici_librerie_extra)
        return tuple(radici)

    @staticmethod
    def _percorsi_libreria(cartella: Path) -> list[Path]:
        """VLB, poi JSON, poi .py; lo stesso nome non produce duplicati."""
        candidati: list[Path] = []
        for schema in ("*.vlib", "*.json", "*.py"):
            candidati.extend(sorted(cartella.rglob(schema)))
        risultato: list[Path] = []
        visti: set[tuple[str, str]] = set()
        for percorso in candidati:
            if percorso.name.startswith("__") or "__pycache__" in percorso.parts:
                continue
            chiave = (str(percorso.parent), percorso.stem)
            if chiave in visti:
                continue
            visti.add(chiave)
            risultato.append(percorso)
        return risultato

    def carica_descrizioni(self) -> None:
        """Carica le descrizioni salvate dal file JSON."""
        if self.file_descrizioni.is_file():
            try:
                self.descrizioni_cache = json.loads(self.file_descrizioni.read_text(encoding="utf-8"))
            except Exception:
                self.descrizioni_cache = {}
        else:
            self.descrizioni_cache = {}

    def salva_descrizioni(self) -> None:
        """Salva il dizionario delle descrizioni su file JSON."""
        self.file_descrizioni.parent.mkdir(parents=True, exist_ok=True)
        self.file_descrizioni.write_text(
            json.dumps(self.descrizioni_cache, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def ottieni_descrizione(self, libreria: str, livello: str, id_es: str, docstring: str | None = None) -> str:
        """Restituisce la descrizione configurata o ricavata da docstring, altrimenti 'Descrizione non disponibile'."""
        lib_data = self.descrizioni_cache.get(libreria)
        if isinstance(lib_data, dict):
            liv_data = lib_data.get(livello)
            if isinstance(liv_data, dict) and id_es in liv_data:
                des = str(liv_data[id_es]).strip()
                if des:
                    return des
            # Prova anche senza livello (livello flat)
            if id_es in lib_data:
                des = str(lib_data[id_es]).strip()
                if des:
                    return des

        if docstring:
            prima_riga = docstring.strip().splitlines()[0].strip()
            if prima_riga:
                return prima_riga

        return "Descrizione non disponibile"

    def imposta_descrizione(self, libreria: str, livello: str, id_es: str, descrizione: str) -> None:
        """Aggiorna e salva la descrizione per un esercizio."""
        if libreria not in self.descrizioni_cache:
            self.descrizioni_cache[libreria] = {}
        if livello not in self.descrizioni_cache[libreria]:
            self.descrizioni_cache[libreria][livello] = {}
        self.descrizioni_cache[libreria][livello][id_es] = descrizione.strip()
        self.salva_descrizioni()

    def scansiona_librerie(self) -> list[InfoLibreria]:
        """Trova e carica tutte le librerie in Librerie Esercizi/Matematica e Fisica."""
        self._assicura_sys_path()
        self.librerie.clear()
        self.errori_caricamento.clear()

        cartelle_materie = [
            ("Matematica", self.cartella_librerie / "Matematica"),
            ("Fisica", self.cartella_librerie / "Fisica"),
        ]

        # Se la cartella con lo spazio non esiste ancora, fa fallback sulle cartelle storiche
        if not self.cartella_librerie.exists():
            cartelle_materie = [
                ("Matematica", self.cartella_base / "esercizi_mate"),
                ("Fisica", self.cartella_base / "esercizi_fisica"),
            ]

        for materia, cartella in cartelle_materie:
            if not cartella.is_dir():
                continue
            for file_libreria in self._percorsi_libreria(cartella):
                info = self._carica_singola_libreria(materia, file_libreria)
                self.librerie.append(info)

        return self.librerie

    def _carica_singola_libreria(self, materia: str, file_py: Path) -> InfoLibreria:
        """Carica una libreria JSON, oppure un modulo Python legacy, con gestione sicura degli errori."""
        nome_lib = file_py.stem
        info_lib = InfoLibreria(nome=nome_lib, materia=materia, percorso=file_py)

        if file_py.suffix.lower() == ".vlib":
            try:
                from Configurazione.librerie_vlib import carica_libreria_vlib

                return carica_libreria_vlib(
                    materia,
                    file_py,
                    self,
                    self.radici_librerie_consentite(),
                )
            except Exception as e:
                msg = f"Errore durante il caricamento VLB di {file_py.name}: {e}"
                info_lib.errore = msg
                self.errori_caricamento.append(
                    {"libreria": nome_lib, "file": str(file_py), "errore": str(e)}
                )
                return info_lib

        if file_py.suffix.lower() == ".json":
            try:
                from Configurazione.librerie_json import carica_libreria

                return carica_libreria(
                    materia,
                    file_py,
                    self,
                    self.radici_librerie_consentite(),
                )
            except Exception as e:
                msg = f"Errore durante il caricamento JSON di {file_py.name}: {e}"
                info_lib.errore = msg
                self.errori_caricamento.append(
                    {"libreria": nome_lib, "file": str(file_py), "errore": str(e)}
                )
                return info_lib

        try:
            modulo = self._importa_modulo_da_file(file_py)
        except Exception as e:
            msg = f"Errore durante l'importazione di {file_py.name}: {e}"
            info_lib.errore = msg
            self.errori_caricamento.append({"libreria": nome_lib, "file": str(file_py), "errore": str(e)})
            return info_lib

        # Ispezione livelli e metodi
        try:
            livelli_trovati: list[tuple[str, Any]] = []
            visti_classi: set[int] = set()

            for nome_attr, attr in vars(modulo).items():
                if re.fullmatch(r"livello(?:_?base|\d+)", nome_attr.lower()) and hasattr(attr, "__dict__"):
                    if id(attr) in visti_classi:
                        continue
                    visti_classi.add(id(attr))
                    livelli_trovati.append((nome_attr, attr))

            livelli_trovati.sort(key=lambda x: chiave_livello(x[0]))

            if livelli_trovati:
                for nome_liv, classe_liv in livelli_trovati:
                    etichetta = etichetta_livello(nome_liv)
                    esercizi_liv: list[InfoEsercizio] = []

                    for nome_fn, obj in vars(classe_liv).items():
                        m = REGEX_ESERCIZIO.fullmatch(nome_fn)
                        if m and callable(obj):
                            num = int(m.group(1))
                            doc = getattr(obj, "__doc__", None)
                            descrizione = self.ottieni_descrizione(nome_lib, nome_liv.lower(), nome_fn, doc)
                            es_info = InfoEsercizio(
                                id_esercizio=nome_fn,
                                numero=num,
                                livello=nome_liv.lower(),
                                etichetta_livello=etichetta,
                                funzione=obj,
                                materia=materia,
                                libreria=nome_lib,
                                percorso_file=file_py,
                                descrizione=descrizione,
                            )
                            esercizi_liv.append(es_info)

                    esercizi_liv.sort(key=lambda e: e.numero)
                    info_lib.livelli[etichetta] = esercizi_liv
            else:
                # Modulo piano senza classi di livello
                esercizi_flat: list[InfoEsercizio] = []
                for nome_fn, obj in vars(modulo).items():
                    m = REGEX_ESERCIZIO.fullmatch(nome_fn)
                    if m and callable(obj):
                        num = int(m.group(1))
                        doc = getattr(obj, "__doc__", None)
                        descrizione = self.ottieni_descrizione(nome_lib, "livello1", nome_fn, doc)
                        es_info = InfoEsercizio(
                            id_esercizio=nome_fn,
                            numero=num,
                            livello="livello1",
                            etichetta_livello="Livello 1",
                            funzione=obj,
                            materia=materia,
                            libreria=nome_lib,
                            percorso_file=file_py,
                            descrizione=descrizione,
                        )
                        esercizi_flat.append(es_info)

                esercizi_flat.sort(key=lambda e: e.numero)
                info_lib.livelli["Livello 1"] = esercizi_flat

        except Exception as e:
            msg = f"Errore durante l'ispezione delle funzioni in {file_py.name}: {e}"
            info_lib.errore = msg
            self.errori_caricamento.append({"libreria": nome_lib, "file": str(file_py), "errore": str(e)})

        return info_lib

    def _importa_modulo_da_file(self, percorso_file: Path) -> Any:
        nome_temp = f"_dyn_lib_{percorso_file.stem}_{abs(hash(str(percorso_file)))}"
        spec = importlib.util.spec_from_file_location(nome_temp, str(percorso_file))
        if spec is None or spec.loader is None:
            raise ImportError(f"Impossibile creare lo spec per {percorso_file}")
        modulo = importlib.util.module_from_spec(spec)
        sys.modules[nome_temp] = modulo
        try:
            spec.loader.exec_module(modulo)
        except Exception:
            sys.modules.pop(nome_temp, None)
            raise
        return modulo

    def cerca_esercizio(self, materia: str, libreria: str, livello: str, id_es: str) -> InfoEsercizio | None:
        """Trova un esercizio specifico in base ai parametri."""
        for lib in self.librerie:
            if lib.materia.lower() == materia.lower() and lib.nome.lower() == libreria.lower():
                for etichetta, esercizi in lib.livelli.items():
                    if etichetta.lower() == livello.lower() or etichetta_livello(livello).lower() == etichetta.lower():
                        for es in esercizi:
                            if es.id_esercizio.lower() == id_es.lower():
                                return es
        return None
