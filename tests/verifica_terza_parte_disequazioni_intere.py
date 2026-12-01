"""Collaudo permanente della terza parte: es6() sulle disequazioni intere.

Verifica la struttura richiesta, i limiti numerici, lo sviluppo, l'inversione
del verso, le soluzioni intere e distinte, la notazione didattica finale e la
non regressione di es5(). La firma di es7() è stata aggiornata dopo la quarta
parte, che ha corretto la sola riduzione della frazione finale. Il riferimento
matematico è ricostruito dal solo testo MathML generato, usando Fraction come
controllo indipendente.

Eseguibile con::

    python -B tests/verifica_terza_parte_disequazioni_intere.py
"""

from __future__ import annotations

import hashlib
import html
import json
import random
import re
import sys
import time
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))

from Configurazione.librerie_json import ESECUTORE  # noqa: E402

LIBRERIA = (
    ROOT
    / "Dati"
    / "Librerie"
    / "Matematica"
    / "Numeri casuali"
    / "disequazioni_primo.json"
)
RISULTATI = ROOT / "tests" / "risultati" / "verifica_terza_parte_disequazioni_intere.json"

CODICE_ORIGINALE_SHA = "128235b94bd5f1b7e7b40b857320106dac723bc38c1d3a27aab955e466642336"
CODICE_ES7_SHA = "6889c9af28b7a47ade5ab5fcc1ef381753956b79e0beb8ee31f20a30e9d79657"
FIRMA_ES5 = "cbfd64de5406736712ddba2888ca9ecec401ad96d0ffaa4b2c52808d6e9d1865"
FIRMA_ES7 = "43ed8a9735ac6d4e78413abb76fd80f0d5346b4d8c06b7cd16b0c04324c11d0e"

INVERSI = {"<": ">", ">": "<", "≤": "≥", "≥": "≤"}
ERRORI: list[str] = []
CONTROLLI = 0
GENERAZIONI = 200


def controlla(condizione: bool, messaggio: str) -> None:
    global CONTROLLI
    CONTROLLI += 1
    if not condizione:
        ERRORI.append(messaggio)


def plain_html(valore: object) -> str:
    testo = str(valore)

    def mfrac(match: re.Match[str]) -> str:
        return match.group(1).replace("</mrow><mrow>", "/")

    testo = re.sub(r"<mfrac>(.*?)</mfrac>", mfrac, testo, flags=re.S)
    testo = re.sub(r"<[^>]+>", "", testo)
    for entita, simbolo in (
        ("&minus;", "-"), ("&lt;", "<"), ("&gt;", ">"),
        ("&le;", "≤"), ("&ge;", "≥"), ("&plus;", "+"),
    ):
        testo = testo.replace(entita, simbolo)
    return html.unescape(testo)


def coeff_x(testo: str) -> int:
    testo = testo.strip()
    if testo in ("", "+"):
        return 1
    if testo == "-":
        return -1
    return int(testo)


def parse_esercizio(mathml: str) -> dict[str, object]:
    modello = (
        r"^(?P<a>[+-]?\d+)"
        r"\((?P<b>[+-]?\d*)x(?P<c>[+-]\d+)\)"
        r"(?P<op>[<>≤≥])"
        r"(?P<d>[+-]?\d+)"
        r"\((?P<e>[+-]?\d*)x(?P<f>[+-]\d+)\)$"
    )
    testo = plain_html(mathml).strip()
    trovato = re.fullmatch(modello, testo)
    if not trovato:
        raise ValueError(f"Struttura non conforme: {testo!r}")
    return {
        "a": int(trovato.group("a")),
        "b": coeff_x(trovato.group("b")),
        "c": int(trovato.group("c")),
        "op": trovato.group("op"),
        "d": int(trovato.group("d")),
        "e": coeff_x(trovato.group("e")),
        "f": int(trovato.group("f")),
        "testo": testo,
    }


def parse_lineare(lato: str) -> tuple[int, int]:
    trovato = re.fullmatch(r"(?P<b>[+-]?\d*)x(?P<c>[+-]?\d+)?", lato.strip())
    if not trovato:
        raise ValueError(f"Espressione lineare non conforme: {lato!r}")
    costante = int(trovato.group("c")) if trovato.group("c") is not None else 0
    return coeff_x(trovato.group("b")), costante


