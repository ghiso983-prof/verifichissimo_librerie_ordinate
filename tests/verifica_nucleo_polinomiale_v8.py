"""Verifica indipendente del nucleo polinomiale V8 (MCD, MCM, scomposizione).

I risultati attesi sono costruiti con aritmetica di coefficienti locale, non
chiamando ``scomponi``, ``mcd`` o ``mcm``. Ogni polinomio restituito viene inoltre
controllato per divisibilità esatta e per equivalenza ``MCD·MCM ~ P·Q`` a meno
di un'unità razionale, secondo la convenzione documentata nel codice.

Eseguire con::
    .venv\\Scripts\\python.exe -B tests\\verifica_nucleo_polinomiale_v8.py
"""

from __future__ import annotations

import json
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.append(str(ROOT / "metodi"))

import Frazioni.polynomial as PF  # noqa: E402
from Frazioni.polynomial import (  # noqa: E402
    Polinomio, _divisori, mcd, mcm, mcm_strutturato, scomponi,
)
import metodi.collaudo_v8_famiglie as CF  # noqa: E402

RISULTATI: list[dict] = []
ERRORI: list[str] = []


def coeff(*valori: int | Fraction) -> tuple[Fraction, ...]:
    return tuple(Fraction(v) for v in valori)


def mul(a: tuple[Fraction, ...], b: tuple[Fraction, ...]) -> tuple[Fraction, ...]:
    """Prodotto polinomiale locale, indipendente da ``Polinomio.prodotto``."""
    out = [Fraction(0)] * (len(a) + len(b) - 1)
    for i, ca in enumerate(a):
        for j, cb in enumerate(b):
            out[i + j] += ca * cb
    while len(out) > 1 and out[-1] == 0:
        out.pop()
    return tuple(out)


def div_esatto(a: tuple[Fraction, ...], b: tuple[Fraction, ...]) -> tuple[Fraction, ...] | None:
    """Divisione esatta locale; None se il resto non è nullo."""
    resto = list(a)
    if all(v == 0 for v in b):
        return None
    quoziente = [Fraction(0)] * max(1, len(a) - len(b) + 1)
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


def proporzionali(a: tuple[Fraction, ...], b: tuple[Fraction, ...]) -> bool:
    """Equivalenza a meno di un'unità razionale non nulla."""
    if len(a) != len(b):
        return False
    indici = [i for i, v in enumerate(a) if v != 0]
    if not indici:
        return True
    i = indici[0]
    if b[i] == 0:
        return False
    rapporto = a[i] / b[i]
    return all(x == rapporto * y for x, y in zip(a, b))


def poly(specifica: tuple[Fraction, ...]) -> Polinomio:
    return Polinomio(specifica)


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


def verifica_caso(nome: str, a: tuple[Fraction, ...], b: tuple[Fraction, ...],
                  mcd_atteso: tuple[Fraction, ...], mcm_atteso: tuple[Fraction, ...]) -> None:
    ottenuto_mcd = tuple(mcd(poly(a), poly(b)).coefficienti)
    ottenuto_mcm = tuple(mcm([poly(a), poly(b)]).coefficienti)
    segna(f"{nome} — MCD", mcd_atteso, ottenuto_mcd)
    segna(f"{nome} — MCM", mcm_atteso, ottenuto_mcm)
    segna_ok = True
    if div_esatto(a, ottenuto_mcd) is None or div_esatto(b, ottenuto_mcd) is None:
        ERRORI.append(f"{nome}: il MCD non divide entrambi i polinomi")
        segna_ok = False
    if div_esatto(ottenuto_mcm, a) is None or div_esatto(ottenuto_mcm, b) is None:
        ERRORI.append(f"{nome}: il MCM non è multiplo di entrambi i polinomi")
        segna_ok = False
    if not proporzionali(mul(ottenuto_mcd, ottenuto_mcm), mul(a, b)):
        ERRORI.append(f"{nome}: MCD·MCM non equivalente a P·Q")
        segna_ok = False
    RISULTATI.append({
        "nome": f"{nome} — divisibilità e identità",
        "atteso": "MCD|P, MCD|Q, P|MCM, Q|MCM, MCD·MCM ~ P·Q",
        "ottenuto": "verificato" if segna_ok else "errore",
        "superato": segna_ok,
        "dettagli": "",
    })

    scomp = scomponi(poly(a))
    ricostruito: tuple[Fraction, ...] = coeff(scomp.coefficiente)
    for fattore, molteplicita in scomp.fattori:
        for _ in range(molteplicita):
            ricostruito = mul(ricostruito, tuple(fattore.coefficienti))
    segna(f"{nome} — ricostruzione di P", a, ricostruito,
          f"coefficiente esterno {scomp.coefficiente}")


