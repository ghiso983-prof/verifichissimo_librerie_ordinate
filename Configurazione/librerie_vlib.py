"""Parser, validazione ed esecuzione delle librerie nel formato VLB.

Il formato VLB (.vlib) organizza metadati, dati e codice Python in sezioni
esplicite. I blocchi ``CODICE`` sono copiati verbatim: il parser non modifica
indentazione, spazi o righe del codice eseguito.
"""

from __future__ import annotations

import ast
import codeop
import hashlib
import importlib
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from Configurazione.livelli_libreria import (
    chiave_livello,
    etichetta_livello,
    livello_valido,
)
from Configurazione.modelli import InfoEsercizio, InfoLibreria
from Configurazione.sicurezza_librerie import (
    builtins_limitati,
    modulo_consentito,
    percorso_consentito,
)

ESTENSIONE_VLIB = ".vlib"
VERSIONE_SUPPORTATA = 1

REGEX_IDENTIFICATIVO = re.compile(r"^[A-Za-z0-9_.-]+$")
REGEX_IDENTIFICATORE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
REGEX_MODULO = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*$")
REGEX_ESTERNO = re.compile(
    r"^([A-Za-z_][A-Za-z0-9_]*)\s+DA\s+([A-Za-z_][A-Za-z0-9_.]*)$"
)
REGEX_DA_IMPORTA = re.compile(r"^(\S+)\s+IMPORTA\s+(.+)$")


class ErroreLibreriaVlb(ValueError):
    """Sollevata quando un file .vlib non è una libreria valida."""


# ---------------------------------------------------------------------------
# Modello del formato
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class IstruzioneImport:
    modulo: str
    nomi: tuple[str, ...] = ()

    @property
    def codice(self) -> str:
        if self.nomi:
            return f"from {self.modulo} import {', '.join(self.nomi)}"
        return f"import {self.modulo}"


@dataclass(frozen=True)
class MetodoInterno:
    nome: str
    codice: str
    riga: int


@dataclass(frozen=True)
class MetodoEsterno:
    nome: str
    modulo: str
    riga: int


@dataclass
class EsercizioVlb:
    nome: str
    descrizione: str
    livello: str
    dati: dict[str, Any]
    codice: str
    riga: int


@dataclass
class LibreriaVlb:
    identificativo: str
    nome: str
    descrizione: str
    versione: int
    dipendenze: list[IstruzioneImport] = field(default_factory=list)
    metodi_interni: list[MetodoInterno] = field(default_factory=list)
    metodi_esterni: list[MetodoEsterno] = field(default_factory=list)
    esercizi: list[EsercizioVlb] = field(default_factory=list)
    percorso: Path = Path()
    impronta: str = ""


# ---------------------------------------------------------------------------
# Lettura del testo
# ---------------------------------------------------------------------------

def _comando(riga: str) -> tuple[str, str]:
    """Divide una riga strutturale in parola chiave e resto."""
    parti = riga.strip().split(None, 1)
    if not parti:
        return "", ""
    return parti[0], (parti[1].strip() if len(parti) > 1 else "")


def _testo(resto: str) -> str:
    """Interpreta un valore testuale, con virgolette doppie opzionali."""
    valore = resto.strip()
    if len(valore) >= 2 and valore.startswith('"') and valore.endswith('"'):
        try:
            convertito = ast.literal_eval(valore)
        except (ValueError, SyntaxError):
            return valore[1:-1]
        return convertito if isinstance(convertito, str) else str(convertito)
    return valore


def _valore_dato(resto: str) -> Any:
    """Interpreta un valore della sezione DATI come literal Python."""
    valore = resto.strip()
    if not valore:
        return ""
    if valore == "true":
        return True
    if valore == "false":
        return False
    try:
        return ast.literal_eval(valore)
    except (ValueError, SyntaxError):
        return valore


class _Lettore:
    def __init__(self, righe: list[str], percorso: Path) -> None:
        self.righe = righe
        self.percorso = percorso
        self.i = 0

    @property
    def numero(self) -> int:
        return self.i + 1

    def fine(self) -> bool:
        return self.i >= len(self.righe)

    def corrente(self) -> str:
        return self.righe[self.i]

    def avanza(self) -> None:
        self.i += 1

    def errore(self, messaggio: str, riga: int | None = None) -> None:
        numero = self.numero if riga is None else riga
        raise ErroreLibreriaVlb(f"{self.percorso.name}:{numero}: {messaggio}")

    def salta_rumore(self) -> None:
        """Salta righe vuote e commenti fuori dai blocchi di codice."""
        while not self.fine():
            testo = self.corrente().strip()
            if testo and not testo.startswith("#"):
                return
            self.avanza()

    def prossima(self, contesto: str) -> str:
        self.salta_rumore()
        if self.fine():
            self.errore(f"file terminato in modo inatteso: atteso {contesto}")
        return self.corrente()