def parse_passaggi(blocco: str) -> dict[str, object]:
    righe = [r.strip() for r in blocco.split("<br>\n") if r.strip()]
    if len(righe) != 4:
        raise ValueError(f"Passaggi errati: {len(righe)}")
    righe = [plain_html(re.sub(r"^\d+\)\s*", "", r)) for r in righe]

    sin1, op1, des1 = re.fullmatch(
        r"(?P<sin>.+?)(?P<op>[<>≤≥])(?P<des>.+)", righe[0]
    ).groups()
    sin2, op2, des2 = re.fullmatch(
        r"(?P<sin>.+?)(?P<op>[<>≤≥])(?P<des>.+)", righe[1]
    ).groups()

    b1, c1 = parse_lineare(sin1)
    d1, f1 = parse_lineare(des1)
    k2, _ = parse_lineare(sin2)

    divisione = re.fullmatch(
        r"x(?P<op>[<>≤≥])(?P<n>-?\d+)/(?P<k>-?\d+)", righe[2]
    )
    finale = re.fullmatch(r"x(?P<op>[<>≤≥])(?P<s>-?\d+)", righe[3])
    if divisione is None or finale is None:
        raise ValueError("Divisione o soluzione finale non conforme")

    return {
        "righe": righe,
        "sviluppo": (b1, c1, op1, d1, f1),
        "riduzione": (k2, op2, int(des2.strip())),
        "divisione": (
            divisione.group("op"),
            int(divisione.group("n")),
            int(divisione.group("k")),
        ),
        "finale": (finale.group("op"), int(finale.group("s"))),
    }


def verifica_esercizio(esercizio: dict[str, object], blocco: str, seed: int) -> dict[str, object]:
    a, b, c = esercizio["a"], esercizio["b"], esercizio["c"]
    d, e, f = esercizio["d"], esercizio["e"], esercizio["f"]
    op = esercizio["op"]

    controlla(a != 0 and d != 0, f"seed {seed}: coefficiente esterno nullo")
    prodotti = (a * b, a * c, d * e, d * f)
    controlla(
        all(abs(v) <= 20 for v in prodotti),
        f"seed {seed}: prodotto oltre 20 → {prodotti}",
    )

    k = a * b - d * e
    n = d * f - a * c
    controlla(k != 0, f"seed {seed}: coefficiente finale nullo")
    controlla(abs(n) <= 40 and abs(k) <= 40,
              f"seed {seed}: n={n} o k={k} oltre 40")

    valore = Fraction(n, k)
    controlla(valore.denominator == 1, f"seed {seed}: soluzione non intera")
    soluzione = int(valore)
    op_finale = INVERSI[op] if k < 0 else op

    passaggi = parse_passaggi(blocco)
    controlla(
        passaggi["sviluppo"] == (a * b, a * c, op, d * e, d * f),
        f"seed {seed}: sviluppo errato",
    )
    controlla(
        passaggi["riduzione"] == (k, op, n),
        f"seed {seed}: riduzione errata",
    )
    controlla(
        passaggi["divisione"] == (op_finale, n, k),
        f"seed {seed}: inversione del verso errata",
    )
    controlla(
        passaggi["finale"] == (op_finale, soluzione),
        f"seed {seed}: soluzione finale errata",
    )
    for riga in passaggi["righe"]:
        controlla(
            not any(t in riga for t in ("∞", ";", "[", "]", "(", ")", "∨", "∪")),
            f"seed {seed}: notazione vietata → {riga!r}",
        )

    return {
        "soluzione": soluzione,
        "operatore": op,
        "esterno_negativo": a < 0 or d < 0,
        "inversione": k < 0,
    }


def firma_comportamento(id_es: str, dati: dict[str, object]) -> str:
    voce = next(e for e in dati["exercises"] if e["id"].endswith("." + id_es))
    funzione = ESECUTORE.funzione(LIBRERIA, voce["generator"], id_es, id_es)
    firma = hashlib.sha256()
    for seed in range(1, 21):
        random.seed(seed)
        risultato = funzione()
        firma.update(
            json.dumps(risultato, ensure_ascii=False, sort_keys=True).encode("utf-8")
        )
    return firma.hexdigest()


