"""Riesegue il collaudo V8 dopo la separazione delle librerie.

Passaggi: costruisce le due librerie di collaudo (sola matematica e sola
fisica), verifica che siano riconosciute separatamente, esegue la funzione
reale ``Testa libreria`` con due seed per ciascuna libreria, controlla che
ogni HTML contenga solo la disciplina attesa e prepara il materiale per la
revisione matematica indipendente.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PY = ROOT / ".venv" / "Scripts" / "python.exe"
RISULTATI = ROOT / "tests" / "risultati"
OUTPUT = ROOT / "Output"

LIB_MAT = "collaudo_v8_matematica"
LIB_FIS = "collaudo_v8_fisica"
SESSIONI = (("20261128", "01"), ("88117", "02"))


def esegui(script: str, *argomenti: str) -> None:
    comando = [str(PY), str(ROOT / "tests" / script), *argomenti]
    subprocess.run(comando, cwd=ROOT, check=True)


def controlla_librerie() -> None:
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    # Come nella GUI e in 'Testa libreria': inizializza il pacchetto 'metodi'
    # prima che V2Services inserisca ROOT/metodi in sys.path.
    import metodi  # noqa: F401
    from services.services import V2Services

    servizi = V2Services()
    if servizi.avvisi:
        raise SystemExit(f"Avvisi nel caricamento librerie: {servizi.avvisi}")
    trovate = {lib.nome: lib for lib in servizi.gestore.librerie}
    if "collaudo_v8_unica" in trovate:
        raise SystemExit("La vecchia libreria mista è ancora caricata")

    attese = (
        (LIB_MAT, "Matematica", 8, "mat_"),
        (LIB_FIS, "Fisica", 15, "fis_"),
    )
    for nome, materia, numero, prefisso in attese:
        lib = trovate.get(nome)
        if lib is None or getattr(lib, "errore", None):
            raise SystemExit(f"Libreria {nome} non caricata: {getattr(lib, 'errore', None)}")
        if lib.materia != materia:
            raise SystemExit(f"{nome}: materia attesa {materia}, trovata {lib.materia}")
        esercizi = [es for livello in lib.livelli.values() for es in livello]
        if len(esercizi) != numero:
            raise SystemExit(f"{nome}: attesi {numero} esercizi, trovati {len(esercizi)}")
        estranei = [es.nome for es in esercizi if not es.nome.startswith(prefisso)]
        if estranei:
            raise SystemExit(f"{nome}: esercizi di disciplina sbagliata: {estranei}")
        print(f"LIBRERIA_OK: {nome} | {lib.materia} | {len(esercizi)} esercizi")


def esegui_sessioni() -> tuple[list[Path], list[Path]]:
    matematiche: list[Path] = []
    fisiche: list[Path] = []
    for seed, indice in SESSIONI:
        nome_mat = f"matematica_sessione_{indice}_seed_{seed}"
        nome_fis = f"fisica_sessione_{indice}_seed_{seed}"
        esegui(
            "esegui_testa_libreria_v8.py",
            "--libreria", LIB_MAT, "--quantita", "10",
            "--seed", seed, "--nome", nome_mat,
        )
        esegui(
            "esegui_testa_libreria_v8.py",
            "--libreria", LIB_FIS, "--quantita", "10",
            "--seed", seed, "--nome", nome_fis,
        )
        matematiche.append(RISULTATI / f"{nome_mat}.html")
        fisiche.append(RISULTATI / f"{nome_fis}.html")
    return matematiche, fisiche


def verifica_html(matematiche: list[Path], fisiche: list[Path]) -> None:
    out_mat = OUTPUT / f"test_{LIB_MAT}.html"
    out_fis = OUTPUT / f"test_{LIB_FIS}.html"
    for percorso in (out_mat, out_fis, *matematiche, *fisiche):
        if not percorso.is_file():
            raise SystemExit(f"HTML atteso non trovato: {percorso}")

    esegui(
        "verifica_indipendente_v8.py",
        str(out_mat), *[str(p) for p in matematiche],
        "--disciplina", "matematica",
        "--json", str(RISULTATI / "verifica_matematica.json"),
    )
    esegui(
        "verifica_indipendente_v8.py",
        str(out_fis), *[str(p) for p in fisiche],
        "--disciplina", "fisica",
        "--json", str(RISULTATI / "verifica_fisica.json"),
    )
    esegui(
        "verifica_indipendente_v8.py",
        str(out_mat), str(out_fis), *[str(p) for p in matematiche], *[str(p) for p in fisiche],
        "--json", str(RISULTATI / "verifica_automatica_tutti_html.json"),
    )


def verifica_notazione() -> None:
    """Vieta l'asterisco in ogni testo mostrato nei documenti V8 prodotti.

    I marcatori ``V8CASO`` sono dati macchina in ASCII e restano esclusi dallo
    scan: la regola vale per la rappresentazione visibile all'utente, in HTML
    e nel testo estratto dai PDF.
    """
    from pypdf import PdfReader

    documenti = sorted(OUTPUT.glob("*.html")) + sorted(OUTPUT.glob("*.pdf"))
    if not documenti:
        raise SystemExit("nessun documento V8 prodotto da controllare")
    residui: dict[str, int] = {}
    for percorso in documenti:
        if percorso.suffix == ".html":
            testo = re.sub(
                r"<!--.*?-->", "", percorso.read_text(encoding="utf-8"), flags=re.S
            )
        else:
            lettore = PdfReader(str(percorso))
            testo = "".join((pagina.extract_text() or "") for pagina in lettore.pages)
        conteggio = sum(testo.count(token) for token in ("*", "&#42;", "&ast;"))
        if conteggio:
            residui[percorso.name] = conteggio
    if residui:
        raise SystemExit(f"asterischi residui nei documenti V8: {residui}")
    print(f"NOTAZIONE_V8: OK ({len(documenti)} documenti HTML/PDF senza asterischi visibili)")


def prepara_revisione_matematica(matematiche: list[Path]) -> None:
    destinazione = RISULTATI / "revisione_matematica"
    destinazione.mkdir(parents=True, exist_ok=True)
    sorgenti = [OUTPUT / f"test_{LIB_MAT}.html", *matematiche]
    copiati = []
    for sorgente in sorgenti:
        copia = destinazione / sorgente.name
        shutil.copyfile(sorgente, copia)
        copiati.append(copia.name)

    manifest = {
        "libreria": LIB_MAT,
        "disciplina": "solo matematica",
        "html_prodotti_da": "Verifichissimo → Testa libreria",
        "generazioni_per_tipologia": 20,
        "tipologie": [f"mat_{lettera}" for lettera in "ABCDEFGH"],
        "contiene_esercizi_di_fisica": False,
        "file": copiati,
        "verifica_automatica": "../verifica_matematica.json",
    }
    (destinazione / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"MATERIALE_REVISIONE_MATEMATICA: {destinazione}")


def main() -> int:
    esegui("costuisci_libreria_v8.py")
    esegui("verifica_classificazione_v8.py")
    controlla_librerie()
    matematiche, fisiche = esegui_sessioni()
    verifica_html(matematiche, fisiche)
    prepara_revisione_matematica(matematiche)
    esegui("colaudo_famiglie_v8.py")
    esegui("colaudo_generatore_v8.py")
    esegui("verifica_studio_segni_v8.py")
    esegui("verifica_anteprima_v8.py")
    verifica_notazione()
    print("COLLAUDO_V8_SEPARATO: OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