def verifica_nulli() -> None:
    zero = coeff(0)
    p = coeff(3, 2)
    casi = (
        ("mcd(0,p)", tuple(mcd(poly(zero), poly(p)).coefficienti), p),
        ("mcd(p,0)", tuple(mcd(poly(p), poly(zero)).coefficienti), p),
        ("mcd(0,0)", tuple(mcd(poly(zero), poly(zero)).coefficienti), zero),
        ("mcm(0,p)", tuple(mcm([poly(zero), poly(p)]).coefficienti), zero),
        ("mcm(p,0)", tuple(mcm([poly(p), poly(zero)]).coefficienti), zero),
        ("mcm(0,0)", tuple(mcm([poly(zero), poly(zero)]).coefficienti), zero),
    )
    for nome, ottenuto, atteso in casi:
        segna(nome, atteso, ottenuto)


def verifica_divisori() -> None:
    casi: list[tuple[str, int, list[int]]] = [
        ("zero", 0, [1]),
        ("uno", 1, [1]),
        ("quadrato perfetto", 36, [1, 2, 3, 4, 6, 9, 12, 18, 36]),
        ("prima del quadrato", 35, [1, 5, 7, 35]),
        ("dopo il quadrato", 37, [1, 37]),
        ("primo grande", 1000003, [1, 1000003]),
    ]
    casi.append(("intero grande oltre la precisione float", 1000000007, [1, 1000000007]))
    for nome, numero, atteso_minimo in casi:
        ottenuto = _divisori(numero)
        tutti_esatti = all(numero % d == 0 for d in ottenuto)
        inclusi = all(d in ottenuto for d in atteso_minimo)
        segna(f"divisori — {nome}", True, tutti_esatti and inclusi,
              f"ottenuti {len(ottenuto)}, richiesti {atteso_minimo}")

    # La conversione floating point diventa inaffidabile molto prima che sia
    # possibile una ricerca per tentativi: si verifica direttamente isqrt.
    from math import isqrt  # noqa: PLC0415

    radice = 10**16 + 1
    grande = radice * radice
    segna("radice intera esatta — quadrato 10^16+1", True,
          isqrt(grande) == radice and int(grande**0.5) != radice,
          "isqrt esatto, float in errore")
    sorgente = (ROOT / "Frazioni" / "polynomial.py").read_text(encoding="utf-8")
    segna("ricerca divisori senza floating point", True,
          "** 0.5" not in sorgente, "nessuna radice floating point nel sorgente")


def verifica_mcm_strutturato() -> None:
    d1 = coeff(-12, 6)   # 6x-12
    d2 = coeff(12, 4)    # 4x+12
    struttura = mcm_strutturato([poly(d1), poly(d2)])
    segna("MCM strutturato 6x-12 / 4x+12 — coefficiente", Fraction(12), struttura.coefficiente)
    segna("MCM strutturato 6x-12 / 4x+12 — fattori",
          sorted((f.radici_razionali()[0], n) for f, n in struttura.fattori),
          sorted(((Fraction(-3), 1), (Fraction(2), 1))))
    moltiplicatore, fattori = struttura.moltiplicatore_per(poly(d1))
    ricostruito = mul(coeff(moltiplicatore), coeff(-12, 6))
    for fattore in fattori:
        ricostruito = mul(ricostruito, tuple(fattore.coefficienti))
    segna("moltiplicatore_per(6x-12)", tuple(struttura.a_polinomio().coefficienti), ricostruito)


