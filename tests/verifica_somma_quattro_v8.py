"""Collaudo indipendente della somma di quattro frazioni della famiglia 8.

Il riferimento è costruito solo con tuple di ``fractions.Fraction``: non usa
``somma_frazioni``, ``mcm``, ``scomponi`` o qualsiasi altra procedura di
produzione del progetto. Il confronto principale è un'identità polinomiale
esatta ottenuta per prodotto incrociato; la verifica in x=1 è solo un controllo
aggiuntivo.

Eseguire con::
    .venv\\Scripts\\python.exe -B tests\\verifica_somma_quattro_v8.py
"""

from __future__ import annotations

import json
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.append(str(ROOT / "metodi"))

import metodi.collaudo_v8_famiglie as CF  # noqa: E402
import metodi.metodi as M  # noqa: E402

RISULTATI: list[dict] = []
ERRORI: list[str] = []

F = Fraction

# Coefficienti in ordine crescente di grado, come restituiti da ``metodi._coeff_fraction``.
NUMERATORI = (
    (F(-2), F(3)),   # 3x-2
    (F(-9), F(4)),   # 4x-9
    (F(1), F(-8)),   # -(8x-1)
    (F(-2), F(-9)),  # -9x-2
)
DENOMINATORI_PER_ADDENDO = (
    ((F(36), F(9)),),            # 9x+36 = 9(x+4)
    ((F(4), F(1)), (F(4), F(1))),  # (x+4)²
    ((F(-4), F(1)),),            # x-4
    ((F(-2), F(1)),),            # x-2
)
FATTORE_X4 = (F(4), F(1))


def mul(a: tuple[Fraction, ...], b: tuple[Fraction, ...]) -> tuple[Fraction, ...]:
    """Prodotto polinomiale locale, indipendente da ``polix``."""
    out = [F(0)] * (len(a) + len(b) - 1)
    for i, ca in enumerate(a):
        for j, cb in enumerate(b):
            out[i + j] += ca * cb
    while len(out) > 1 and out[-1] == 0:
        out.pop()
    return tuple(out)


def add(a: tuple[Fraction, ...], b: tuple[Fraction, ...]) -> tuple[Fraction, ...]:
    out = [F(0)] * max(len(a), len(b))
    for i, valore in enumerate(a):
        out[i] += valore
    for i, valore in enumerate(b):
        out[i] += valore
    while len(out) > 1 and out[-1] == 0:
        out.pop()
    return tuple(out)


def div_esatto(a: tuple[Fraction, ...], b: tuple[Fraction, ...]) -> tuple[Fraction, ...] | None:
    """Divisione esatta locale; None se il resto non è nullo."""
    resto = list(a)
    quoziente = [F(0)] * max(1, len(a) - len(b) + 1)
    while any(resto) and len(resto) >= len(b):
        while resto and resto[-1] == 0:
            resto.pop()
        if len(resto) < len(b):
            break
        i = len(resto) - len(b)
        fattore = resto[-1] / b[-1]
        quoziente[i] = fattore
        for j, cb in enumerate(b):
            resto[i + j] -= fattore * cb
    return None if any(resto) else tuple(quoziente)


def val(a: tuple[Fraction, ...], x: Fraction) -> Fraction:
    risultato = F(0)
    for coeff in reversed(a):
        risultato = risultato * x + coeff
    return risultato


def uguali(n1: tuple[Fraction, ...], d1: tuple[Fraction, ...],
           n2: tuple[Fraction, ...], d2: tuple[Fraction, ...]) -> bool:
    """Equivalenza esatta per prodotto incrociato dei polinomi."""
    return mul(n1, d2) == mul(n2, d1)


def coeff(polix) -> tuple[Fraction, ...]:
    return tuple(F(c.segno * c.n, c.d) for c in polix.p)


def da_frazione(numeratore, denominatori) -> object:
    return M.FrazioneAlgebrica(
        M.polix([F(v) for v in numeratore]),
        [M.polix([F(v) for v in d]) for d in denominatori],
    )


def riferimento(indici: tuple[int, ...] = (0, 1, 2, 3),
                numeri: dict[int, tuple[Fraction, ...]] | None = None
                ) -> tuple[tuple[Fraction, ...], tuple[Fraction, ...]]:
    """Numeratore e denominatore comune calcolati senza il metodo sotto prova."""
    gruppi = [DENOMINATORI_PER_ADDENDO[i] for i in indici]
    tutti = [d for gruppo in gruppi for d in gruppo]
    comune: tuple[Fraction, ...] = (F(1),)
    for denominatore in tutti:
        comune = mul(comune, denominatore)

    numeratore: tuple[Fraction, ...] = (F(0),)
    for posizione, indice in enumerate(indici):
        numero = numeri[indice] if numeri and indice in numeri else NUMERATORI[indice]
        termine = numero
        for j, gruppo in enumerate(gruppi):
            if j == posizione:
                continue
            for denominatore in gruppo:
                termine = mul(termine, denominatore)
        numeratore = add(numeratore, termine)
    return numeratore, comune


def segna(nome: str, atteso: object, ottenuto: object, dettagli: str = "") -> None:
    ok = atteso == ottenuto
    RISULTATI.append({
        "nome": nome,
        "atteso": str(atteso),
        "ottenuto": str(ottenuto),
        "superato": ok,
        "dettagli": dettagli,
    })
    if not ok:
        ERRORI.append(f"{nome}: atteso {atteso}, ottenuto {ottenuto}")


