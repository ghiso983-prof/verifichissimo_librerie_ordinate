"""Collaudo completo delle librerie V8 «Interi» e «Frazioni».

Esegue 20 generazioni reali per ciascuna delle 25 famiglie in ciascuna
variante, per un totale di 1000 esercizi prodotti attraverso la funzione
reale ``Verifichissimo → Testa libreria``. Ogni caso è poi ricontrollato dal
verificatore indipendente, che non importa i generatori.
"""

from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PY = ROOT / ".venv" / "Scripts" / "python.exe"
RISULTATI = ROOT / "tests" / "risultati"
OUTPUT = ROOT / "Output"

LIBRERIE = (
    ("collaudo_v8_interi", "interi"),
    ("collaudo_v8_frazioni", "frazioni"),
)
SESSIONE = "20261128"
QUANTITA = 20


def esegui(script: str, *argomenti: str) -> str:
    comando = [str(PY), str(ROOT / "tests" / script), *argomenti]
    processo = subprocess.run(
        comando, cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
        errors="replace",
    )
    if processo.returncode != 0:
        raise SystemExit(
            f"{script} fallito:\n{processo.stdout[-2000:]}\n{processo.stderr[-2000:]}"
        )
    return processo.stdout


def controlla_librerie() -> None:
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    import metodi  # noqa: F401 - inizializza il pacchetto prima di V2Services
    from services.services import V2Services

    servizi = V2Services()
    if servizi.avvisi:
        raise SystemExit(f"Avvisi nel caricamento librerie: {servizi.avvisi}")
    trovate = {lib.nome: lib for lib in servizi.gestore.librerie}
    for nome, variante in LIBRERIE:
        lib = trovate.get(nome)
        if lib is None or getattr(lib, "errore", None):
            raise SystemExit(f"Libreria {nome} non caricata: {getattr(lib, 'errore', None)}")
        if lib.materia != "Matematica":
            raise SystemExit(f"{nome}: materia attesa Matematica, trovata {lib.materia}")
        esercizi = [es for livello in lib.livelli.values() for es in livello]
        if len(esercizi) != 25:
            raise SystemExit(f"{nome}: attesi 25 esercizi, trovati {len(esercizi)}")
        numeri = sorted(int(re.search(r"es(\d+)$", es.id_esercizio).group(1))
                        for es in esercizi)
        if numeri != list(range(1, 26)):
            raise SystemExit(f"{nome}: famiglie mancanti o duplicate: {numeri}")
        print(f"LIBRERIA_OK: {nome} | variante={variante} | 25 famiglie")


def esegui_sessioni() -> list[Path]:
    html: list[Path] = []
    for nome, variante in LIBRERIE:
        etichetta = f"famiglie_{variante}_seed_{SESSIONE}"
        esegui(
            "esegui_testa_libreria_v8.py",
            "--libreria", nome,
            "--quantita", str(QUANTITA),
            "--seed", SESSIONE,
            "--nome", etichetta,
        )
        copia = RISULTATI / f"{etichetta}.html"
        generato = OUTPUT / f"test_{nome}.html"
        if not copia.is_file() or not generato.is_file():
            raise SystemExit(f"HTML mancante per {nome}")
        html.append(copia)
    return html


def verifica_casi(html: list[Path]) -> dict:
    report_path = RISULTATI / "verifica_famiglie_v8.json"
    esegui(
        "verifica_indipendente_v8.py",
        *[str(p) for p in html],
        "--disciplina", "matematica",
        "--json", str(report_path),
    )
    report = json.loads(report_path.read_text(encoding="utf-8"))
    if report["errori"] or report["errori_documento"]:
        raise SystemExit(f"verifica indipendente fallita: {json.dumps(report['dettagli'][:10])}")
    for caso in ("positivo", "nullo", "negativo"):
        if report["delta_casi"].get(caso, 0) == 0:
            raise SystemExit(f"manca il caso Δ {caso} nei protocolli quadratici")
    if report["mcm_casi"].get("fattori_distinti", 0) == 0:
        raise SystemExit("manca un MCM con fattori algebrici distinti")

    # Ogni esercizio compare due volte nell'HTML (sezione esercizi e sezione
    # svolgimenti): deduplichiamo il marcatore per contare le generazioni reali.
    conteggi: Counter[tuple[str, str]] = Counter()
    marker = re.compile(r"<!--V8CASO\s+(.*?)-->", re.S)
    for percorso in html:
        testo = percorso.read_text(encoding="utf-8")
        # Il marcatore è nel testo dell'esercizio, che compare una volta nella
        # sezione esercizi e una seconda negli svolgimenti: contiamo solo la
        # prima sezione, dove ogni generazione compare esattamente una volta.
        sezione_esercizi = testo.split("<section class='sezione-soluzioni'>", 1)[0]
        for m in marker.finditer(sezione_esercizi):
            dati = json.loads(html_unescape(m.group(1)))
            conteggi[(dati["dati"]["variante"], dati["dati"]["famiglia"])] += 1
    attesi = {(v, f): QUANTITA for _, v in LIBRERIE for f in range(1, 26)}
    if dict(conteggi) != attesi:
        mancanti = {k: attesi.get(k, 0) for k in set(attesi) | set(conteggi)
                    if attesi.get(k, 0) != conteggi.get(k, 0)}
        raise SystemExit(f"conteggi per famiglia non corretti: {mancanti}")
    casi = sum(conteggi.values())
    if casi != 1000:
        raise SystemExit(f"generazioni reali attese 1000, trovate {casi}")
    report["casi_totali"] = casi
    print(f"CASI_VERIFICATI: {casi} (20 x 25 famiglie x 2 varianti)")
    return report


