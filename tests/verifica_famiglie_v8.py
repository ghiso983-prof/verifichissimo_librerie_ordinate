"""Verifica indipendente delle famiglie 1-25 delle librerie V8.

Il modulo non importa i generatori né il motore dell'applicazione: analizza
le stringhe salvate nei marcatori ``V8CASO`` con un piccolo parser razionale
basato solo su ``fractions.Fraction``.
"""

from __future__ import annotations

from fractions import Fraction
import math
import re
from typing import Iterable

TOKEN_RE = re.compile(r"\s*(\d+(?:[.,]\d+)?|[xX]|[+\-*/^()])")


def _pulito(testo: str) -> str:
    return (testo.replace(" ", "").replace("−", "-").replace("–", "-")
            .replace("⋅", "*").replace("·", "*"))


def _trim(poly: tuple[Fraction, ...]) -> tuple[Fraction, ...]:
    valori = list(poly)
    while valori and valori[-1] == 0:
        valori.pop()
    return tuple(valori)


def p_add(a: tuple[Fraction, ...], b: tuple[Fraction, ...]) -> tuple[Fraction, ...]:
    out = [Fraction(0)] * max(len(a), len(b))
    for i, v in enumerate(a):
        out[i] += v
    for i, v in enumerate(b):
        out[i] += v
    return _trim(tuple(out))


def p_neg(a: tuple[Fraction, ...]) -> tuple[Fraction, ...]:
    return tuple(-v for v in a)


def p_mul(a: tuple[Fraction, ...], b: tuple[Fraction, ...]) -> tuple[Fraction, ...]:
    out = [Fraction(0)] * (len(a) + len(b) - 1)
    for i, va in enumerate(a):
        for j, vb in enumerate(b):
            out[i + j] += va * vb
    return _trim(tuple(out))


def p_divmod(a: tuple[Fraction, ...], b: tuple[Fraction, ...]):
    """Divisione euclidea di polinomi a coefficienti razionali."""
    if not b:
        raise ZeroDivisionError("divisione per polinomio nullo")
    resto = list(a)
    quoziente = [Fraction(0)] * max(1, len(a) - len(b) + 1)
    while resto and resto[-1] != 0 and len(resto) >= len(b):
        spostamento = len(resto) - len(b)
        coeff = resto[-1] / b[-1]
        quoziente[spostamento] = coeff
        for i, valore in enumerate(b):
            resto[i + spostamento] -= coeff * valore
        resto = list(_trim(tuple(resto)))
    return _trim(tuple(quoziente)), _trim(tuple(resto))


def p_gcd(a: tuple[Fraction, ...], b: tuple[Fraction, ...]) -> tuple[Fraction, ...]:
    while b:
        a, b = b, p_divmod(a, b)[1]
    if not a:
        return (Fraction(1),)
    principale = a[-1]
    return tuple(v / principale for v in a)


def p_divisa(a: tuple[Fraction, ...], b: tuple[Fraction, ...]) -> tuple[Fraction, ...]:
    quoziente, resto = p_divmod(a, b)
    if resto:
        raise ValueError("divisione polinomiale non esatta")
    return quoziente


def _riduci(n: tuple[Fraction, ...], d: tuple[Fraction, ...]):
    if not n:
        return (Fraction(0),), (Fraction(1),)
    divisore = p_gcd(n, d)
    n = p_divisa(n, divisore)
    d = p_divisa(d, divisore)
    if d and d[-1] < 0:
        n, d = p_neg(n), p_neg(d)
    return n, d


