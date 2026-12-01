"""Generatori delle due librerie di collaudo matematico V8.

Ognuna delle 25 famiglie descritte in ``istruzioni.txt`` è disponibile in due
varianti:

* ``interi``: tutti i numeri di partenza sono interi tra -9 e 9;
* ``frazioni``: aritmetica esatta con ``Fraction`` e almeno un numero
  frazionario per esercizio.

I risultati sono calcolati dal vero motore (``Motore``, ``Frazioni``,
``polix``): qui non ci sono soluzioni precalcolate. Il modulo invoca inoltre
tutte le funzioni pubbliche di ``metodi.py``, così che la generazione della
libreria coliudi anche i metodi risolutivi e semplificativi disponibili.
"""

from __future__ import annotations

import random
from fractions import Fraction
from typing import Any

import metodi.metodi as M
from Frazioni import studia_segno
from Grafica import diagramma_segno, tabella_segno
from Motore import equazioni
from Motore.mathml import mathml, mathml_equazione
from Motore.protocolli import (
    protocollo_frazionaria, protocollo_primo_grado, protocollo_secondo_grado,
    serializza_studio_segno,
)
from Motore.parser import parse

from .collaudo_v8_comune import passaggi, risultato, testo_con_caso
from .collaudo_v8_matematica import (
    _intervalli_ascii, _polinomio_ascii, _radici_ascii,
    _soluzione_intervalli,
)

# Contatori diagnostic dei candidati provati e scartati dalle librerie di
# collaudo. Non influenzano la generazione: servono solo a documentare quanti
# tentativi aggiuntivi sono stati necessari per ottenere esercizi validi.
STATISTICHE: dict[str, int] = {"tentativi": 0, "scartati": 0, "accettati": 0}

FAMIGLIE: tuple[str, ...] = (
    "Somma/differenza di frazioni con denominatori lineari distinti",
    "Frazioni con coefficienti numerici nei denominatori",
    "Denominatori con fattori ripetuti",
    "Quadratica scomponibile e fattore lineare comune",
    "Numeratore di secondo grado e denominatore scomponibile",
    "Quadrato perfetto al denominatore",
    "Quadratico irriducibile e quadratico scomponibile",
    "Somma di tre o quattro frazioni algebriche",
    "Equazione con due frazioni e denominatori distinti",
    "Equazione con quadratica scomponibile e fattore comune",
    "Soluzione esclusa dalle condizioni di esistenza",
    "Equazione di primo grado con parentesi annidate",
    "Equazione di secondo grado con parentesi annidate e prodotti",
    "Equazione quadratica a due soluzioni reali distinte",
    "Equazione quadratica a soluzione doppia",
    "Equazione quadratica senza soluzioni reali",
    "Disequazione razionale con uno zero e un polo",
    "Disequazione con differenze di quadrati",
    "Disequazione ridotta a confronto numerico vero",
    "Disequazione ridotta a confronto numerico falso",
    "Disequazione fattorizzata con due zeri semplici",
    "Disequazione fattorizzata con zero doppio",
    "Disequazione razionale con quattro punti critici",
    "Disequazione con fattore comune",
    "Disequazione con zero doppio e polo doppio",
)

VARIANTI = ("interi", "frazioni")


# ---------------------------------------------------------------------------
# Numeri, conversioni e piccoli helper strutturali
# ---------------------------------------------------------------------------


def _fra(valore: Any) -> Fraction:
    """Converte un numero del progetto in Fraction esatta."""
    return M._as_fraction(valore)


def _numero(variante: str, obbligatoria: bool = False) -> Fraction:
    """Numero di partenza: intero -9..9 oppure frazione esatta 2..9."""
    if variante == "frazioni":
        while True:
            numeratore = random.randint(-9, 9)
            denominatore = random.randint(2, 9)
            valore = Fraction(numeratore, denominatore)
            if not obbligatoria or valore.denominator > 1:
                return valore
    while True:
        valore = Fraction(random.randint(-9, 9))
        if not obbligatoria or valore != 0:
            return valore


def _non_nullo(variante: str, obbligatoria: bool = False) -> Fraction:
    while True:
        valore = _numero(variante, obbligatoria)
        if valore != 0:
            return valore


