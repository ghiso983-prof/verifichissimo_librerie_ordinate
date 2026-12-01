"""Svolgimento algebrico: fattorizzazione, radici e disequazioni.

Le funzioni qui raccolte non producono presentazione: restituiscono
strutture matematiche o frammenti testuali usati dai generatori.
"""

import math
from fractions import Fraction

from .calcoli import (
    _coeff_fraction,
    _come_frac,
    _come_polinomio,
    _divisori_interi,
    _mcm_interi,
    _polix_da_coeff_fraction,
    _valuta_coeff_fraction,
    frac,
    polix,
)

def risolvi_disequazione_lineare(coeff_x, termine_noto):
    """Calcola l'insieme soluzione di ax+b>0 senza produrre MathML."""
    a = _come_frac(coeff_x)
    b = _come_frac(termine_noto)
    if a.n == 0:
        return {"tipo": "tutti" if b.segno > 0 and b.n > 0 else "nessuno"}
    return {
        "tipo": "semiretta",
        "operatore": "&gt;" if a.segno > 0 else "&lt;",
        "limite": -b / a,
    }

def _radice_razionale(polinomio):
    """Trova una radice razionale con il teorema delle radici razionali."""
    coefficienti = _coeff_fraction(polinomio)
    grado = len(coefficienti) - 1
    if grado < 1:
        return None

    if coefficienti[0] == 0:
        return Fraction(0)

    denominatore_comune = 1
    for coeff in coefficienti:
        denominatore_comune = _mcm_interi(
            denominatore_comune, coeff.denominator
        )

    interi = [int(c * denominatore_comune) for c in coefficienti]

    divisori_costante = _divisori_interi(interi[0])
    divisori_dominante = _divisori_interi(interi[-1])
    candidati = set()

    for p in divisori_costante:
        for q in divisori_dominante:
            if q:
                candidati.add(Fraction(p, q))
                candidati.add(Fraction(-p, q))

    ordinati = sorted(
        candidati,
        key=lambda r: (-r.denominator, abs(r.numerator), r < 0)
    )

    for candidato in ordinati:
        if _valuta_coeff_fraction(coefficienti, candidato) == 0:
            return candidato

    return None

def _divisione_sintetica(coefficienti, radice):
    """Divide un polinomio per (x-radice)."""
    grado = len(coefficienti) - 1
    if grado < 1:
        return [Fraction(0)], coefficienti[0]

    quoziente = [Fraction(0)] * grado
    quoziente[-1] = coefficienti[-1]

    for indice in range(grado - 2, -1, -1):
        quoziente[indice] = (
            coefficienti[indice + 1]
            + radice * quoziente[indice + 1]
        )

    resto = coefficienti[0] + radice * quoziente[0]
    return quoziente, resto

def _fattori_monic(polinomio):
    """Restituisce i fattori monici scomponibili nei razionali."""
    p = _come_polinomio(polinomio)

    if p.is_zero or p.grado <= 0:
        return []

    coeff = _coeff_fraction(p)
    dominante = coeff[-1]
    monici = [c / dominante for c in coeff]
    monico = _polix_da_coeff_fraction(monici)

    if monico.grado <= 1:
        return [monico]

    radice = _radice_razionale(monico)

    if radice is None:
        return [monico]

    quoziente, resto = _divisione_sintetica(
        _coeff_fraction(monico), radice
    )

    if resto != 0:
        return [monico]

    fattore_lineare = polix([-radice, Fraction(1)])

    return (
        [fattore_lineare]
        + _fattori_monic(_polix_da_coeff_fraction(quoziente))
    )

def _divisione_polix(dividendo, divisore):
    """Divisione euclidea tra polinomi: restituisce quoziente e resto."""
    a = _coeff_fraction(_come_polinomio(dividendo))
    b = _coeff_fraction(_come_polinomio(divisore))

    if all(c == 0 for c in b):
        raise ZeroDivisionError("Divisione per il polinomio nullo.")

    while len(a) > 1 and a[-1] == 0:
        a.pop()

    while len(b) > 1 and b[-1] == 0:
        b.pop()

    if len(a) < len(b):
        return polix([0]), _polix_da_coeff_fraction(a)

    quoziente = [Fraction(0)] * (len(a) - len(b) + 1)
    resto = list(a)
    grado_b = len(b) - 1

    while not (len(resto) == 1 and resto[0] == 0) and len(resto) - 1 >= grado_b:
        grado_r = len(resto) - 1
        shift = grado_r - grado_b
        coeff = resto[-1] / b[-1]
        quoziente[shift] += coeff

        for i, valore in enumerate(b):
            resto[i + shift] -= coeff * valore

        while len(resto) > 1 and resto[-1] == 0:
            resto.pop()

    return (
        _polix_da_coeff_fraction(quoziente),
        _polix_da_coeff_fraction(resto)
    )