def _leggi_codice(lettore: _Lettore) -> str:
    """Legge un blocco CODICE ... FINE CODICE senza alterarne il contenuto."""
    lettore.avanza()
    righe: list[str] = []
    while not lettore.fine():
        grezza = lettore.corrente()
        if not grezza[:1].isspace() and grezza.strip() == "FINE CODICE":
            lettore.avanza()
            return "\n".join(righe) + ("\n" if righe else "")
        righe.append(grezza)
        lettore.avanza()
    lettore.errore("blocco CODICE non chiuso da 'FINE CODICE' a colonna 0")
    return ""


def _valida_modulo(lettore: _Lettore, modulo: str, riga: int) -> None:
    if not REGEX_MODULO.fullmatch(modulo):
        lettore.errore(f"nome di modulo non valido: {modulo!r}", riga)
    if not modulo_consentito(modulo):
        lettore.errore(f"modulo non consentito: {modulo!r}", riga)


def _leggi_dipendenze(lettore: _Lettore) -> list[IstruzioneImport]:
    lettore.avanza()
    risultato: list[IstruzioneImport] = []
    while True:
        riga = lettore.prossima("'FINE DIPENDENZE'")
        if riga.strip() == "FINE DIPENDENZE":
            lettore.avanza()
            return risultato
        comando, resto = _comando(riga)
        numero = lettore.numero
        if comando == "IMPORTA":
            modulo = _testo(resto)
            _valida_modulo(lettore, modulo, numero)
            risultato.append(IstruzioneImport(modulo))
        elif comando == "DA":
            corrispondenza = REGEX_DA_IMPORTA.fullmatch(resto)
            if not corrispondenza:
                lettore.errore(
                    "sintassi attesa: 'DA <modulo> IMPORTA <nome>[, <nome>...]'",
                    numero,
                )
            modulo = corrispondenza.group(1)
            _valida_modulo(lettore, modulo, numero)
            nomi = tuple(parte.strip() for parte in corrispondenza.group(2).split(","))
            if not nomi or any(not REGEX_IDENTIFICATORE.fullmatch(n) for n in nomi):
                lettore.errore("elenco di nomi importati non valido", numero)
            risultato.append(IstruzioneImport(modulo, nomi))
        else:
            lettore.errore(f"istruzione non riconosciuta in DIPENDENZE: {riga.strip()!r}", numero)
        lettore.avanza()


def _leggi_metodi_interni(lettore: _Lettore) -> list[MetodoInterno]:
    lettore.avanza()
    risultato: list[MetodoInterno] = []
    while True:
        riga = lettore.prossima("'FINE METODI INTERNI'")
        if riga.strip() == "FINE METODI INTERNI":
            lettore.avanza()
            return risultato
        comando, resto = _comando(riga)
        numero = lettore.numero
        if comando != "METODO":
            lettore.errore(f"atteso 'METODO <nome>', trovato {riga.strip()!r}", numero)
        nome = _testo(resto)
        if not REGEX_IDENTIFICATORE.fullmatch(nome):
            lettore.errore(f"nome di metodo non valido: {nome!r}", numero)
        lettore.avanza()
        apertura = lettore.prossima("'CODICE'")
        comando_codice, resto_codice = _comando(apertura)
        if comando_codice != "CODICE" or resto_codice:
            lettore.errore("ogni METODO deve iniziare con un blocco 'CODICE'")
        codice = _leggi_codice(lettore)
        chiusura = lettore.prossima("'FINE METODO'")
        if chiusura.strip() != "FINE METODO":
            lettore.errore("atteso 'FINE METODO' dopo il blocco CODICE")
        lettore.avanza()
        risultato.append(MetodoInterno(nome, codice, numero))