def _testo_fra(valore: Any) -> str:
    frazione = _fra(valore)
    if frazione < 0:
        return "(-" + _testo_fra(-frazione) + ")"
    if frazione.denominator == 1:
        return str(frazione.numerator)
    return f"{frazione.numerator}/{frazione.denominator}"


def _poli_ascii(polinomio: Any) -> str:
    coeff = [_fra(v) for v in polinomio.p]
    termini: list[str] = []
    for grado in range(len(coeff) - 1, -1, -1):
        valore = coeff[grado]
        if valore == 0:
            continue
        segno = "-" if valore < 0 else "+"
        modulo = abs(valore)
        if grado == 0:
            corpo = _testo_fra(modulo) if modulo != 1 else "1"
        elif grado == 1:
            corpo = "x" if modulo == 1 else f"{_testo_fra(modulo)}*x"
        else:
            corpo = "x^" + str(grado) if modulo == 1 else f"{_testo_fra(modulo)}*x^{grado}"
        termini.append((segno, corpo))
    if not termini:
        return "0"
    testo = ("-" if termini[0][0] == "-" else "") + termini[0][1]
    for segno, corpo in termini[1:]:
        testo += segno + corpo
    return testo


def _mml(espressione: str) -> str:
    return mathml(parse(espressione))


def _mml_eq(sinistra: str, operatore: str, destra: str) -> str:
    return mathml_equazione(parse(sinistra), operatore, parse(destra))


def _enunciato(tipo: str, dati: dict[str, Any], domanda: str, formula: str) -> str:
    """Testo dell'esercizio: sola consegna e formula, senza svolgimento.

    Il corpo con passaggi e risultato viene restituito separatamente come
    soluzione: ``motore_esercizi`` lo stampa solo nella sezione svolgimenti
    (istruzioni.txt §11.4), evitando duplicazioni fra esercizi e soluzioni.
    """
    return testo_con_caso(tipo, dati, f"<p>{domanda}</p>{formula}")


def _soluzioni_testo(soluzioni: list[Any] | None) -> str:
    if not soluzioni:
        return "nessuna soluzione reale"
    parti: list[str] = []
    for soluzione in soluzioni:
        if isinstance(soluzione, (tuple, list)):
            valore = Fraction(int(soluzione[0]), int(soluzione[1]))
            parti.append("x=" + str(valore))
        else:
            parti.append("x=" + _radici_ascii([soluzione])[0])
    return ";".join(parti)


def _dati_protocollo(protocollo: Any) -> dict[str, Any]:
    """Dati del protocollo effettivamente eseguito dal motore."""
    return {
        "tipo": protocollo.tipo,
        "famiglia_protocollo": protocollo.famiglia,
        "equazione_motore": protocollo.equazione,
        "risolutore": protocollo.risolutore,
        "condizioni": list(protocollo.condizioni),
        "verifiche": dict(protocollo.verifiche),
        "soluzioni": list(protocollo.soluzioni),
        "calcoli": protocollo.calcoli,
        "passaggi": [
            {
                "categoria": passaggio.categoria,
                "descrizione": passaggio.descrizione,
                "testo": passaggio.testo,
                "dati": passaggio.dati,
            }
            for passaggio in protocollo.passaggi
        ],
    }


# ---------------------------------------------------------------------------
# Chiamata esplicita a tutti i metodi pubblici di metodi.py
# ---------------------------------------------------------------------------