def verifica_somma_coefficienti() -> None:
    """Caso deterministico con denominatori a coefficiente non unitario."""
    px = CF.M.polix
    prima = CF.M.FrazioneAlgebrica(px([Fraction(-2), Fraction(3)]),
                                   [px([Fraction(36), Fraction(9)])])
    seconda = CF.M.FrazioneAlgebrica(px([Fraction(-9), Fraction(4)]),
                                     [px([Fraction(-2), Fraction(1)])])
    somma = CF.M.somma_frazioni(prima, seconda)
    segna("somma_frazioni coefficienti non unitari — numeratore",
          coeff(-320, 55, 39), tuple(CF.M._coeff_fraction(somma.n)))
    segna("somma_frazioni coefficienti non unitari — denominatore",
          coeff(-72, 18, 9), tuple(CF.M._coeff_fraction(somma.d)))


def verifica_collaudo_somma() -> None:
    """Il test deve fallire se ``somma_frazioni`` restituisce un valore errato."""
    originale = CF.M.somma_frazioni

    def somma_errata(*args):
        corretta = originale(*args)
        return CF.M.FrazioneAlgebrica(corretta.n * 0, corretta.fattori_denominatore)

    specifiche = [
        {"tipo": "lin", "radice": Fraction(1)},
        {"tipo": "lin", "radice": Fraction(2)},
    ]
    CF.M.somma_frazioni = somma_errata
    sollevata = False
    try:
        CF._costruisci_frazioni("interi", specifiche)
    except AssertionError:
        sollevata = True
    finally:
        CF.M.somma_frazioni = originale
    segna("collaudo somma_frazioni — errore iniettato rilevato", True, sollevata)

    catturato: list[object] = []

    def somma_catturata(*args):
        risultato_reale = originale(*args)
        catturato.append(risultato_reale)
        return risultato_reale

    CF.M.somma_frazioni = somma_catturata
    try:
        espressione, risultato, _ = CF._costruisci_frazioni("interi", specifiche)
    finally:
        CF.M.somma_frazioni = originale
    segna("collaudo somma_frazioni — risultato del metodo utilizzato", True,
          bool(catturato) and risultato == CF._risultato_da_metodo(catturato[0]),
          f"espressione: {espressione}; risultato esposto: {risultato}")