def _leggi_metodi_esterni(lettore: _Lettore) -> list[MetodoEsterno]:
    lettore.avanza()
    risultato: list[MetodoEsterno] = []
    while True:
        riga = lettore.prossima("'FINE METODI ESTERNI'")
        if riga.strip() == "FINE METODI ESTERNI":
            lettore.avanza()
            return risultato
        comando, resto = _comando(riga)
        numero = lettore.numero
        if comando != "METODO":
            lettore.errore(f"atteso 'METODO <nome> DA <modulo>', trovato {riga.strip()!r}", numero)
        corrispondenza = REGEX_ESTERNO.fullmatch(resto)
        if not corrispondenza:
            lettore.errore("sintassi attesa: 'METODO <nome> DA <modulo>'", numero)
        nome, modulo = corrispondenza.group(1), corrispondenza.group(2)
        _valida_modulo(lettore, modulo, numero)
        risultato.append(MetodoEsterno(nome, modulo, numero))
        lettore.avanza()


def _valore_dato_multilinea(
    lettore: _Lettore, resto: str, numero: int
) -> Any:
    """Legge un valore DATI, proseguendo sulle righe se la sintassi è incompleta."""
    testo = resto.strip()
    while True:
        try:
            completo = codeop.compile_command(
                testo, str(lettore.percorso), "eval"
            )
        except SyntaxError as exc:
            messaggio = str(exc)
            if "incomplete input" in messaggio or "unexpected EOF" in messaggio:
                completo = None
            else:
                return _valore_dato(testo)
        if completo is not None:
            return _valore_dato(testo)
        lettore.avanza()
        if lettore.fine():
            lettore.errore("valore del dato incompleto", numero)
        riga = lettore.corrente()
        if riga.strip() == "FINE DATI":
            lettore.errore(
                "valore del dato incompleto prima di 'FINE DATI'", numero
            )
        testo += "\n" + riga


def _leggi_dati(lettore: _Lettore) -> dict[str, Any]:
    lettore.avanza()
    dati: dict[str, Any] = {}
    while True:
        riga = lettore.prossima("'FINE DATI'")
        if riga.strip() == "FINE DATI":
            lettore.avanza()
            return dati
        numero = lettore.numero
        if "=" not in riga:
            lettore.errore("ogni dato deve avere la forma '<chiave> = <valore>'", numero)
        chiave, resto = riga.split("=", 1)
        chiave = chiave.strip()
        if not REGEX_IDENTIFICATORE.fullmatch(chiave):
            lettore.errore(f"chiave di dato non valida: {chiave!r}", numero)
        if chiave in dati:
            lettore.errore(f"dato duplicato: {chiave!r}", numero)
        dati[chiave] = _valore_dato_multilinea(lettore, resto, numero)
        lettore.avanza()


def _leggi_esercizio(lettore: _Lettore, nome: str) -> EsercizioVlb:
    numero_esercizio = lettore.numero
    if not nome:
        lettore.errore("'ESERCIZIO' richiede un nome", numero_esercizio)
    lettore.avanza()
    descrizione = ""
    livello = ""
    dati: dict[str, Any] = {}
    sezione_dati_vista = False
    codice: str | None = None
    while True:
        riga = lettore.prossima("'FINE ESERCIZIO'")
        if riga.strip() == "FINE ESERCIZIO":
            lettore.avanza()
            break
        comando, resto = _comando(riga)
        numero = lettore.numero
        if comando == "DESCRIZIONE":
            if descrizione:
                lettore.errore("DESCRIZIONE duplicata nell'esercizio", numero)
            descrizione = _testo(resto)
            lettore.avanza()
        elif comando == "LIVELLO":
            if livello:
                lettore.errore("LIVELLO duplicato nell'esercizio", numero)
            livello = _testo(resto)
            lettore.avanza()
        elif comando == "DATI":
            if sezione_dati_vista:
                lettore.errore("sezione DATI duplicata nell'esercizio", numero)
            dati = _leggi_dati(lettore)
            sezione_dati_vista = True
        elif comando == "CODICE":
            if codice is not None:
                lettore.errore("blocco CODICE duplicato nell'esercizio", numero)
            codice = _leggi_codice(lettore)
        else:
            lettore.errore(f"istruzione non riconosciuta nell'esercizio: {riga.strip()!r}", numero)
    if not descrizione:
        lettore.errore(f"descrizione mancante per l'esercizio {nome!r}", numero_esercizio)
    if not livello:
        lettore.errore(f"livello mancante per l'esercizio {nome!r}", numero_esercizio)
    if codice is None:
        lettore.errore(f"blocco CODICE mancante per l'esercizio {nome!r}", numero_esercizio)
    return EsercizioVlb(nome, descrizione, livello, dati, codice, numero_esercizio)