def verifica_metodo() -> None:
    oggetti = [
        da_frazione(NUMERATORI[i], DENOMINATORI_PER_ADDENDO[i])
        for i in range(4)
    ]
    risultato = M.somma_frazioni(
        M.somma_frazioni(oggetti[0], oggetti[1], oggetti[2]),
        oggetti[3],
    )
    n_metodo = coeff(risultato.n)
    d_metodo = coeff(risultato.d)
    n_rif, d_rif = riferimento()

    segna("uguaglianza algebrica esatta — prodotto incrociato", True,
          uguali(n_metodo, d_metodo, n_rif, d_rif),
          f"n={n_metodo}, d={d_metodo}, riferimento n={n_rif}, d={d_rif}")

    n_ridotto = div_esatto(n_rif, FATTORE_X4)
    d_ridotto = div_esatto(d_rif, FATTORE_X4)
    segna("divisione esatta del riferimento per (x+4)", True,
          n_ridotto is not None and d_ridotto is not None)
    segna("numeratore ridotto atteso", n_ridotto, n_metodo)
    segna("denominatore ridotto atteso", d_ridotto, d_metodo)

    segna("x=1 — metodo", F(592, 45), val(n_metodo, F(1)) / val(d_metodo, F(1)))
    segna("x=1 — riferimento", F(592, 45), val(n_rif, F(1)) / val(d_rif, F(1)))

    numeratore_errato = (F(152), F(4070), F(829), F(109), F(-150))
    segna("valore errato del vecchio rapporto non accettato", False,
          uguali(numeratore_errato, d_metodo, n_metodo, d_metodo))

    coefficienti_den = [coeff(f) for f in risultato.fattori_denominatore]
    segna("coefficiente 9 conservato nel denominatore comune", True,
          (F(9),) in coefficienti_den and d_metodo[-1] == F(9),
          f"fattori denominatorio={coefficienti_den}")

    radici = set(risultato.condizioni_esistenza())
    segna("condizioni di esistenza conservate", {F(-4), F(4), F(2)}, radici)

    verifica_addendi(n_metodo, d_metodo)


def verifica_addendi(n_metodo: tuple[Fraction, ...],
                     d_metodo: tuple[Fraction, ...]) -> None:
    """Ogni addendo, il segno del terzo e il segno del quarto numeratore contano."""
    n_pieno, d_pieno = riferimento()
    for indice in range(4):
        rimasti = tuple(j for j in range(4) if j != indice)
        n_parziale, d_parziale = riferimento(rimasti)
        segna(f"addendo {indice + 1} effettivamente utilizzato", False,
              uguali(n_pieno, d_pieno, n_parziale, d_parziale))

    segna("terzo addendo negativo — addendo positivo diverso", False,
          uguali(n_pieno, d_pieno,
                 *riferimento(numeri={2: (F(-1), F(8))})))
    segna("quarto numeratore negativo — segno opposto diverso", False,
          uguali(n_pieno, d_pieno,
                 *riferimento(numeri={3: (F(2), F(9))})))
    segna("terzo numeratore esatto", (F(1), F(-8)), NUMERATORI[2])
    segna("quarto numeratore esatto", (F(-2), F(-9)), NUMERATORI[3])
    segna("confronto finale con il metodo sugli addendi verificati", True,
          uguali(n_metodo, d_metodo, n_pieno, d_pieno))


def verifica_esposizione_collaudo() -> None:
    """Il collaudo deve mostrare il risultato reale e rilevare errori iniettati."""
    originale = M.somma_frazioni
    specifiche = [
        {"tipo": "lin", "radice": F(-4), "coeff": F(9)},
        {"tipo": "square", "radice": F(-4)},
        {"tipo": "lin", "radice": F(4)},
        {"tipo": "lin", "radice": F(2)},
    ]

    catturate: list[object] = []

    def cattura(*args):
        risultato = originale(*args)
        catturate.append(risultato)
        return risultato

    M.somma_frazioni = cattura
    try:
        espressione, risultato_testo, _ = CF._costruisci_frazioni("interi", specifiche)
    finally:
        M.somma_frazioni = originale
    segna("risultato esposto uguale al metodo reale", True,
          bool(catturate) and risultato_testo == CF._risultato_da_metodo(catturate[-1]),
          f"espressione: {espressione}; risultato esposto: {risultato_testo}")

    def somma_errata(*args):
        risultato = originale(*args)
        return M.FrazioneAlgebrica(risultato.n * 0,
                                   risultato.fattori_denominatore)

    M.somma_frazioni = somma_errata
    rilevata = False
    try:
        CF._costruisci_frazioni("interi", specifiche)
    except AssertionError:
        rilevata = True
    finally:
        M.somma_frazioni = originale
    segna("errore iniettato rilevato dal collaudo", True, rilevata)


def main() -> int:
    RISULTATI.clear()
    ERRORI.clear()
    verifica_metodo()
    verifica_esposizione_collaudo()

    dati = {
        "esito": "OK" if not ERRORI else "FALLITO",
        "controlli": len(RISULTATI),
        "errori": ERRORI,
        "risultati": RISULTATI,
        "metodo": "prodotto incrociato esatto; riferimento con Fraction locali",
    }
    percorso_json = ROOT / "tests" / "risultati" / "verifica_somma_quattro_v8.json"
    percorso_json.parent.mkdir(parents=True, exist_ok=True)
    percorso_json.write_text(json.dumps(dati, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"VERIFICA_SOMMA_QUATTRO_V8: {dati['esito']} "
          f"({len(RISULTATI)} controlli, {len(ERRORI)} errori)")
    for errore in ERRORI:
        print("ERRORE:", errore)
    return 0 if not ERRORI else 1


if __name__ == "__main__":
    raise SystemExit(main())