class Raz:
    def __init__(self, n: tuple[Fraction, ...], d: tuple[Fraction, ...] = (Fraction(1),)):
        self.n, self.d = _riduci(tuple(n), tuple(d))

    def __add__(self, altro: "Raz") -> "Raz":
        return Raz(p_add(p_mul(self.n, altro.d), p_mul(altro.n, self.d)),
                   p_mul(self.d, altro.d))

    def __sub__(self, altro: "Raz") -> "Raz":
        return self + Raz(p_neg(altro.n), altro.d)

    def __mul__(self, altro: "Raz") -> "Raz":
        return Raz(p_mul(self.n, altro.n), p_mul(self.d, altro.d))

    def __truediv__(self, altro: "Raz") -> "Raz":
        if not altro.n:
            raise ZeroDivisionError("denominatore razionale nullo")
        return Raz(p_mul(self.n, altro.d), p_mul(self.d, altro.n))

    def __pow__(self, esponente: int) -> "Raz":
        risultato = Raz((Fraction(1),))
        for _ in range(int(esponente)):
            risultato = risultato * self
        return risultato

    def valuta(self, x: Fraction | float) -> Fraction | float:
        def val_poly(poly):
            totale = 0 if isinstance(x, float) else Fraction(0)
            potenza = 1
            for coeff in poly:
                totale += (float(coeff) if isinstance(x, float) else coeff) * potenza
                potenza *= x
            return totale
        return val_poly(self.n) / val_poly(self.d)


class _ParserRaz:
    """Parser ricorsivo per espressioni razionali in una sola variabile."""

    def __init__(self, testo: str):
        self.tokens = self._tokenizza(_pulito(testo))
        self.pos = 0

    @staticmethod
    def _tokenizza(testo: str) -> list[str]:
        tokens = []
        pos = 0
        while pos < len(testo):
            m = TOKEN_RE.match(testo, pos)
            if not m:
                raise ValueError(f"Carattere non valido in {testo!r}: {testo[pos]!r}")
            tokens.append(m.group(1).replace(",", "."))
            pos = m.end()
        return tokens

    def _corrente(self) -> str | None:
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def _consuma(self, atteso: str | None = None) -> str:
        token = self._corrente()
        if token is None or (atteso is not None and token != atteso):
            raise ValueError(f"Token inatteso: {token!r}, atteso {atteso!r}")
        self.pos += 1
        return token

    def espressione(self) -> Raz:
        valore = self.termine()
        while self._corrente() in ("+", "-"):
            segno = self._consuma()
            altro = self.termine()
            valore = valore + altro if segno == "+" else valore - altro
        return valore

    def termine(self) -> Raz:
        valore = self.fattore()
        while self._corrente() in ("*", "/"):
            operatore = self._consuma()
            altro = self.fattore()
            valore = valore * altro if operatore == "*" else valore / altro
        return valore

    def fattore(self) -> Raz:
        segno = 1
        while self._corrente() in ("+", "-"):
            if self._consuma() == "-":
                segno *= -1
        valore = self.atomo()
        if self._corrente() == "^":
            self._consuma("^")
            esponente = int(self._consuma())
            valore = valore ** esponente
        return Raz(p_neg(valore.n), valore.d) if segno < 0 else valore

    def atomo(self) -> Raz:
        token = self._consuma()
        if token == "(":
            valore = self.espressione()
            self._consuma(")")
            return valore
        if token.lower() == "x":
            return Raz((Fraction(0), Fraction(1)))
        if token[0].isdigit():
            return Raz((Fraction(token),))
        raise ValueError(f"Atomo non valido: {token!r}")


def parse_rational(testo: str) -> Raz:
    parser = _ParserRaz(testo)
    valore = parser.espressione()
    if parser._corrente() is not None:
        raise ValueError(f"Token residuo: {parser._corrente()!r}")
    return valore


def uguali(a: Raz, b: Raz) -> bool:
    return p_mul(a.n, b.d) == p_mul(b.n, a.d)


def _radici_polinomio(poly: tuple[Fraction, ...]) -> list[Fraction]:
    """Radici razionali di un polinomio di grado al più due."""
    if len(poly) <= 1:
        return []
    if len(poly) == 2:
        return [-poly[0] / poly[1]]
    c, b, a = poly[0], poly[1], poly[2]
    disc = b * b - 4 * a * c
    if disc < 0:
        return []
    # Radici razionali solo se discriminante e denominatore sono quadrati perfetti.
    if (math.isqrt(disc.numerator) ** 2 == disc.numerator
            and math.isqrt(disc.denominator) ** 2 == disc.denominator):
        d = Fraction(math.isqrt(int(disc.numerator)), math.isqrt(int(disc.denominator)))
        return [(-b - d) / (2 * a), (-b + d) / (2 * a)]
    return []