# ---------------------------------------------------------------------------
# Analisi e validazione
# ---------------------------------------------------------------------------

def analizza_testo(testo: str, percorso: Path) -> LibreriaVlb:
    """Analizza il testo di una libreria VLB e ne valida la struttura."""
    lettore = _Lettore(testo.splitlines(), percorso)
    lettore.salta_rumore()
    if lettore.fine():
        lettore.errore("file vuoto")
    comando, resto = _comando(lettore.corrente())
    if comando != "LIBRERIA":
        lettore.errore("attesa intestazione 'LIBRERIA <identificativo>'")
    identificativo = _testo(resto)
    if not REGEX_IDENTIFICATIVO.fullmatch(identificativo):
        lettore.errore(f"identificativo di libreria non valido: {identificativo!r}")
    lettore.avanza()

    nome = ""
    descrizione = ""
    versione = VERSIONE_SUPPORTATA
    dipendenze: list[IstruzioneImport] = []
    metodi_interni: list[MetodoInterno] = []
    metodi_esterni: list[MetodoEsterno] = []
    esercizi: list[EsercizioVlb] = []

    while True:
        riga = lettore.prossima("'FINE LIBRERIA'")
        if riga.strip() == "FINE LIBRERIA":
            lettore.avanza()
            break
        comando, resto = _comando(riga)
        numero = lettore.numero
        if comando == "NOME":
            if nome:
                lettore.errore("NOME duplicato", numero)
            nome = _testo(resto)
            lettore.avanza()
        elif comando == "DESCRIZIONE":
            if descrizione:
                lettore.errore("DESCRIZIONE duplicata", numero)
            descrizione = _testo(resto)
            lettore.avanza()
        elif comando == "VERSIONE":
            try:
                versione = int(_testo(resto))
            except ValueError:
                lettore.errore(f"VERSIONE non numerica: {resto!r}", numero)
            lettore.avanza()
        elif comando == "DIPENDENZE" and not resto:
            dipendenze.extend(_leggi_dipendenze(lettore))
        elif comando == "METODI" and resto == "INTERNI":
            metodi_interni.extend(_leggi_metodi_interni(lettore))
        elif comando == "METODI" and resto == "ESTERNI":
            metodi_esterni.extend(_leggi_metodi_esterni(lettore))
        elif comando == "ESERCIZIO":
            esercizi.append(_leggi_esercizio(lettore, _testo(resto)))
        else:
            lettore.errore(f"istruzione non riconosciuta: {riga.strip()!r}", numero)

    lettore.salta_rumore()
    if not lettore.fine():
        lettore.errore("contenuto inatteso dopo 'FINE LIBRERIA'")

    libreria = LibreriaVlb(
        identificativo=identificativo,
        nome=nome,
        descrizione=descrizione,
        versione=versione,
        dipendenze=dipendenze,
        metodi_interni=metodi_interni,
        metodi_esterni=metodi_esterni,
        esercizi=esercizi,
        percorso=percorso,
        impronta=hashlib.sha256(testo.encode("utf-8")).hexdigest(),
    )
    valida_libreria(libreria)
    return libreria


def analizza_file(percorso: Path) -> LibreriaVlb:
    """Legge e analizza una libreria VLB da disco."""
    try:
        testo = percorso.read_text(encoding="utf-8-sig")
    except OSError as exc:
        raise ErroreLibreriaVlb(
            f"Impossibile leggere {percorso.name}: {exc}"
        ) from exc
    return analizza_testo(testo, percorso)


def _errore(libreria: LibreriaVlb, riga: int, messaggio: str) -> None:
    raise ErroreLibreriaVlb(f"{libreria.percorso.name}:{riga}: {messaggio}")


def _valida_metodo_interno(libreria: LibreriaVlb, metodo: MetodoInterno) -> None:
    try:
        albero = ast.parse(metodo.codice, filename=str(libreria.percorso))
    except SyntaxError as exc:
        _errore(libreria, metodo.riga, f"metodo {metodo.nome!r} non compilabile: {exc.msg}")
    definizioni = [
        nodo for nodo in albero.body if isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef))
    ]
    altri = [
        nodo for nodo in albero.body
        if not isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef))
    ]
    if len(definizioni) != 1 or altri:
        _errore(
            libreria,
            metodo.riga,
            f"il metodo {metodo.nome!r} deve contenere una sola definizione di funzione",
        )
    definizione = definizioni[0]
    if isinstance(definizione, ast.AsyncFunctionDef) or definizione.name != metodo.nome:
        _errore(
            libreria,
            metodo.riga,
            f"il metodo {metodo.nome!r} deve definire la funzione {metodo.nome!r}",
        )


