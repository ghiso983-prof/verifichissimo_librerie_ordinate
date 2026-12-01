"""Collaudo approfondito del generatore ricorsivo (istruzioni.txt, PARTE A/C).

Esegue 10.000 generazioni per ciascuno dei tre algoritmi, verifica ogni
risultato con un valutatore indipendente basato su ``ast`` (non sulla funzione
che ha generato l'espressione), controlla la riproducibilità tramite seed e
produce un campione HTML/PDF per il controllo visivo del rendering.
"""

from __future__ import annotations

import ast
from collections import Counter
from fractions import Fraction
import json
from pathlib import Path
import random
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from Motore import mathml as mml  # noqa: E402
from Motore.espressioni import espressioni  # noqa: E402
from Motore.espressioni import _profondita, _profondita_testo  # noqa: E402
from Motore.nodi import Numero, Operazione, iter_nodi, profondita  # noqa: E402

RISULTATI = ROOT / "tests" / "risultati"
OUTPUT = ROOT / "Output"
CAMPIONI = 12
LIMITI = (5, 9, 20)
LIVELLI_TESTATI = (1, 2, 3, 4, 5, 6, 8)


# ---------------------------------------------------------------------------
# Valutatore indipendente: usa l'AST di Python, non il motore di Verifichissimo
# ---------------------------------------------------------------------------

def valuta_indipendente(testo: str) -> int:
    albero = ast.parse(testo.strip(), mode="eval")

    def valuta(nodo: ast.AST) -> int:
        if isinstance(nodo, ast.Expression):
            return valuta(nodo.body)
        if isinstance(nodo, ast.Constant) and isinstance(nodo.value, int):
            return nodo.value
        if isinstance(nodo, ast.UnaryOp) and isinstance(nodo.op, (ast.UAdd, ast.USub)):
            valore = valuta(nodo.operand)
            return valore if isinstance(nodo.op, ast.UAdd) else -valore
        if isinstance(nodo, ast.BinOp) and isinstance(nodo.op, (ast.Add, ast.Sub, ast.Mult)):
            sinistra, destra = valuta(nodo.left), valuta(nodo.right)
            if isinstance(nodo.op, ast.Add):
                return sinistra + destra
            if isinstance(nodo.op, ast.Sub):
                return sinistra - destra
            return sinistra * destra
        raise ValueError(f"nodo non ammesso: {type(nodo).__name__}")

    risultato = valuta(albero)
    if not isinstance(risultato, int):
        raise ValueError("il risultato non è intero")
    return risultato


def numeri_elementari(testo: str) -> list[int]:
    """Estrae gli operandi scritti, escludendo i segni che li precedono."""
    albero = ast.parse(testo.strip(), mode="eval")
    trovati: list[int] = []

    def visita(nodo: ast.AST) -> None:
        if isinstance(nodo, ast.Expression):
            visita(nodo.body)
        elif isinstance(nodo, ast.Constant) and isinstance(nodo.value, int):
            trovati.append(nodo.value)
        elif isinstance(nodo, ast.UnaryOp):
            visita(nodo.operand)
        elif isinstance(nodo, ast.BinOp):
            visita(nodo.left)
            visita(nodo.right)
        else:
            raise ValueError(f"nodo non ammesso: {type(nodo).__name__}")

    visita(albero)
    return trovati


def foglie_segno(testo: str) -> list[int]:
    """Termini di una somma algebrica, con il segno effettivo."""
    albero = ast.parse(testo.strip(), mode="eval")

    def termini(nodo: ast.AST) -> list[int]:
        if isinstance(nodo, ast.BinOp) and isinstance(nodo.op, (ast.Add, ast.Sub)):
            sinistra = termini(nodo.left)
            destra = termini(nodo.right)
            if isinstance(nodo.op, ast.Sub):
                destra = [-v for v in destra]
            return sinistra + destra
        if isinstance(nodo, ast.UnaryOp) and isinstance(nodo.op, ast.USub):
            return [valuta_indipendente(ast.unparse(nodo))]
        return [valuta_indipendente(ast.unparse(nodo))]

    return termini(albero.body)


def fattori(testo: str) -> list[int]:
    """Fattori di un prodotto, con il segno effettivo."""
    albero = ast.parse(testo.strip(), mode="eval")

    def scomponi(nodo: ast.AST) -> list[int]:
        if isinstance(nodo, ast.BinOp) and isinstance(nodo.op, ast.Mult):
            return scomponi(nodo.left) + scomponi(nodo.right)
        return [valuta_indipendente(ast.unparse(nodo))]

    return scomponi(albero.body)


