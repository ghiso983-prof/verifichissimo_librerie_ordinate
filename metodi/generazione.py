"""Generazione casuale di numeri, coefficienti e operatori.

Le funzioni usano il modulo standard ``random`` e restituiscono oggetti
``frac`` o valori primitivi pronti per i generatori di esercizi.
"""

import random

from .calcoli import _as_fraction, _come_frac, frac

def rr():
    """Restituisce un intero casuale non nullo tra -9 e 9."""
    valore = random.randint(1, 9)
    return valore if random.randint(0, 1) else -valore

def ran():
    """Restituisce un intero casuale tra -9 e 9 sotto forma di frac."""
    return frac(rr(), 1)

def rnum(a, b):
    """Restituisce un intero casuale con segno e modulo compreso tra a e b."""
    minimo, massimo = sorted((abs(int(a)), abs(int(b))))
    if minimo < 0:
        minimo = 0
    valore = random.randint(minimo, massimo)
    if valore == 0:
        return 0
    return valore if random.randint(0, 1) else -valore

def geso(somma_desiderata, numero_termini):
    """Genera n interi non nulli tra -9 e 9 con somma esattamente assegnata.

    La costruzione è finita: non usa cicli di tentativi potenzialmente infiniti.
    Solleva ValueError se la somma richiesta è fuori dall'intervallo possibile.
    """
    n = int(numero_termini)
    totale = _as_fraction(somma_desiderata)
    if totale.denominator != 1:
        raise ValueError("La somma desiderata deve essere un numero intero.")
    totale = int(totale)

    if n < 2:
        raise ValueError("Servono almeno due termini.")
    if abs(totale) > 9 * n:
        raise ValueError(f"La somma {totale} non è ottenibile con {n} termini tra -9 e 9.")

    possibili = [i for i in range(-9, 10) if i != 0]
    valori = []
    residuo = totale

    for _ in range(n - 2):
        if residuo > 18:
            scelto = 9
        elif residuo < -18:
            scelto = -9
        else:
            candidati = [v for v in possibili if -18 <= residuo - v <= 18]
            scelto = random.choice(candidati)
        valori.append(scelto)
        residuo -= scelto

    coppie = [(a, b) for a in possibili for b in possibili if a + b == residuo]
    if not coppie:
        raise RuntimeError("Non è stato possibile costruire gli ultimi due termini.")

    ultimo1, ultimo2 = random.choice(coppie)
    valori.extend([ultimo1, ultimo2])
    random.shuffle(valori)
    return [frac(v, 1) for v in valori]

def dividi(lista, n):
    """Divide una lista in due parti e cambia segno agli elementi della seconda."""
    n = int(n)
    if n < 0 or n > len(lista):
        raise ValueError("Il punto di divisione deve essere compreso nella lista.")
    return [list(lista[:n]), [-_come_frac(val) for val in lista[n:]]]

def oper():
    """Restituisce casualmente uno dei quattro operatori di disequazione."""
    return random.choice(["&lt;", "&gt;", "&le;", "&ge;"])

def operinv(operatore):
    """Inverte il verso di una disequazione."""
    inversi = {
        "&gt;": "&lt;",
        "&ge;": "&le;",
        "&lt;": "&gt;",
        "&le;": "&ge;",
    }
    try:
        return inversi[operatore]
    except KeyError as exc:
        raise ValueError(f"Operatore di disequazione non riconosciuto: {operatore}") from exc

def op():
    """Alias storico di oper()."""
    return oper()

def frs():
    """Frazione casuale pari a +1 oppure -1."""
    return frac(1 if random.randint(0, 1) else -1, 1)

def fracas(a, b):
    """Intero casuale con segno, restituito come frac."""
    return frac(rnum(a, b), 1)

def rnfr(a, b):
    """Frazione intera casuale, senza imporre il segno."""
    return frac(random.randint(a, b), 1)

__all__ = ['rr', 'ran', 'rnum', 'geso', 'dividi', 'oper', 'operinv', 'op', 'frs', 'fracas', 'rnfr']