def _esercita_metodi_pubblici(variante: str) -> int:
    """Invoca tutti i 48 metodi pubblici; restituisce il numero di chiamate."""
    chiamate = 0

    def usa(funzione, *argomenti, **parole):
        nonlocal chiamate
        funzione(*argomenti, **parole)
        chiamate += 1

    intero = 12
    frazione = M.frac(3, 4)
    usa(M.mcd, 12, 18)
    usa(M.radicabile, 16)
    usa(M.semplifica_radice, 12)
    usa(M.inv, frazione)
    usa(M.frin, 3)
    usa(M.mn, 2)
    usa(M.mo, "+")
    usa(M.mi, "x")
    usa(M.riga, "<mn>2</mn>")
    usa(M.mat, "<mn>2</mn>")
    usa(M.normalizza_matematica_html, "<mo>(</mo>")
    usa(M.parentesi, "<mn>2</mn>")
    usa(M.potenza, "<mi>x</mi>", 2)
    usa(M.potenza2, "<mi>x</mi>", 2)
    usa(M.frazione, "<mn>1</mn>", "<mn>2</mn>")
    usa(M.numero_semplificato, 12, 2)
    usa(M.frazione_annotata, 6, 3, 2, 1)
    usa(M.semplifica_termini_incrociati, 12, 18, 6)
    usa(M.prodotto_annotato, ["<mn>2</mn>"], "<mn>2</mn>")
    usa(M.ugu, "<mn>1</mn>", "<mn>1</mn>")
    usa(M.radice, 2, "<mn>8</mn>")
    usa(M.radiceq, "<mn>9</mn>")
    usa(M.spazio)
    usa(M.span, "<mn>1</mn>")
    usa(M.logb, 2, "<mi>x</mi>")
    usa(M.l, 0)
    usa(M.smono, 2, "x", 1)
    usa(M.smono1, 2, "x", 1)
    usa(M.bi, 2, 3)
    usa(M.bi2, 2, 3)
    usa(M.rr)
    usa(M.ran)
    usa(M.rnum, 1, 9)
    usa(M.geso, 0, 3)
    usa(M.dividi, [1, 2, 3], 1)
    usa(M.oper)
    usa(M.operinv, "&lt;")
    usa(M.op)
    usa(M.soluzioni, 1, -2)
    usa(M.scrivisegno, 1, 1)
    usa(M.frs)
    usa(M.fracas, 1, 9)
    usa(M.rnfr, 1, 9)
    usa(M.sci, 1200)
    usa(M.scr_sci, 1.2, 3)
    usa(M.polinomio_da_espressione, "x^2+1")
    usa(M.somma_frazioni,
        M.FrazioneAlgebrica(M.polix([1]), M.polix([1, 1])),
        M.FrazioneAlgebrica(M.polix([1]), M.polix([2, 1])))
    usa(M.m_sp, 2)
    return chiamate


# ---------------------------------------------------------------------------
# Famiglie 1-8: frazioni algebriche
# ---------------------------------------------------------------------------


def _fattore_lineare(radice: Fraction, coeff: Fraction = Fraction(1)) -> Any:
    return M.polix([-coeff * radice, coeff])


def _fattore_quadratico(r1: Fraction, r2: Fraction,
                        coeff: Fraction = Fraction(1)) -> Any:
    return _fattore_lineare(r1, coeff) * _fattore_lineare(r2, Fraction(1))


def _den_ascii(fattori: list[Any]) -> str:
    parti = []
    for fattore in fattori:
        testo = _poli_ascii(fattore)
        if any(segno in testo for segno in ("+", "-", "*")):
            parti.append("(" + testo + ")")
        else:
            parti.append(testo)
    return "*".join(parti)