def _valore_numerico(testo: str, x: float) -> float:
    expr = _pulito(testo).replace("^", "**")
    return float(eval(expr, {"__builtins__": {}, "sqrt": math.sqrt}, {"x": x}))  # noqa: S307


def _candidati(testo: str) -> list[float]:
    if "nessunasoluzione" in testo.replace(" ", ""):
        return []
    valori = []
    for parte in testo.split(";"):
        parte = parte.strip()
        if not parte.startswith("x="):
            raise ValueError(f"Soluzione non riconosciuta: {parte!r}")
        valori.append(_valore_numerico(parte[2:], 0.0))
    return valori


def verifica_frazioni(dati: dict, risultato: str) -> list[str]:
    try:
        atteso = parse_rational(dati["espressione"])
        ottenuto = parse_rational(risultato)
    except Exception as exc:
        return [f"parsing frazioni: {exc}"]
    if not uguali(atteso, ottenuto):
        return ["somma algebrica non corretta"]
    if ottenuto.n and not ottenuto.d:
        return ["denominatore nullo"]
    return []


def verifica_equazione(dati: dict, risultato: str) -> list[str]:
    equazione = dati["equazione"]
    if "=" not in equazione:
        return ["equazione senza segno di uguaglianza"]
    sinistra, destra = equazione.split("=", 1)
    try:
        differenza = parse_rational(sinistra) - parse_rational(destra)
    except Exception as exc:
        return [f"parsing equazione: {exc}"]
    numeratore = differenza.n
    gradi = len(numeratore) - 1
    esclusi = [v for v in _radici_polinomio(differenza.d)]
    if gradi < 0 or (gradi == 0 and numeratore[0] == 0):
        attesi: list[float] = []
        if esclusi:
            attesi = []
    elif gradi == 0:
        attesi = []
    elif gradi == 1:
        attesi = [float(-numeratore[0] / numeratore[1])]
    elif gradi == 2:
        c, b, a = numeratore[0], numeratore[1], numeratore[2]
        disc = float(b * b - 4 * a * c)
        if disc < -1e-12:
            attesi = []
        elif abs(disc) <= 1e-12:
            attesi = [float(-b / (2 * a))]
        else:
            d = math.sqrt(disc)
            attesi = sorted([float(-b - d) / (2 * a), float(-b + d) / (2 * a)])
    else:
        return ["equazione di grado superiore al secondo"]

    try:
        ottenuti = sorted(_candidati(risultato))
    except Exception as exc:
        return [f"soluzioni non leggibili: {exc}"]

    if len(ottenuti) != len(attesi):
        return [f"numero di soluzioni atteso {len(attesi)}, ottenuto {len(ottenuti)}"]
    for candidato in ottenuti:
        if any(abs(candidato - escluso) < 1e-9 for escluso in esclusi):
            return [f"soluzione {candidato} esclusa dal denominatore"]
        residuo = _valore_numerico(sinistra, candidato) - _valore_numerico(destra, candidato)
        if abs(residuo) > 1e-6 * max(1.0, abs(_valore_numerico(sinistra, candidato))):
            return [f"soluzione {candidato} non soddisfa l'equazione"]
    for atteso, ottenuto in zip(attesi, ottenuti):
        if abs(atteso - ottenuto) > 1e-6 * max(1.0, abs(atteso)):
            return [f"soluzione attesa {atteso}, ottenuta {ottenuto}"]
    return []


_INTERVALLO_RE = re.compile(r"([\[(])([^;]+);([^\]\)]+)([\])])")