def verifica_indipendenza_fattorizzazione() -> None:
    """MCD e MCM devono restare corretti con fattorizzazione non disponibile."""
    originale = PF.Polinomio.fattori

    def fattori_non_disponibili(self):
        raise AssertionError("mcd/mcm hanno chiamato Polinomio.fattori()")

    quartico = coeff(1, 0, 0, 0, 1)       # x⁴+1
    lineare1 = coeff(1, 1)                # x+1
    lineare2 = coeff(2, 1)                # x+2
    lineare3 = coeff(3, 1)                # x+3
    a = mul(coeff(3), mul(mul(quartico, lineare1), lineare2))
    b = mul(coeff(2), mul(mul(quartico, lineare1), lineare3))
    atteso_mcd = mul(quartico, lineare1)
    atteso_mcm = mul(coeff(6), mul(mul(mul(lineare1, lineare2), lineare3), quartico))

    q1 = coeff(2, 0, 1)                   # x²+2
    q2 = coeff(3, 0, 1)                   # x²+3
    c = mul(mul(q1, q1), q2)
    d = mul(mul(q1, q2), q2)
    atteso_mcd2 = mul(q1, q2)
    atteso_mcm2 = mul(mul(q1, q1), mul(q2, q2))

    casi = (
        ("quartico condiviso senza fattorizzazione", a, b, atteso_mcd, atteso_mcm),
        ("irriducibili ripetuti senza fattorizzazione", c, d, atteso_mcd2, atteso_mcm2),
        ("costanti senza fattorizzazione", coeff(6), coeff(9), coeff(3), coeff(18)),
        ("segno negativo senza fattorizzazione", coeff(-3, -2), coeff(3, 2),
         coeff(3, 2), coeff(3, 2)),
    )

    PF.Polinomio.fattori = fattori_non_disponibili
    try:
        for nome, p, q, mcd_atteso, mcm_atteso in casi:
            ottenuto_mcd = tuple(mcd(poly(p), poly(q)).coefficienti)
            ottenuto_mcm = tuple(mcm([poly(p), poly(q)]).coefficienti)
            segna(f"{nome} — MCD", mcd_atteso, ottenuto_mcd)
            segna(f"{nome} — MCM", mcm_atteso, ottenuto_mcm)
            divisibile = (
                div_esatto(p, ottenuto_mcd) is not None
                and div_esatto(q, ottenuto_mcd) is not None
                and div_esatto(ottenuto_mcm, p) is not None
                and div_esatto(ottenuto_mcm, q) is not None
            )
            identita = proporzionali(mul(ottenuto_mcd, ottenuto_mcm), mul(p, q))
            segna(f"{nome} — divisibilità e identità senza fattorizzazione",
                  True, divisibile and identita)

        zero, p = coeff(0), coeff(3, 2)
        segna("indipendenza — mcd(0,p)", p,
              tuple(mcd(poly(zero), poly(p)).coefficienti))
        segna("indipendenza — mcd(p,0)", p,
              tuple(mcd(poly(p), poly(zero)).coefficienti))
        segna("indipendenza — mcd(0,0)", zero,
              tuple(mcd(poly(zero), poly(zero)).coefficienti))
        segna("indipendenza — mcm(0,p)", zero,
              tuple(mcm([poly(zero), poly(p)]).coefficienti))
        segna("indipendenza — mcm(p,0)", zero,
              tuple(mcm([poly(p), poly(zero)]).coefficienti))
        segna("indipendenza — mcm(0,0)", zero,
              tuple(mcm([poly(zero), poly(zero)]).coefficienti))
    finally:
        PF.Polinomio.fattori = originale


def verifica_limite_kronecker() -> None:
    """Il limite di Kronecker va segnalato, senza falsare MCD e MCM."""
    originale = PF._fattori_irriducibili_senza_radici

    def simula_limite(polinomio):
        PF._FATTORIZZAZIONE_INCOMPLETA = True
        return (PF._monico(polinomio),) if polinomio.grado > 0 else ()

    q1 = coeff(2, 0, 1)
    q1sq = mul(q1, q1)
    PF._fattori_irriducibili_senza_radici = simula_limite
    try:
        scomp = scomponi(poly(q1sq))
        segna("limite Kronecker — incompletezza segnalata in scomponi",
              False, scomp.completa)
        ricostruito = coeff(scomp.coefficiente)
        for fattore, molteplicita in scomp.fattori:
            for _ in range(molteplicita):
                ricostruito = mul(ricostruito, tuple(fattore.coefficienti))
        segna("limite Kronecker — ricostruzione esatta", q1sq, ricostruito)
        segna("limite Kronecker — coefficiente senza fattorizzazione",
              scomp.coefficiente, PF._coefficiente_direttivo(poly(q1sq)))
        segna("limite Kronecker — MCD", q1,
              tuple(mcd(poly(q1sq), poly(q1)).coefficienti))
        segna("limite Kronecker — MCM", q1sq,
              tuple(mcm([poly(q1sq), poly(q1)]).coefficienti))
        struttura = mcm_strutturato([poly(q1sq), poly(q1)])
        segna("limite Kronecker — incompletezza segnalata in mcm_strutturato",
              False, struttura.completa)
        segna("limite Kronecker — MCM strutturato coerente", q1sq,
              tuple(struttura.a_polinomio().coefficienti))
    finally:
        PF._fattori_irriducibili_senza_radici = originale
        PF._FATTORIZZAZIONE_INCOMPLETA = False