def _chiave_monica(polinomio):
    p = _come_polinomio(polinomio)

    if p.is_zero:
        return (Fraction(0),)

    coeff = _coeff_fraction(p)
    dominante = coeff[-1]
    return tuple(c / dominante for c in coeff)

def _formatta_fraction(valore):
    valore = Fraction(valore)
    if valore.denominator == 1:
        return str(valore.numerator)
    return f"{valore.numerator}/{valore.denominator}"

def _estrai_radice_quadrata_intera(n):
    n = int(n)
    if n < 0:
        raise ValueError("Radicando negativo.")

    esterno = 1
    interno = n
    fattore = 2

    while fattore * fattore <= interno:
        quadrato = fattore * fattore
        while interno % quadrato == 0:
            esterno *= fattore
            interno //= quadrato
        fattore += 1

    return esterno, interno

def _radicale_fraction(valore):
    valore = Fraction(valore)

    if valore < 0:
        raise ValueError("Radicando negativo.")

    n = valore.numerator * valore.denominator
    esterno, interno = _estrai_radice_quadrata_intera(n)

    return Fraction(esterno, valore.denominator), interno

def _formatta_coeff_radicale(coeff, radicando):
    coeff = Fraction(coeff)

    if coeff == 0:
        return "0"

    segno = "-" if coeff < 0 else ""
    coeff = abs(coeff)

    if radicando == 1:
        return segno + _formatta_fraction(coeff)

    if coeff == 1:
        parte = f"√{radicando}"
    elif coeff.denominator == 1:
        parte = f"{coeff.numerator}√{radicando}"
    else:
        parte = f"{coeff.numerator}√{radicando}/{coeff.denominator}"

    return segno + parte

def _radice_fraction_se_esatta(valore):
    valore = Fraction(valore)

    if valore < 0:
        return None

    n = math.isqrt(valore.numerator)
    d = math.isqrt(valore.denominator)

    if n * n == valore.numerator and d * d == valore.denominator:
        return Fraction(n, d)

    return None

def _radici_reali_polix(polinomio):
    p = _come_polinomio(polinomio)

    if p.is_zero:
        raise ValueError("Il polinomio nullo non ha un insieme finito di radici.")

    if p.grado == 0:
        return []

    coeff = _coeff_fraction(p)

    if p.grado == 1:
        return [-coeff[0] / coeff[1]]

    if p.grado != 2:
        raise ValueError(
            "Il calcolo delle radici reali è previsto per polinomi di grado massimo 2."
        )

    a, b, c = coeff[2], coeff[1], coeff[0]

    b_m = b / a
    c_m = c / a
    delta = b_m * b_m - 4 * c_m

    if delta < 0:
        return []

    radice_delta = _radice_fraction_se_esatta(delta)

    if radice_delta is not None:
        r1 = (-b_m - radice_delta) / 2
        r2 = (-b_m + radice_delta) / 2
        return [r1] if r1 == r2 else [r1, r2]

    coeff_rad, radicando = _radicale_fraction(delta)

    if b_m == 0:
        valore = coeff_rad / 2
        positivo = _formatta_coeff_radicale(valore, radicando)
        return ["-" + positivo, positivo]

    parte_comune = _formatta_fraction(-b_m)
    radicale = _formatta_coeff_radicale(coeff_rad, radicando)

    return [
        f"({parte_comune}-{radicale})/2",
        f"({parte_comune}+{radicale})/2"
    ]

def _fattorizza_denominatore(fattori_denominatore):
    """Restituisce coefficiente scalare e fattori monici razionali."""
    coefficiente = Fraction(1)
    fattori = []

    for fattore in fattori_denominatore:
        if fattore.is_zero:
            raise ZeroDivisionError(
                "Il denominatore della frazione algebrica non può essere nullo."
            )

        coeff = _coeff_fraction(fattore)[-1]
        coefficiente *= coeff
        fattori.extend(_fattori_monic(fattore))

    return coefficiente, fattori

def _chiavi_conteggio(fattori):
    conteggi = {}
    rappresentanti = {}

    for fattore in fattori:
        chiave = _chiave_monica(fattore)
        conteggi[chiave] = conteggi.get(chiave, 0) + 1
        rappresentanti[chiave] = _polix_da_coeff_fraction(chiave)

    return conteggi, rappresentanti

__all__ = ["risolvi_disequazione_lineare"]