def _valida_esercizio(libreria: LibreriaVlb, esercizio: EsercizioVlb) -> None:
    if not livello_valido(esercizio.livello):
        _errore(libreria, esercizio.riga, f"livello non valido: {esercizio.livello!r}")
    try:
        albero = ast.parse(esercizio.codice, filename=str(libreria.percorso))
    except SyntaxError as exc:
        _errore(
            libreria,
            esercizio.riga,
            f"codice dell'esercizio {esercizio.nome!r} non compilabile: {exc.msg}",
        )
    definizioni = [
        nodo for nodo in albero.body
        if isinstance(nodo, ast.FunctionDef) and nodo.name == "genera"
    ]
    altri = [
        nodo for nodo in albero.body
        if not (isinstance(nodo, ast.FunctionDef) and nodo.name == "genera")
    ]
    if len(definizioni) != 1 or altri:
        _errore(
            libreria,
            esercizio.riga,
            f"l'esercizio {esercizio.nome!r} deve contenere la sola funzione genera(dati)",
        )
    argomenti = definizioni[0].args
    posizionali = argomenti.posonlyargs + argomenti.args
    if len(posizionali) != 1 or argomenti.vararg or argomenti.kwarg:
        _errore(
            libreria,
            esercizio.riga,
            f"la funzione genera dell'esercizio {esercizio.nome!r} deve accettare un solo parametro",
        )


def valida_libreria(libreria: LibreriaVlb) -> None:
    """Valida metadati, unicità, livelli e compilabilità del codice."""
    if libreria.versione != VERSIONE_SUPPORTATA:
        raise ErroreLibreriaVlb(
            f"{libreria.percorso.name}: versione del formato non supportata "
            f"({libreria.versione!r}); attesa {VERSIONE_SUPPORTATA}."
        )
    if not libreria.nome.strip():
        raise ErroreLibreriaVlb(f"{libreria.percorso.name}: NOME mancante o vuoto.")
    if not libreria.descrizione.strip():
        raise ErroreLibreriaVlb(f"{libreria.percorso.name}: DESCRIZIONE mancante o vuota.")
    if not libreria.esercizi:
        raise ErroreLibreriaVlb(f"{libreria.percorso.name}: nessun ESERCIZIO definito.")

    nomi_interni: set[str] = set()
    for metodo in libreria.metodi_interni:
        if metodo.nome in nomi_interni:
            _errore(libreria, metodo.riga, f"metodo interno duplicato: {metodo.nome!r}")
        nomi_interni.add(metodo.nome)
        _valida_metodo_interno(libreria, metodo)

    nomi_esterni: set[str] = set()
    for metodo in libreria.metodi_esterni:
        if metodo.nome in nomi_esterni:
            _errore(libreria, metodo.riga, f"metodo esterno duplicato: {metodo.nome!r}")
        if metodo.nome in nomi_interni:
            _errore(
                libreria,
                metodo.riga,
                f"il metodo {metodo.nome!r} è dichiarato sia interno sia esterno",
            )
        nomi_esterni.add(metodo.nome)

    nomi_esercizi: set[str] = set()
    for esercizio in libreria.esercizi:
        chiave = esercizio.nome.strip().casefold()
        if not chiave:
            _errore(libreria, esercizio.riga, "nome di esercizio vuoto")
        if chiave in nomi_esercizi:
            _errore(libreria, esercizio.riga, f"esercizio duplicato: {esercizio.nome!r}")
        nomi_esercizi.add(chiave)
        _valida_esercizio(libreria, esercizio)


# ---------------------------------------------------------------------------
# Esecuzione
# ---------------------------------------------------------------------------