def main() -> None:
    inizio = time.perf_counter()
    dati = json.loads(LIBRERIA.read_text(encoding="utf-8"))

    voce_es5 = next(e for e in dati["exercises"] if e["id"].endswith(".es5"))
    controlla(
        hashlib.sha256(voce_es5["generator"]["code"].encode("utf-8")).hexdigest()
        == CODICE_ORIGINALE_SHA,
        "es5: codice sorgente modificato",
    )
    voce_es7 = next(e for e in dati["exercises"] if e["id"].endswith(".es7"))
    controlla(
        hashlib.sha256(voce_es7["generator"]["code"].encode("utf-8")).hexdigest()
        == CODICE_ES7_SHA,
        "es7: codice sorgente non conforme alla quarta parte",
    )

    controlla(firma_comportamento("es5", dati) == FIRMA_ES5,
              "es5: comportamento modificato")
    controlla(firma_comportamento("es7", dati) == FIRMA_ES7,
              "es7: comportamento modificato")

    voce_es6 = next(e for e in dati["exercises"] if e["id"].endswith(".es6"))
    es6 = ESECUTORE.funzione(LIBRERIA, voce_es6["generator"], "es6", "es6")

    operatori: set[str] = set()
    soluzioni: set[int] = set()
    negativi = 0
    inversioni = 0

    for seed in range(1, GENERAZIONI + 1):
        random.seed(seed)
        try:
            testo, soluzione = es6()
            parti_testo = [p for p in str(testo).split("<br>\n") if p.strip()]
            righe_soluzione = [r for r in str(soluzione).split("<br>\n") if r.strip()]

            controlla(len(parti_testo) == 2,
                      f"seed {seed}: non sono state generate due disequazioni")

            for parte in parti_testo:
                math = re.findall(r"<math>.*?</math>", parte, flags=re.S)
                controlla(len(math) == 1, f"seed {seed}: più di un math per esercizio")
                if math:
                    controlla(math[0].count("<mo>(</mo>") == 2,
                              f"seed {seed}: non una parentesi per membro (sinistra)")
                    controlla(math[0].count("<mo>)</mo>") == 2,
                              f"seed {seed}: non una parentesi per membro (destra)")

            indici = [
                (i, riga[0])
                for i, riga in enumerate(righe_soluzione)
                if riga.startswith(("1) ", "2) "))
            ]
            controlla([x[1] for x in indici] == ["1", "2"],
                      f"seed {seed}: etichette 1)/2) errate")
            if [x[1] for x in indici] != ["1", "2"]:
                continue

            blocchi = []
            for posizione, (inizio_blocco, _) in enumerate(indici):
                fine = indici[posizione + 1][0] if posizione + 1 < len(indici) else len(righe_soluzione)
                blocchi.append("<br>\n".join(righe_soluzione[inizio_blocco:fine]))

            esercizi = [parse_esercizio(p) for p in parti_testo]
            risultati = [
                verifica_esercizio(e, blocco, seed)
                for e, blocco in zip(esercizi, blocchi)
            ]

            controlla(
                risultati[0]["soluzione"] != risultati[1]["soluzione"],
                f"seed {seed}: soluzioni non distinte",
            )

            for risultato in risultati:
                operatori.add(risultato["operatore"])
                soluzioni.add(risultato["soluzione"])
                negativi += int(risultato["esterno_negativo"])
                inversioni += int(risultato["inversione"])
        except Exception as exc:  # noqa: BLE001 - il test deve segnalare tutto
            ERRORI.append(f"seed {seed}: eccezione {exc}")

    durata = time.perf_counter() - inizio
    controlla(durata < 30, f"generazione troppo lenta: {durata:.2f}s")
    controlla(operatori == {"<", ">", "≤", "≥"},
              f"operatori incompleti: {sorted(operatori)}")
    controlla(negativi > 0, "non sono comparsi moltiplicatori esterni negativi")
    controlla(any(s > 0 for s in soluzioni), "mancano soluzioni positive")
    controlla(any(s < 0 for s in soluzioni), "mancano soluzioni negative")
    controlla(0 in soluzioni, "manca la soluzione nulla")

    RISULTATI.parent.mkdir(parents=True, exist_ok=True)
    RISULTATI.write_text(
        json.dumps({
            "esito": "OK" if not ERRORI else "FALLITO",
            "generazioni": GENERAZIONI,
            "controlli": CONTROLLI,
            "errori": ERRORI,
            "operatori": sorted(operatori),
            "soluzioni_distinte": len(soluzioni),
            "esterni_negativi": negativi,
            "inversioni": inversioni,
            "durata_secondi": round(durata, 3),
        }, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print(
        "VERIFICA_TERZA_PARTE_DISEQUAZIONI_INTERE: "
        + ("OK" if not ERRORI else "FALLITO")
        + f" ({GENERAZIONI} generazioni, {CONTROLLI} controlli, {len(ERRORI)} errori)"
    )
    if ERRORI:
        for errore in ERRORI[:10]:
            print(" -", errore)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