def main() -> int:
    RISULTATI.clear()
    ERRORI.clear()

    un = coeff(1)
    lineare1 = coeff(3, 2)     # 2x+3
    lineare2 = coeff(2, 3)     # 3x+2
    verifica_caso("fattori lineari non monici", lineare1, lineare2, un,
                  mul(lineare1, lineare2))

    doppio1 = coeff(6, 4)      # 4x+6 = 2(2x+3)
    verifica_caso("coefficienti interi differenti", lineare1, doppio1, lineare1, doppio1)

    q1 = coeff(2, 0, 1)        # x²+2
    q1sq = mul(q1, q1)
    verifica_caso("quadratico irriducibile ripetuto", q1sq, q1, q1, q1sq)

    q2 = coeff(3, 0, 1)        # x²+3
    p = mul(q1sq, q2)
    q = mul(q1, mul(q2, q2))
    verifica_caso("più irriducibili con molteplicità diverse", p, q, mul(q1, q2), mul(p, q2))

    quartico = coeff(1, 0, 0, 0, 1)  # x⁴+1, irriducibile su Q
    verifica_caso("quartico irriducibile senza fattori comuni", quartico, q1,
                  un, mul(quartico, q1))

    comune = coeff(-1, 1)      # x-1
    fattore_a = mul(coeff(2, 1), comune)   # (x+2)(x-1)
    fattore_b = mul(coeff(-3, 1), comune)  # (x-3)(x-1)
    a = mul(coeff(6), fattore_a)
    b = mul(coeff(4), fattore_b)
    verifica_caso("fattori comuni e non comuni", a, b, mul(coeff(2), comune),
                  mul(coeff(12), mul(mul(comune, coeff(2, 1)), coeff(-3, 1))))

    verifica_caso("polinomi costanti", coeff(6), coeff(9), coeff(3), coeff(18))
    verifica_caso("polinomio con segno negativo", coeff(-3, -2), lineare1,
                  lineare1, lineare1)

    verifica_nulli()
    verifica_divisori()
    verifica_mcm_strutturato()
    verifica_indipendenza_fattorizzazione()
    verifica_limite_kronecker()
    verifica_somma_coefficienti()
    verifica_collaudo_somma()

    dati = {
        "esito": "OK" if not ERRORI else "FALLITO",
        "controlli": len(RISULTATI),
        "errori": ERRORI,
        "risultati": RISULTATI,
        "convenzione": (
            "contenuto razionale positivo, fattori monici, coefficiente direttivo "
            "positivo; le unità non comuni restano fuori da MCD e MCM"
        ),
    }
    percorso_json = ROOT / "tests" / "risultati" / "verifica_nucleo_polinomiale_v8.json"
    percorso_json.parent.mkdir(parents=True, exist_ok=True)
    percorso_json.write_text(json.dumps(dati, indent=2, ensure_ascii=False), encoding="utf-8")

    righe = [
        "<!DOCTYPE html><html><head><meta charset='utf-8'>",
        "<title>Verifica nucleo polinomiale V8</title></head><body>",
        "<h1>Verifica del nucleo polinomiale — V8</h1>",
        f"<p><strong>Esito: {dati['esito']}</strong> — {len(RISULTATI)} controlli, "
        f"{len(ERRORI)} errori.</p>",
        f"<p>Convenzione: {dati['convenzione']}.</p>",
        "<table border='1' cellpadding='4'><tr><th>Controllo</th><th>Atteso</th>"
        "<th>Ottenuto</th><th>Esito</th></tr>",
    ]
    for r in RISULTATI:
        righe.append(
            "<tr><td>{}</td><td>{}</td><td>{}</td><td>{}</td></tr>".format(
                r["nome"], r["atteso"], r["ottenuto"], "OK" if r["superato"] else "FALLITO"
            )
        )
    righe.append("</table></body></html>")
    html = "\n".join(righe)
    (ROOT / "Output" / "test_nucleo_polinomiale_v8.html").write_text(html, encoding="utf-8")
    (ROOT / "tests" / "risultati" / "test_nucleo_polinomiale_v8.html").write_text(
        html, encoding="utf-8"
    )

    print(f"VERIFICA_NUCLEO_POLINOMIALE_V8: {dati['esito']} "
          f"({len(RISULTATI)} controlli, {len(ERRORI)} errori)")
    for errore in ERRORI:
        print("ERRORE:", errore)
    return 0 if not ERRORI else 1


if __name__ == "__main__":
    raise SystemExit(main())