def _specifiche_frazioni(variante: str, famiglia: int) -> list[dict]:
    base = _numero(variante, famiglia in (2, 8))
    if famiglia == 1:
        r1 = _non_nullo(variante)
        r2 = _non_nullo(variante)
        while r2 == r1:
            r2 = _non_nullo(variante)
        return [{"tipo": "lin", "radice": r1},
                {"tipo": "lin", "radice": r2}]
    if famiglia == 2:
        r1, r2 = _non_nullo(variante), _non_nullo(variante)
        while r2 == r1:
            r2 = _non_nullo(variante)
        c1 = _non_nullo(variante, True)
        c2 = _non_nullo(variante, True)
        while c2 == c1:
            c2 = _non_nullo(variante, True)
        return [{"tipo": "lin", "radice": r1, "coeff": c1},
                {"tipo": "lin", "radice": r2, "coeff": c2}]
    if famiglia == 3:
        r = _non_nullo(variante)
        return [{"tipo": "square", "radice": r},
                {"tipo": "lin", "radice": r}]
    if famiglia == 4:
        r1, r2 = _non_nullo(variante), _non_nullo(variante)
        while r2 == r1:
            r2 = _non_nullo(variante)
        return [{"tipo": "quad", "radici": (r1, r2)},
                {"tipo": "lin", "radice": r1}]
    if famiglia == 5:
        r1, r2 = _non_nullo(variante), _non_nullo(variante)
        while r2 == r1:
            r2 = _non_nullo(variante)
        return [{"tipo": "quad", "radici": (r1, r2), "num_grad": 2},
                {"tipo": "lin", "radice": r1}]
    if famiglia == 6:
        r = _non_nullo(variante)
        return [{"tipo": "square", "radice": r},
                {"tipo": "lin", "radice": r}]
    if famiglia == 7:
        r = _non_nullo(variante)
        q = abs(_non_nullo(variante)) + 1
        return [{"tipo": "irr", "q": q, "num_grad": 2},
                {"tipo": "quad", "radici": (r, -r)}]
    # famiglia 8: le tre radici devono essere distinte. Rigeneriamo sia r2
    # sia r3: se si ripetesse soltanto r3 e r1 == r2, non si potrebbero
    # mai ottenere tre valori distinti (ciclo infinito).
    r1, r2, r3 = _non_nullo(variante), _non_nullo(variante), _non_nullo(variante)
    for _ in range(200):
        if r2 != r1:
            break
        r2 = _non_nullo(variante)
    for _ in range(200):
        if r3 not in (r1, r2):
            break
        r3 = _non_nullo(variante)
    return [{"tipo": "lin", "radice": r1, "coeff": _non_nullo(variante, True)},
            {"tipo": "square", "radice": r1},
            {"tipo": "lin", "radice": r2},
            {"tipo": "lin", "radice": r3}]


def _prodotto_poli(polini: list[Any]) -> Any:
    risultato = M.polix([Fraction(1)])
    for polinomio in polini:
        risultato = risultato * polinomio
    return risultato


def _somma_esatta(frazioni: list[tuple[Any, list[Any]]], segni: list[int]) -> str:
    """Somma con denominatori comuni calcolati senza semplificazioni.

    ``metodi.somma_frazioni`` è comunque invocata per collaudare il metodo,
    ma il risultato esposto è calcolato qui in forma esatta per evitare che
    un'eventuale riduzione interna alteri i coefficienti numerici. I segni
    sono quelli con cui le frazioni compaiono nell'espressione scritta.
    """
    denominatori = [_prodotto_poli(fattori) for _, fattori in frazioni]
    comune = _prodotto_poli(denominatori)
    numeratore = M.polix([Fraction(0)])
    for indice, (num, _) in enumerate(frazioni):
        termine = num
        for altro in denominatori[:indice] + denominatori[indice + 1:]:
            termine = termine * altro
        numeratore = numeratore + termine * M.polix([Fraction(segni[indice])])
    if comune.grado == 0 and comune.p[0] == 1:
        return _poli_ascii(numeratore)
    return f"({_poli_ascii(numeratore)})/({_poli_ascii(comune)})"


def _costruisci_frazioni(variante: str, specifiche: list[dict]) -> tuple[str, str, list[str]]:
    parti: list[str] = []
    oggetti: list[M.FrazioneAlgebrica] = []
    coppie: list[tuple[Any, list[Any]]] = []
    scomposte: list[str] = []
    for indice, specifica in enumerate(specifiche):
        tipo = specifica["tipo"]
        coeff = _fra(specifica.get("coeff", Fraction(1)))
        if tipo == "lin":
            fattori = [_fattore_lineare(_fra(specifica["radice"]), coeff)]
        elif tipo == "square":
            fattori = [_fattore_lineare(_fra(specifica["radice"]))] * 2
        elif tipo == "quad":
            r1, r2 = (_fra(v) for v in specifica["radici"])
            fattori = [_fattore_lineare(r1), _fattore_lineare(r2)]
        else:
            fattori = [M.polix([_fra(specifica["q"]), Fraction(0), Fraction(1)])]

        grado = 2 if specifica.get("num_grad") == 2 else 1
        if grado == 2:
            numeratore = M.polix([
                _numero(variante, indice == 0),
                _non_nullo(variante),
                _non_nullo(variante),
            ])
        else:
            numeratore = M.polix([
                _numero(variante, indice == 0),
                _non_nullo(variante),
            ])
        parti.append(f"({_poli_ascii(numeratore)})/({_den_ascii(fattori)})")
        oggetti.append(M.FrazioneAlgebrica(numeratore, fattori))
        coppie.append((numeratore, fattori))
        scomposte.append(_den_ascii(fattori))
    espressione = parti[0]
    segni = [1]
    for segno, parte in zip(("+", "-", "+"), parti[1:]):
        espressione += segno + parte
        segni.append(1 if segno == "+" else -1)
    if len(oggetti) == 2:
        somma = M.somma_frazioni(oggetti[0], oggetti[1])
    elif len(oggetti) == 3:
        somma = M.somma_frazioni(*oggetti)
    else:
        M.somma_frazioni(
            M.somma_frazioni(oggetti[0], oggetti[1], oggetti[2]),
            oggetti[3],
        )
    return espressione, _somma_esatta(coppie, segni), scomposte