def conta_fattori_unitari(testo: str) -> int:
    """Conta i fattori ±1 scritti esplicitamente nelle moltiplicazioni."""
    albero = ast.parse(testo.strip(), mode="eval")
    trovati = 0

    def visita(nodo: ast.AST) -> None:
        nonlocal trovati
        if isinstance(nodo, ast.BinOp) and isinstance(nodo.op, ast.Mult):
            for figlio in (nodo.left, nodo.right):
                valore = None
                if isinstance(figlio, ast.Constant) and isinstance(figlio.value, int):
                    valore = figlio.value
                elif isinstance(figlio, ast.UnaryOp):
                    try:
                        valore = valuta_indipendente(ast.unparse(figlio))
                    except Exception:
                        valore = None
                if valore in (1, -1):
                    trovati += 1
        for figlio in ast.iter_child_nodes(nodo):
            visita(figlio)

    visita(albero)
    return trovati


def controlla_testo(testo: str) -> None:
    if re.search(r"[+\-*/]{2}", testo.replace(" ", "").replace("*-", "*(-")):
        raise AssertionError(f"operatori consecutivi: {testo!r}")
    if testo.count("(") != testo.count(")"):
        raise AssertionError(f"parentesi sbilanciate: {testo!r}")
    if "[" in testo or "{" in testo:
        raise AssertionError(f"parentesi non tonde: {testo!r}")


def controlla_nodi(radice: object, limite: int, max_profondita: int,
                   max_nodi: int, obiettivo: int) -> None:
    nodi = list(iter_nodi(radice))
    if len(nodi) > max_nodi:
        raise AssertionError(f"troppi nodi: {len(nodi)}")
    for percorso, nodo in nodi:
        if (isinstance(nodo, Numero) and percorso != () and
                abs(int(nodo.valore)) > limite):
            raise AssertionError(f"operando fuori limite: {nodo.valore}")
        if profondita(percorso) > max_profondita:
            raise AssertionError("profondità oltre il limite")
        if isinstance(nodo, Operazione) and nodo.operatore not in ("+", "-", "*"):
            raise AssertionError(f"operatore non previsto: {nodo.operatore}")


def failure(seed: int, parametri: dict, livelli: list[str], atteso: int,
            ottenuto: object, errore: str) -> dict:
    return {
        "seed": seed, "parametri": parametri, "livelli": livelli,
        "atteso": atteso, "ottenuto": str(ottenuto), "errore": errore,
    }