def html_unescape(valore: str) -> str:
    import html as modulo_html
    return modulo_html.unescape(valore.strip())


def controlla_mathml(html: list[Path]) -> int:
    """Controlla i vincoli MathML conservati nelle soluzioni generate."""
    math_re = re.compile(r"<math>.*?</math>", re.S)
    blocchi = 0
    for percorso in html:
        testo = percorso.read_text(encoding="utf-8")
        for blocco in math_re.findall(testo):
            blocchi += 1
            if "<span" in blocco:
                raise SystemExit(f"{percorso.name}: <span> dentro MathML")
            if "x²" in blocco or "x³" in blocco:
                raise SystemExit(f"{percorso.name}: esponente unicode dentro MathML")
            if "<mtext>" in blocco and "<msup>" not in blocco:
                # Le annotazioni di barratura vivono fuori dal MathML puro.
                continue
        # Le parentesi annidate sono legittime quando servono alla precedenza,
        # per esempio in (x-(-3-2x)). Segnaliamo solo la forma davvero
        # ridondante in cui un singolo numero o variabile è racchiuso due volte.
        for blocco in math_re.findall(testo):
            if re.search(r"\(\)<", blocco) or re.search(
                r"<mo>\(</mo><mo>\(</mo><m[ni]>", blocco
            ):
                raise SystemExit(f"{percorso.name}: parentesi doppie ridondanti in MathML")
    print(f"MATHML_OK: {blocchi} blocchi controllati")
    return blocchi


def controlla_svg(html: list[Path]) -> int:
    conteggio = 0
    for percorso in html:
        testo = percorso.read_text(encoding="utf-8")
        conteggio += len(re.findall(r"<svg\b", testo))
    if conteggio == 0:
        raise SystemExit("Nessuna tabella del segno SVG trovata")
    print(f"TABELLE_SEGNO_SVG: {conteggio}")
    return conteggio


def genera_pdf(html: list[Path]) -> None:
    from Impaginazione.generatore_pdf import _trova_eseguibile_browser

    browser = _trova_eseguibile_browser()
    if not browser:
        print("PDF: browser non disponibile, generazione saltata")
        return
    for percorso in html:
        destinazione = OUTPUT / f"{percorso.stem}.pdf"
        comando = [
            browser, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
            f"--print-to-pdf={destinazione}", percorso.resolve().as_uri(),
        ]
        processo = subprocess.run(
            comando, capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=240,
        )
        if processo.returncode != 0:
            raise SystemExit(f"PDF fallito per {percorso.name}: {processo.stderr[-300:]}")
        dati = destinazione.read_bytes()
        if not dati.startswith(b"%PDF-") or len(dati) < 10000:
            raise SystemExit(f"PDF non valido: {destinazione}")
        print(f"PDF_OK: {destinazione}")


def main() -> int:
    esegui("costuisci_librerie_famiglie_v8.py")
    esegui("verifica_metodi_pubblici_v8.py")
    esegui("verifica_classificazione_v8.py")
    controlla_librerie()
    html = esegui_sessioni()
    report = verifica_casi(html)
    controlla_mathml(html)
    controlla_svg(html)
    genera_pdf(html)

    riepilogo = {
        "seed": SESSIONE,
        "generazioni_per_famiglia_per_variante": QUANTITA,
        "famiglie": 25,
        "varianti": [v for _, v in LIBRERIE],
        "casi_totali": report["casi_totali"],
        "errori": report["errori"],
        "errori_documento": report["errori_documento"],
        "per_tipologia": report["per_tipologia"],
        "html": [str(p) for p in html],
    }
    (RISULTATI / "riepilogo_famiglie_v8.json").write_text(
        json.dumps(riepilogo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print("COLLAUDO_FAMIGLIE_V8: OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
