"""Unisce in un unico PDF i tre collaudi corretti di ``verifichissimo_v8``.

Origine: gli HTML rigenerati con seed 20261128 presenti in ``Output``.
Metodo: stampa di ciascun HTML con il browser in headless, unione con pypdf e
segnalibri alle pagine iniziali dei tre documenti. Il PDF unito è salvato fuori
da ``Output`` per non essere confuso con i prodotti della Testa libreria.
"""

from __future__ import annotations

from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.paths import OUTPUT, TEMP_DIR  # noqa: E402
from Impaginazione.generatore_pdf import _trova_eseguibile_browser  # noqa: E402
from pypdf import PdfReader, PdfWriter  # noqa: E402

DOCUMENTI = (
    ("matematica", "Collaudo matematica V8 — seed 20261128"),
    ("interi", "Collaudo interi V8 — 25 famiglie — seed 20261128"),
    ("frazioni", "Collaudo frazioni V8 — 25 famiglie — seed 20261128"),
)
DESTINAZIONE = ROOT / "Output_unificato_v8.pdf"


def stampa(html: Path, pdf: Path, browser: str) -> int:
    processo = subprocess.run(
        [browser, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
         "--virtual-time-budget=15000", f"--print-to-pdf={pdf}",
         html.resolve().as_uri()],
        capture_output=True, text=True, timeout=600,
    )
    if processo.returncode != 0:
        raise SystemExit(f"Stampa PDF fallita per {html.name}: {processo.stderr[-400:]}")
    dati = pdf.read_bytes()
    if not dati.startswith(b"%PDF-") or len(dati) < 5000:
        raise SystemExit(f"PDF non valido: {pdf}")
    lettore = PdfReader(str(pdf))
    pagine = len(lettore.pages)
    if pagine < 1:
        raise SystemExit(f"PDF senza pagine: {pdf}")
    return pagine


def main() -> int:
    browser = _trova_eseguibile_browser()
    if not browser:
        raise SystemExit("Browser per la stampa PDF non disponibile")
    TEMP_DIR.mkdir(parents=True, exist_ok=True)
    unione = PdfWriter()
    inizi: list[tuple[str, int]] = []
    for nome, etichetta in DOCUMENTI:
        sorgente = OUTPUT / f"test_collaudo_v8_{nome}.html"
        if not sorgente.is_file():
            raise SystemExit(f"HTML sorgente mancante: {sorgente}")
        temporaneo = TEMP_DIR / f"unifica_{nome}.pdf"
        pagine = stampa(sorgente, temporaneo, browser)
        inizi.append((etichetta, len(unione.pages) + 1))
        unione.append(str(temporaneo), outline_item=etichetta, import_outline=False)
        print(f"PDF_PARZIALE: {nome} pagine={pagine} inizio={inizi[-1][1]}")
        temporaneo.unlink(missing_ok=True)
    unione.add_metadata({
        "/Title": "Verifichissimo V8 — collaudi corretti (seed 20261128)",
        "/Subject": "Matematica, interi, frazioni — revisione istruzioni",
    })
    with DESTINAZIONE.open("wb") as gestore:
        unione.write(gestore)

    verifica = PdfReader(str(DESTINAZIONE))
    segnalibri = verifica.outline
    if len(segnalibri) != len(DOCUMENTI):
        raise SystemExit(f"Segnalibri attesi {len(DOCUMENTI)}, ottenuti {len(segnalibri)}")
    for (etichetta, atteso), segnalibro in zip(inizi, segnalibri):
        ottenuto = verifica.get_destination_page_number(segnalibro) + 1
        if str(segnalibro.title) != etichetta or ottenuto != atteso:
            raise SystemExit(
                f"Segnalibro errato: {segnalibro.title} a pagina {ottenuto}, atteso {etichetta} a {atteso}"
            )
    print(f"PAGINE_UNITE: {len(verifica.pages)}")
    print("SEGNALIBRI: " + ", ".join(
        f"{s.title}@p{verifica.get_destination_page_number(s) + 1}"
        for s in segnalibri
    ))

    # Gate di accettazione sul testo effettivamente stampato: le correzioni
    # devono valere nel PDF, non solo nel sorgente HTML.
    testo_pdf = "\n".join((pagina.extract_text() or "") for pagina in verifica.pages)
    interni = re.findall(r"(?:Motore|Frazioni|metodi)\.[A-Za-z_][A-Za-z0-9_.]*", testo_pdf)
    if interni:
        raise SystemExit(f"Nomi interni visibili nel PDF: {sorted(set(interni))[:5]}")
    duplicati = re.search(r"(?<!\d)(\d+)\.\s*\1\.", testo_pdf)
    if duplicati:
        raise SystemExit(f"Numerazione duplicata nel PDF: {duplicati.group(0)!r}")
    if "*" in testo_pdf:
        raise SystemExit("Asterisco visibile nel PDF")

    print(f"PDF_UNIFICATO_OK: {DESTINAZIONE} ({DESTINAZIONE.stat().st_size} byte)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