def main() -> int:
    inizio = time.monotonic()
    falliti: list[dict] = []
    rng = random.Random(20261129)
    campioni: list[dict] = []
    variazioni_structure: Counter[str] = Counter()
    limiti_somme: Counter[int] = Counter()
    limiti_prodotti: Counter[int] = Counter()
    limiti_ricorsivi: Counter[int] = Counter()
    livelli_richiesti: Counter[int] = Counter()

    # ---- Algoritmo 1: somme ------------------------------------------------
    for indice in range(10_000):
        limite = rng.choice(LIMITI)
        limiti_somme[limite] += 1
        minimo = rng.choice((2, 2, 3, 4))
        massimo = min(8, minimo + rng.randint(0, 4))
        # Configurazioni non fattibili (|valore| > numero_termini * limite)
        # sono escluse dal collaudo: il generatore le segnala come impossibili.
        ampiezza = min(30, massimo * limite)
        obiettivo = rng.randint(-ampiezza, ampiezza)
        seed = rng.randrange(1 << 31)
        parametri = {
            "obiettivo": obiettivo, "limite": limite,
            "minimo_termini": minimo, "massimo_termini": massimo,
            "seed": seed,
        }
        try:
            espressione = espressioni.da_valore(obiettivo).genera_somma(
                minimo_termini=minimo, massimo_termini=massimo,
                limite=limite, seed=seed,
            )
            testo = espressione.testo_compatto()
            controlla_testo(testo)
            termini = foglie_segno(testo)
            if not minimo <= len(termini) <= massimo:
                raise AssertionError(f"numero di termini: {len(termini)}")
            if any(abs(v) > limite for v in termini):
                raise AssertionError("termine fuori limite")
            if sum(termini) != obiettivo:
                raise AssertionError("somma non esatta")
            if espressione.valore_esatto() != Fraction(obiettivo):
                raise AssertionError("valore del motore diverso dall'obiettivo")
            variazioni_structure["somme"] += 1
            if indice < CAMPIONI:
                campioni.append({
                    "algoritmo": "somma", "seed": seed, "parametri": parametri,
                    "testo": testo, "valore": valuta_indipendente(testo),
                })
        except Exception as exc:
            falliti.append(failure(seed, parametri, [espressione.testo_compatto()]
                                   if "espressione" in locals() else [],
                                   obiettivo, None, f"somma: {exc}"))
    print(f"SOMME: 10000 generazioni, errori={len(falliti)}")

    # ---- Algoritmo 2: prodotti ---------------------------------------------
    impossibili = 0
    unitari_prodotti = 0
    for indice in range(10_000):
        limite = rng.choice(LIMITI)
        limiti_prodotti[limite] += 1
        obiettivo = rng.choice((
            rng.randint(-30, 30), 0, 1, -1, 97, 101, 16, -16, 25, -25,
        ))
        minimo = rng.choice((1, 2, 2, 3))
        massimo = min(5, minimo + rng.randint(0, 3))
        seed = rng.randrange(1 << 31)
        parametri = {
            "obiettivo": obiettivo, "limite": limite,
            "minimo_fattori": minimo, "massimo_fattori": massimo,
            "seed": seed,
        }
        try:
            espressione = espressioni.da_valore(obiettivo).genera_prodotto(
                minimo_fattori=minimo, massimo_fattori=massimo,
                limite=limite, seed=seed,
            )
            if espressione is None:
                impossibili += 1
                continue
            testo = espressione.testo_compatto(simbolo_prodotto="*")
            controlla_testo(testo)
            elementi = fattori(testo)
            if len(elementi) != 2:
                raise AssertionError(f"numero di fattori: {len(elementi)} (attesi 2)")
            if any(abs(v) > limite for v in elementi):
                raise AssertionError("fattore fuori limite")
            prodotto = 1
            for valore in elementi:
                prodotto *= valore
            if prodotto != obiettivo:
                raise AssertionError("prodotto non esatto")
            if espressione.valore_esatto() != Fraction(obiettivo):
                raise AssertionError("valore del motore diverso dall'obiettivo")
            unitari_prodotti += conta_fattori_unitari(testo)
            variazioni_structure["prodotti"] += 1
            if indice < CAMPIONI:
                campioni.append({
                    "algoritmo": "prodotto", "seed": seed, "parametri": parametri,
                    "testo": testo, "valore": valuta_indipendente(testo),
                })
        except Exception as exc:
            falliti.append(failure(seed, parametri, [], obiettivo, None,
                                   f"prodotto: {exc}"))
    print(f"PRODOTTI: 10000 generazioni, impossibili={impossibili}, "
          f"errori={len(falliti)}")

    # ---- Generatore ricorsivo completo -------------------------------------
    ripetizioni = 0
    profondita_albero: Counter[int] = Counter()
    profondita_visiva: Counter[int] = Counter()
    tentativi_usati: Counter[int] = Counter()
    unitari_ricorsivi = 0
    for indice in range(10_000):
        limite = rng.choice(LIMITI)
        limiti_ricorsivi[limite] += 1
        obiettivo = rng.randint(-20, 20)
        livelli = rng.choice(LIVELLI_TESTATI)
        livelli_richiesti[livelli] += 1
        min_termini = rng.choice((2, 3))
        max_termini = min_termini + rng.randint(0, 3)
        min_fattori = rng.choice((1, 2))
        max_fattori = min_fattori + rng.randint(0, 2)
        probabilita = rng.choice((0.0, 0.25, 0.5, 0.75, 1.0))
        lascia = rng.choice((0.0, 0.1, 0.3, 0.5))
        seed = rng.randrange(1 << 31)
        max_profondita = max(10, 2 * livelli + 4)
        parametri = {
            "obiettivo": obiettivo, "limite": limite, "livelli": livelli,
            "minimo_termini": min_termini, "massimo_termini": max_termini,
            "minimo_fattori": min_fattori, "massimo_fattori": max_fattori,
            "probabilita_somma": probabilita, "lascia_non_sviluppati": lascia,
            "massimo_nodi": 160, "massimo_profondita": max_profondita, "seed": seed,
        }
        try:
            generazione = espressioni.da_valore(obiettivo).genera_livelli(
                livelli=livelli, limite=limite,
                minimo_termini=min_termini, massimo_termini=max_termini,
                minimo_fattori=min_fattori, massimo_fattori=max_fattori,
                probabilita_somma=probabilita, lascia_non_sviluppati=lascia,
                max_nodi=160, max_profondita=max_profondita, seed=seed,
            )
            sequenza = generazione.sequenza(simbolo_prodotto="*")
            if len(sequenza) != livelli + 1:
                raise AssertionError("numero di livelli non corretto")
            for indice_livello, testo_livello in enumerate(sequenza):
                controlla_testo(testo_livello)
                if valuta_indipendente(testo_livello) != obiettivo:
                    raise AssertionError(f"livello con valore errato: {testo_livello!r}")
                if indice_livello:
                    livello = generazione.livelli[indice_livello]
                    albero = _profondita(livello.espressione.radice)
                    visiva = _profondita_testo(testo_livello)
                    if albero < indice_livello or visiva < indice_livello:
                        raise AssertionError(
                            f"livello {indice_livello}: profondità albero={albero}, "
                            f"testo={visiva}")
            controlla_nodi(generazione.finale.radice, limite, max_profondita, 160, obiettivo)
            profondita_albero[_profondita(generazione.finale.radice)] += 1
            profondita_visiva[_profondita_testo(sequenza[-1])] += 1
            tentativi_usati[int(generazione.parametri.get("tentativi_usati", 1))] += 1
            unitari_ricorsivi += conta_fattori_unitari(sequenza[-1])
            variazioni_structure["generazioni"] += 1
            if indice < CAMPIONI:
                campioni.append({
                    "algoritmo": "ricorsivo", "seed": seed, "parametri": parametri,
                    "testo": sequenza[-1], "livelli": sequenza,
                    "valore": valuta_indipendente(sequenza[-1]),
                })
            # Riproducibilità: 1 caso su 20 viene rigenerato con gli stessi parametri.
            if indice % 20 == 0:
                ripetizione = espressioni.da_valore(obiettivo).genera_livelli(
                    livelli=livelli, limite=limite,
                    minimo_termini=min_termini, massimo_termini=max_termini,
                    minimo_fattori=min_fattori, massimo_fattori=max_fattori,
                    probabilita_somma=probabilita, lascia_non_sviluppati=lascia,
                    max_nodi=160, max_profondita=max_profondita, seed=seed,
                )
                if ripetizione.sequenza(simbolo_prodotto="*") != sequenza:
                    raise AssertionError("generazione non riproducibile")
                ripetizioni += 1
        except Exception as exc:
            falliti.append(failure(seed, parametri, locals().get("sequenza", []),
                                   obiettivo, None, f"ricorsivo: {exc}"))
    print(f"RICORSIVI: 10000 generazioni, riproducibilità={ripetizioni}, "
          f"errori={len(falliti)}")

    # ---- Controlli sulla struttura e sulla varietà -------------------------
    attese = {"somme": 10_000, "prodotti": 10_000 - impossibili,
              "generazioni": 10_000}
    if dict(variazioni_structure) != attese:
        print(json.dumps(falliti[:8], ensure_ascii=False, indent=2))
        raise SystemExit(f"generazioni incomplete: {dict(variazioni_structure)}")
    diverse = len({c["testo"] for c in campioni if c["algoritmo"] == "ricorsivo"})
    if diverse < CAMPIONI // 2:
        raise SystemExit(f"varietà insufficiente nei campioni: {diverse}")
    for richiesta in (4, 5, 6, 8):
        if not any(k >= richiesta for k in profondita_albero):
            raise SystemExit(f"profondità AST {richiesta} mai raggiunta")
        if not any(k >= richiesta for k in profondita_visiva):
            raise SystemExit(f"profondità visiva {richiesta} mai raggiunta")
    if unitari_ricorsivi:
        raise SystemExit(f"fattori unitari nei casi ricorsivi: {unitari_ricorsivi}")

    report = {
        "generazioni": 30_000,
        "somme": 10_000, "prodotti": 10_000, "ricorsivi": 10_000,
        "prodotti_impossibili": impossibili,
        "riproducibilita_verificate": ripetizioni,
        "limiti": list(LIMITI), "livelli": list(LIVELLI_TESTATI),
        "limiti_somme": {str(k): v for k, v in sorted(limiti_somme.items())},
        "limiti_prodotti": {str(k): v for k, v in sorted(limiti_prodotti.items())},
        "limiti_ricorsivi": {str(k): v for k, v in sorted(limiti_ricorsivi.items())},
        "livelli_richiesti": {str(k): v for k, v in sorted(livelli_richiesti.items())},
        "errori": len(falliti), "dettagli": falliti[:50],
        "profondita_albero": {str(k): v for k, v in sorted(profondita_albero.items())},
        "profondita_testo": {str(k): v for k, v in sorted(profondita_visiva.items())},
        "tentativi_usati": {str(k): v for k, v in sorted(tentativi_usati.items())},
        "fattori_unitari_prodotti": unitari_prodotti,
        "fattori_unitari_ricorsivi": unitari_ricorsivi,
        "campioni": campioni,
        "secondi": round(time.monotonic() - inizio, 2),
    }
    RISULTATI.mkdir(parents=True, exist_ok=True)
    (RISULTATI / "verifica_generatore_v8.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    genera_html(campioni)
    if falliti:
        print(json.dumps(falliti[:5], ensure_ascii=False, indent=2))
        raise SystemExit(f"COLLAUDO_GENERATORE_V8: FALLITO ({len(falliti)} errori)")
    print(f"COLLAUDO_GENERATORE_V8: OK "
          f"(30000 generazioni in {report['secondi']}s, 0 errori)")
    return 0


def genera_html(campioni: list[dict]) -> None:
    blocchi = []
    for campione in campioni:
        livelli = campione.get("livelli") or [campione["testo"]]
        parti = "".join(
            f"<div class='livello'><span class='etichetta'>Livello {i}</span>"
            f"<span class='matematica'>{mml.mathml(espressioni(part).radice)}</span>"
            f"<span class='ascii'>{espressioni(part).testo_compatto()}</span></div>"
            for i, part in enumerate(livelli)
        )
        blocchi.append(
            f"<section><h3>{campione['algoritmo']} — seed {campione['seed']}</h3>"
            f"<p class='parametri'>{json.dumps(campione['parametri'], ensure_ascii=False)}</p>"
            f"{parti}<p class='esito'>Valore verificato: {campione['valore']}</p></section>"
        )
    html = """<!doctype html><html lang="it"><head><meta charset="utf-8">
<title>Collaudo generatore ricorsivo V8</title><style>
body{font-family:Arial,sans-serif;margin:2cm;color:#111}
section{border-bottom:1px solid #bbb;padding:.4cm 0;break-inside:avoid}
h3{font-size:13pt;margin:.15cm 0}.parametri{font-size:9pt;color:#555;margin:.1cm 0}
.livello{display:flex;gap:.4cm;align-items:center;margin:.12cm 0}
.etichetta{font-size:9pt;min-width:2cm;color:#555}
.matematica{font-size:13pt;overflow-wrap:anywhere}
.ascii{font-family:monospace;font-size:10pt;color:#444;overflow-wrap:anywhere;min-width:0}
.esito{font-size:9pt;color:#185b1c;margin:.1cm 0 0 2.4cm}
</style></head><body><h1>Generatore ricorsivo di espressioni — V8</h1>
<p>Campioni tratti da 30.000 generazioni verificate con valutatore indipendente.</p>
""" + "\n".join(blocchi) + "\n</body></html>\n"
    percorso = OUTPUT / "test_collaudo_generatore_v8.html"
    percorso.write_text(html, encoding="utf-8")
    print(f"HTML_OK: {percorso}")
    genera_pdf(percorso)


def genera_pdf(html: Path) -> None:
    from Impaginazione.generatore_pdf import _trova_eseguibile_browser

    browser = _trova_eseguibile_browser()
    if not browser:
        print("PDF: browser non disponibile, generazione saltata")
        return
    destinazione = OUTPUT / "test_collaudo_generatore_v8.pdf"
    processo = subprocess.run(
        [browser, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
         f"--print-to-pdf={destinazione}", html.resolve().as_uri()],
        capture_output=True, text=True, timeout=180,
    )
    if processo.returncode != 0:
        raise SystemExit(f"PDF fallito: {processo.stderr[-300:]}")
    dati = destinazione.read_bytes()
    if not dati.startswith(b"%PDF-") or len(dati) < 5000:
        raise SystemExit(f"PDF non valido: {destinazione}")
    print(f"PDF_OK: {destinazione}")


if __name__ == "__main__":
    raise SystemExit(main())