class EsecutoreLibrerieVlb:
    """Compila una volta i metodi di una libreria e risolve i generatori."""

    def __init__(self) -> None:
        self._namespace: dict[tuple[str, str], dict[str, Any]] = {}

    def ottieni_namespace(self, libreria: LibreriaVlb) -> dict[str, Any]:
        chiave = (str(libreria.percorso), libreria.impronta)
        if chiave in self._namespace:
            return self._namespace[chiave]
        namespace: dict[str, Any] = {
            "__name__": f"_libreria_vlib_{libreria.percorso.stem}",
            "__file__": str(libreria.percorso.with_suffix(".py")),
            "__builtins__": builtins_limitati(),
        }

        for dipendenza in libreria.dipendenze:
            try:
                compilato = compile(dipendenza.codice, str(libreria.percorso), "exec")
                exec(compilato, namespace)
            except Exception as exc:
                raise ErroreLibreriaVlb(
                    f"{libreria.percorso.name}: dipendenza {dipendenza.codice!r} "
                    f"non eseguibile: {type(exc).__name__}: {exc}"
                ) from exc

        for esterno in libreria.metodi_esterni:
            try:
                modulo = importlib.import_module(esterno.modulo)
            except Exception as exc:
                raise ErroreLibreriaVlb(
                    f"{libreria.percorso.name}: modulo esterno "
                    f"{esterno.modulo!r} non importabile: {type(exc).__name__}: {exc}"
                ) from exc
            oggetto = getattr(modulo, esterno.nome, None)
            if not callable(oggetto):
                raise ErroreLibreriaVlb(
                    f"{libreria.percorso.name}: metodo esterno "
                    f"{esterno.nome!r} assente o non richiamabile in {esterno.modulo!r}"
                )
            namespace[esterno.nome] = oggetto

        for metodo in libreria.metodi_interni:
            try:
                compilato = compile(metodo.codice, str(libreria.percorso), "exec")
                exec(compilato, namespace)
            except Exception as exc:
                raise ErroreLibreriaVlb(
                    f"{libreria.percorso.name}: errore nel metodo "
                    f"{metodo.nome!r}: {type(exc).__name__}: {exc}"
                ) from exc

        self._namespace[chiave] = namespace
        return namespace

    def funzione(
        self,
        libreria: LibreriaVlb,
        esercizio: EsercizioVlb,
    ) -> Callable[[], Any]:
        namespace = dict(self.ottieni_namespace(libreria))
        try:
            compilato = compile(esercizio.codice, str(libreria.percorso), "exec")
            exec(compilato, namespace)
        except Exception as exc:
            raise ErroreLibreriaVlb(
                f"{libreria.percorso.name}: errore nel generatore "
                f"{esercizio.nome!r}: {type(exc).__name__}: {exc}"
            ) from exc
        genera = namespace.get("genera")
        if not callable(genera):
            raise ErroreLibreriaVlb(
                f"{libreria.percorso.name}: il generatore {esercizio.nome!r} "
                "non definisce la funzione genera(dati)"
            )
        dati = dict(esercizio.dati)

        def genera_esercizio() -> Any:
            return genera(dati)

        genera_esercizio.__name__ = "genera"
        genera_esercizio.__doc__ = esercizio.descrizione
        return genera_esercizio


ESECUTORE_VLIB = EsecutoreLibrerieVlb()


def carica_libreria_vlib(
    materia: str,
    percorso: Path,
    gestore: Any,
    radici: tuple[Path, ...],
) -> InfoLibreria:
    """Costruisce un'InfoLibreria da una libreria VLB validata."""
    if not percorso_consentito(percorso, radici):
        raise ErroreLibreriaVlb(f"Libreria fuori dalle cartelle autorizzate: {percorso}")
    libreria = analizza_file(percorso)
    nome_lib = percorso.stem
    info_lib = InfoLibreria(nome=nome_lib, materia=materia, percorso=percorso)

    raggruppati: dict[str, list[EsercizioVlb]] = {}
    for esercizio in libreria.esercizi:
        raggruppati.setdefault(esercizio.livello.lower(), []).append(esercizio)

    for livello in sorted(raggruppati, key=chiave_livello):
        etichetta = etichetta_livello(livello)
        lista: list[InfoEsercizio] = []
        for indice, esercizio in enumerate(raggruppati[livello], start=1):
            id_es = f"es{indice}"
            descrizione = gestore.ottieni_descrizione(
                nome_lib,
                livello,
                id_es,
                esercizio.descrizione,
            )
            nome_breve = esercizio.nome.strip()
            if not nome_breve:
                nome_breve = descrizione.split(".", 1)[0].strip() or id_es.upper()
            lista.append(
                InfoEsercizio(
                    id_esercizio=id_es,
                    numero=indice,
                    livello=livello,
                    etichetta_livello=etichetta,
                    funzione=ESECUTORE_VLIB.funzione(libreria, esercizio),
                    materia=materia,
                    libreria=nome_lib,
                    percorso_file=percorso,
                    descrizione=descrizione,
                    nome=nome_breve,
                )
            )
        info_lib.livelli[etichetta] = lista
    return info_lib