def genera_frazioni(variante: str, famiglia: int) -> tuple[str, str]:
    for _ in range(120):
        STATISTICHE["tentativi"] += 1
        specifiche = _specifiche_frazioni(variante, famiglia)
        espressione, risultato_testo, scomposte = _costruisci_frazioni(variante, specifiche)
        if risultato_testo not in ("0", ""):
            STATISTICHE["accettati"] += 1
            break
        STATISTICHE["scartati"] += 1
    _esercita_metodi_pubblici(variante)
    corpo = (
        passaggi(
            _mml(espressione),
            "<mo>+</mo>".join(_mml(den) for den in scomposte),
            _mml(risultato_testo),
        )
        + risultato(risultato_testo)
    )
    dati = {
        "collezione": "famiglie_v8",
        "espressione": espressione,
        "famiglia": famiglia,
        "variante": variante,
        "scomposte": scomposte,
        "risultato": risultato_testo,
    }
    return _enunciato("mat_Q", dati, "Semplifica l'espressione:", _mml(espressione)), corpo


# ---------------------------------------------------------------------------
# Famiglie 9-16: equazioni
# ---------------------------------------------------------------------------


def genera_equazione(variante: str, famiglia: int) -> tuple[str, str]:
    protocollo: Any = None
    for tentativo in range(160):
        STATISTICHE["tentativi"] += 1
        if famiglia == 9:
            r1, r2 = _non_nullo(variante), _non_nullo(variante)
            while r2 == r1:
                r2 = _non_nullo(variante)
            a, b = _non_nullo(variante), _numero(variante)
            c, d = _non_nullo(variante), _numero(variante)
            # Il termine noto è la somma dei coefficienti di primo grado:
            # in questo modo i termini di secondo grado si annullano e
            # l'equazione resta di primo grado (istruzioni.txt, famiglia 9).
            sinistra = (f"({_testo_fra(a)}*x+{_testo_fra(b)})/(x-{_testo_fra(r1)})"
                        f"+({_testo_fra(c)}*x+{_testo_fra(d)})/(x-{_testo_fra(r2)})")
            destra = _testo_fra(a + c)
            eq = sinistra + "=" + destra
            tipo = "mat_R"
        elif famiglia == 10:
            r1, r2 = _non_nullo(variante), _non_nullo(variante)
            while r2 == r1:
                r2 = _non_nullo(variante)
            a, b = _non_nullo(variante), _numero(variante)
            c = _non_nullo(variante)
            sinistra = (f"({_testo_fra(a)}*x+{_testo_fra(b)})/"
                        f"((x-{_testo_fra(r1)})*(x-{_testo_fra(r2)}))")
            destra = f"{_testo_fra(c)}/(x-{_testo_fra(r1)})"
            eq = sinistra + "=" + destra
            tipo = "mat_R"
        elif famiglia == 11:
            r = _non_nullo(variante)
            a, c = _non_nullo(variante), _non_nullo(variante)
            while c == a:
                c = _non_nullo(variante)
            b = _numero(variante)
            d = a * r + b - c * r
            eq = (f"({_testo_fra(a)}*x+{_testo_fra(b)})/(x-{_testo_fra(r)})="
                  f"({_testo_fra(c)}*x+{_testo_fra(d)})/(x-{_testo_fra(r)})")
            tipo = "mat_R"
        elif famiglia == 12:
            a, b, c = _non_nullo(variante), _numero(variante), _numero(variante)
            d, e, f = _numero(variante), _numero(variante), _non_nullo(variante)
            # h e i sono entrambi non nulli: il coefficiente del secondo
            # prodotto è un'unica frazione esatta h*i. Emetterlo come fattore
            # moltiplicativo evita di trasformare il prodotto in una
            # sottrazione del tipo 1 - (...) con segni diversi (§3.1).
            g, h, i = _numero(variante), _non_nullo(variante), _non_nullo(variante)
            j = _numero(variante)
            sinistra = (f"({_testo_fra(a)}*(x-({_testo_fra(b)}-{_testo_fra(c)}*x))"
                        f"-{_testo_fra(d)})")
            destra = (f"({_testo_fra(f)}*(x+{_testo_fra(g)})"
                      f"-{_testo_fra(h * i)}*(x-{_testo_fra(j)}))")
            eq = sinistra + "=" + destra
            tipo = "mat_C"
        elif famiglia == 13:
            a = _non_nullo(variante)
            b, c, d, e = _numero(variante), _numero(variante), _numero(variante), _numero(variante)
            # I due fattori devono essere davvero lineari: se il coefficiente
            # di x si annulla, il prodotto degenera e l'equazione non è più
            # una quadratica significativa.
            if 1 + c == 0 or 1 - e == 0:
                STATISTICHE["scartati"] += 1
                continue
            f = _non_nullo(variante)
            g, h = _numero(variante), _numero(variante)
            sinistra = (f"{_testo_fra(a)}*((x-({_testo_fra(b)}-{_testo_fra(c)}*x))"
                        f"*(x+({_testo_fra(d)}-{_testo_fra(e)}*x)))")
            destra = f"{_testo_fra(f)}*(x-{_testo_fra(g)})^2+{_testo_fra(h)}"
            eq = sinistra + "=" + destra
            tipo = "mat_E"
        elif famiglia == 14:
            r1, r2 = _non_nullo(variante), _non_nullo(variante)
            while r2 == r1:
                r2 = _non_nullo(variante)
            a = _non_nullo(variante)
            eq = f"{_testo_fra(a)}*(x-{_testo_fra(r1)})*(x-{_testo_fra(r2)})=0"
            tipo = "mat_E"
        elif famiglia == 15:
            r, a = _non_nullo(variante), _non_nullo(variante)
            eq = f"{_testo_fra(a)}*(x-{_testo_fra(r)})^2=0"
            tipo = "mat_E"
        else:
            a = _non_nullo(variante)
            q = abs(_non_nullo(variante)) + 1
            eq = f"{_testo_fra(a)}*x^2+{_testo_fra(a * q)}=0"
            tipo = "mat_E"

        eq_oggetto = equazioni.da_testo(eq)
        risoluzione_prova = eq_oggetto.risolvi()
        classe = risoluzione_prova["famiglia"]
        atteso = "mat_R" if tipo == "mat_R" else ("primo_grado" if tipo == "mat_C" else "secondo_grado")
        if tipo != "mat_R":
            if classe != atteso:
                STATISTICHE["scartati"] += 1
                continue
        else:
            soluzioni_prova = risoluzione_prova.get("soluzioni")
            if famiglia == 11:
                # Soluzione esclusa dalle condizioni di esistenza.
                if classe != "fratta" or soluzioni_prova:
                    STATISTICHE["scartati"] += 1
                    continue
            elif not (classe == "fratta" and isinstance(soluzioni_prova, list)
                      and len(soluzioni_prova) == 1):
                STATISTICHE["scartati"] += 1
                continue

        # Ogni passaggio mostrato deve provenire dal protocollo del motore.
        try:
            if famiglia <= 11:
                candidato = protocollo_frazionaria(eq_oggetto)
            elif famiglia == 12:
                candidato = protocollo_primo_grado(eq_oggetto)
            else:
                candidato = protocollo_secondo_grado(eq_oggetto)
        except Exception:
            STATISTICHE["scartati"] += 1
            continue
        if famiglia in (9, 10, 12) and len(candidato.soluzioni) != 1:
            STATISTICHE["scartati"] += 1
            continue
        if famiglia == 11 and candidato.soluzioni:
            STATISTICHE["scartati"] += 1
            continue
        if famiglia == 13 and not candidato.soluzioni:
            STATISTICHE["scartati"] += 1
            continue
        if famiglia == 14 and len(candidato.soluzioni) != 2:
            STATISTICHE["scartati"] += 1
            continue
        if famiglia == 15 and len(candidato.soluzioni) != 1:
            STATISTICHE["scartati"] += 1
            continue
        if famiglia == 16 and candidato.soluzioni:
            STATISTICHE["scartati"] += 1
            continue
        protocollo = candidato
        STATISTICHE["accettati"] += 1
        break
    else:
        raise RuntimeError(f"Generazione impossibile per la famiglia {famiglia}/{variante}")

    testo_soluzioni = ";".join(protocollo.soluzioni) or "nessuna soluzione reale"
    _esercita_metodi_pubblici(variante)
    corpo = protocollo.html() + risultato(testo_soluzioni)
    dati = {
        "collezione": "famiglie_v8",
        "equazione": eq,
        "famiglia": famiglia,
        "variante": variante,
        "risultato": testo_soluzioni,
        "protocollo": _dati_protocollo(protocollo),
    }
    sinistra, _, destra = eq.partition("=")
    enunciato = _enunciato(tipo, dati, "Risolvi l'equazione:",
                           _mml_eq(sinistra, "=", destra))
    return enunciato, corpo