def _parse_intervalli(testo: str):
    testo = testo.replace(" ", "")
    if testo in ("tuttireali", "(-oo;+oo)"):
        return [], True
    if testo in ("impossibile", "nessunasoluzione"):
        return [], False
    intervalli = []
    for parte in testo.split("U"):
        punto = re.fullmatch(r"\{([^{};]+)\}", parte)
        if punto:
            # Punto isolato: intervallo degenere chiuso, notazione `{p}`.
            valore = Fraction(punto.group(1))
            intervalli.append((valore, valore, False, False))
            continue
        m = _INTERVALLO_RE.fullmatch(parte)
        if not m:
            raise ValueError(f"intervallo non valido: {parte!r}")
        sx, inizio, fine, dx = m.groups()
        start = None if inizio == "-oo" else Fraction(inizio)
        end = None if fine == "+oo" else Fraction(fine)
        intervalli.append((start, end, sx == "(", dx == ")"))
    return intervalli, False


def _punto_in_intervallo(intervallo) -> Fraction:
    start, end, _, _ = intervallo
    if start is None and end is None:
        return Fraction(0)
    if start is None:
        return end - 1
    if end is None:
        return start + 1
    return (start + end) / 2


def _punti_prova(intervalli) -> Iterable[Fraction]:
    punti = {_punto_in_intervallo(i) for i in intervalli}
    punti.update({Fraction(-100), Fraction(100)})
    ordinati = sorted(intervalli, key=lambda i: (i[0] is not None, i[0] or Fraction(0)))
    for attuale, successivo in zip(ordinati, ordinati[1:]):
        end = attuale[1]
        start = successivo[0]
        if end is not None and start is not None and end < start:
            punti.add((end + start) / 2)
    for start, end, _, _ in intervalli:
        if start is not None:
            punti.add(start)
        if end is not None:
            punti.add(end)
    return punti


def _poli_da_testo(testo: str) -> set[Fraction]:
    """Poli espliciti nelle forme fattorizzate generate dalle famiglie."""
    poli: set[Fraction] = set()
    for m in re.finditer(r"x-\((-?\d+(?:[.,]\d+)?(?:/\d+)?)\)", testo):
        poli.add(Fraction(m.group(1)))
    for m in re.finditer(r"x-(\d+/\d+|\d+)(?!\^)", testo):
        poli.add(Fraction(m.group(1)))
    for m in re.finditer(r"x\^2-(\d+)", testo):
        valore = int(m.group(1))
        radice = math.isqrt(valore)
        if radice * radice == valore:
            poli.update((Fraction(-radice), Fraction(radice)))
    return poli


def verifica_disequazione(dati: dict, risultato: str) -> list[str]:
    testo = dati["disequazione"]
    operatori = ("<=", ">=", "<", ">")
    operatore = next((op for op in operatori if op in testo), None)
    if operatore is None:
        return ["operatore mancante"]
    espressione = testo.split(operatore, 1)[0]
    try:
        raz = parse_rational(espressione)
        intervalli, sempre_vero = _parse_intervalli(risultato)
    except Exception as exc:
        return [f"parsing disequazione: {exc}"]

    def soddisfa(punto: Fraction) -> bool:
        valore = raz.valuta(punto)
        return {
            "<": valore < 0, ">": valore > 0,
            "<=": valore <= 0, ">=": valore >= 0,
        }[operatore]

    def dentro(punto: Fraction) -> bool:
        if sempre_vero:
            return True
        for start, end, aperto_sx, aperto_dx in intervalli:
            if start is not None and (punto < start or (punto == start and aperto_sx)):
                continue
            if end is not None and (punto > end or (punto == end and aperto_dx)):
                continue
            return True
        return False

    poli = _poli_da_testo(espressione)
    for punto in _punti_prova(intervalli):
        if punto in poli:
            continue
        denominatore = Fraction(0)
        potenza = Fraction(1)
        for coeff in raz.d:
            denominatore += coeff * potenza
            potenza *= punto
        if denominatore == 0:
            continue
        if soddisfa(punto) != dentro(punto):
            return [f"segno errato in x={punto}"]
    return []


def verifica_famiglia(dati: dict, risultato: str) -> list[str]:
    famiglia = int(dati["famiglia"])
    if 1 <= famiglia <= 8:
        return verifica_frazioni(dati, risultato)
    if 9 <= famiglia <= 16:
        return verifica_equazione(dati, risultato)
    if 17 <= famiglia <= 25:
        return verifica_disequazione(dati, risultato)
    return [f"famiglia sconosciuta {famiglia}"]