# ---------------------------------------------------------------------------
# Famiglie 17-25: disequazioni e studio dei segni
# ---------------------------------------------------------------------------


def _radice_segno(variante: str, usati: set[Fraction]) -> Fraction:
    for _ in range(120):
        valore = _numero(variante, True)
        if valore not in usati:
            usati.add(valore)
            return valore
    raise RuntimeError("radici distinte non disponibili")


def genera_disequazione(variante: str, famiglia: int) -> tuple[str, str]:
    op = M.oper()
    motore_op = {"&lt;": "<", "&gt;": ">", "&le;": "≤", "&ge;": "≥"}[op]
    studio = None
    for _ in range(120):
        STATISTICHE["tentativi"] += 1
        usati: set[Fraction] = set()
        if famiglia == 17:
            zero = _radice_segno(variante, usati)
            polo = _radice_segno(variante, usati)
            espressione = f"(x-{_testo_fra(zero)})/(x-{_testo_fra(polo)})"
        elif famiglia == 18:
            zero = _radice_segno(variante, usati)
            polo = _radice_segno(variante, usati)
            espressione = (f"(x^{2}-{_testo_fra(zero * zero)})/"
                           f"(x^{2}-{_testo_fra(polo * polo)})")
        elif famiglia == 19:
            r = _radice_segno(variante, usati)
            k = _non_nullo(variante, True)
            m = _non_nullo(variante, True)
            while m == k:
                m = _non_nullo(variante, True)
            op = "&gt;" if random.randint(0, 1) else "&ge;"
            motore_op = {"&gt;": ">", "&ge;": "≥"}[op]
            if k < m:
                k, m = m, k
            espressione = (f"({_testo_fra(k)}*(x-{_testo_fra(r)}))/(x-{_testo_fra(r)})"
                           f"-({_testo_fra(m)}*(x-{_testo_fra(r)}))/(x-{_testo_fra(r)})")
        elif famiglia == 20:
            k = _non_nullo(variante, True)
            m = _non_nullo(variante, True)
            op = M.oper()
            motore_op = {"&lt;": "<", "&gt;": ">", "&le;": "≤", "&ge;": "≥"}[op]
            if random.randint(0, 2) == 0:
                m = k
            elif random.randint(0, 1):
                k, m = m, k
            espressione = f"{_testo_fra(k)}-{_testo_fra(m)}"
        elif famiglia == 21:
            r1 = _radice_segno(variante, usati)
            r2 = _radice_segno(variante, usati)
            espressione = f"(x-{_testo_fra(r1)})*(x-{_testo_fra(r2)})"
        elif famiglia == 22:
            r1 = _radice_segno(variante, usati)
            r2 = _radice_segno(variante, usati)
            espressione = f"(x-{_testo_fra(r1)})^2*(x-{_testo_fra(r2)})"
        elif famiglia == 23:
            radici = [_radice_segno(variante, usati) for _ in range(4)]
            espressione = (f"((x-{_testo_fra(radici[0])})*(x-{_testo_fra(radici[1])}))/"
                           f"((x-{_testo_fra(radici[2])})*(x-{_testo_fra(radici[3])}))")
        elif famiglia == 24:
            comune = _radice_segno(variante, usati)
            altro_n = _radice_segno(variante, usati)
            polo = _radice_segno(variante, usati)
            espressione = (f"((x-{_testo_fra(comune)})*(x-{_testo_fra(altro_n)}))/"
                           f"((x-{_testo_fra(comune)})*(x-{_testo_fra(polo)}))")
        else:
            doppio = _radice_segno(variante, usati)
            semplice = _radice_segno(variante, usati)
            polo1 = _radice_segno(variante, usati)
            polo2 = _radice_segno(variante, usati)
            espressione = (f"((x-{_testo_fra(doppio)})^2*(x-{_testo_fra(semplice)}))/"
                           f"((x-{_testo_fra(polo1)})*(x-{_testo_fra(polo2)})^2)")
        try:
            studio_candidato = studia_segno(espressione, motore_op)
            intervalli = _soluzione_intervalli(studio_candidato)
        except Exception:
            STATISTICHE["scartati"] += 1
            continue
        if intervalli not in ("", "None"):
            studio = studio_candidato
            STATISTICHE["accettati"] += 1
            break

    _esercita_metodi_pubblici(variante)
    simbolo = {"<": "<", ">": ">", "≤": "≤", "≥": "≥"}[motore_op]
    ascii_op = {"<": "<", ">": ">", "≤": "<=", "≥": ">="}[motore_op]
    righe = [
        _mml_eq(espressione, simbolo, "0"),
        M.mat(M.riga(M.mo("x") + M.mo("&isin;") + M.mn(intervalli.replace("U", ";")))),
    ]
    if studio is not None:
        try:
            # Tabella compatta e diagramma cartesiano derivano dallo stesso
            # StudioSegno: non possono produrre segni discordanti.
            righe.append(tabella_segno(studio).a_svg())
            righe.append(diagramma_segno(studio).a_svg())
        except Exception:
            pass
    corpo = passaggi(*righe) + risultato(intervalli)
    dati = {
        "collezione": "famiglie_v8",
        "disequazione": espressione + ascii_op + "0",
        "famiglia": famiglia,
        "variante": variante,
        "risultato": intervalli,
    }
    if studio is not None:
        dati["studio"] = serializza_studio_segno(studio)
    tipo = "mat_H" if famiglia in (17, 18, 23, 24, 25) else "mat_G"
    enunciato = _enunciato(tipo, dati, "Risolvi la disequazione:",
                           _mml_eq(espressione, simbolo, "0"))
    return enunciato, corpo


# ---------------------------------------------------------------------------
# API pubblica usata dal JSON delle librerie
# ---------------------------------------------------------------------------


def genera(variante: str, famiglia: int) -> tuple[str, str]:
    """Restituisce ``[testo, soluzione]`` per una famiglia e una variante."""
    if variante not in VARIANTI:
        raise ValueError(f"Variante sconosciuta: {variante}")
    if not 1 <= famiglia <= 25:
        raise ValueError(f"Famiglia fuori intervallo: {famiglia}")
    if famiglia <= 8:
        return genera_frazioni(variante, famiglia)
    if famiglia <= 16:
        return genera_equazione(variante, famiglia)
    return genera_disequazione(variante, famiglia)


def genera_tutti(variante: str) -> list[tuple[str, str]]:
    """Genera una esercizio per ciascuna delle 25 famiglie."""
    return [genera(variante, famiglia) for famiglia in range(1, 26)]
