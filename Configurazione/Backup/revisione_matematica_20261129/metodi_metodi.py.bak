"""Libreria di funzioni matematiche e di formattazione MathML.

Il modulo raccoglie gli strumenti condivisi dai generatori di esercizi.
Non genera autonomamente file HTML.

Polinomi in x
-------------
La classe ``polix`` memorizza i coefficienti in ordine crescente:

    polix([a0, a1, a2])  <=>  a2*x**2 + a1*x + a0

I coefficienti sono oggetti ``frac``. La classe normalizza automaticamente
il polinomio, supporta le operazioni algebriche e permette di analizzare
espressioni testuali con ``polix.da_espressione(...)``.
"""

import math
import random
import re
from fractions import Fraction


# ---------------------------------------------------------------------------
# Costanti condivise
# ---------------------------------------------------------------------------

macs = 10
nmax = 30
lettere = ["a", "b", "c", "x", "y", "z"]
nprimi = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59]


# ---------------------------------------------------------------------------
# Frazioni esatte
# ---------------------------------------------------------------------------


def _as_fraction(valore):
    """Converte un numero supportato in fractions.Fraction senza approssimare."""
    if isinstance(valore, frac):
        return Fraction(valore.segno * valore.n, valore.d)
    if isinstance(valore, Fraction):
        return valore
    if isinstance(valore, bool):
        return Fraction(int(valore), 1)
    if isinstance(valore, int):
        return Fraction(valore, 1)
    if isinstance(valore, float):
        return Fraction(str(valore))
    if isinstance(valore, str):
        return Fraction(valore.replace(",", "."))
    raise TypeError(f"Tipo numerico non supportato: {type(valore).__name__}")


def _interi_da_valore(valore):
    """Restituisce (numeratore, denominatore) interi senza ridurre.

    A differenza di ``_as_fraction``, questa funzione non semplifica:
    ``frac(2, 4)`` resta ``(2, 4)``. È usata solo per costruire le frazioni,
    non per i confronti numerici.
    """
    if isinstance(valore, frac):
        return valore.segno * valore.n, valore.d
    if isinstance(valore, Fraction):
        return valore.numerator, valore.denominator
    if isinstance(valore, bool):
        return int(valore), 1
    if isinstance(valore, int):
        return valore, 1
    if isinstance(valore, float):
        frazione = Fraction(str(valore))
        return frazione.numerator, frazione.denominator
    if isinstance(valore, str):
        frazione = Fraction(valore.replace(",", "."))
        return frazione.numerator, frazione.denominator
    raise TypeError(f"Tipo numerico non supportato: {type(valore).__name__}")


def _segno_n_d(valore):
    """Restituisce (segno, numeratore positivo, denominatore positivo)."""
    numeratore, denominatore = _interi_da_valore(valore)
    segno = -1 if numeratore < 0 else 1
    return segno, abs(int(numeratore)), abs(int(denominatore))


def mcd(n1, n2):
    """Massimo comune divisore non negativo di due interi."""
    n1 = int(n1)
    n2 = int(n2)
    risultato = math.gcd(n1, n2)
    return risultato if risultato != 0 else 1


class frac:
    """Frazione esatta che conserva numeratore e denominatore originali.

    ``n`` è il numeratore positivo, ``d`` il denominatore positivo e ``segno``
    vale 1 oppure -1. A differenza della versione storica, la costruzione non
    riduce la frazione: ``frac(2, 4)`` resta ``2/4``.

    ``semplifica()`` usa il massimo comune divisore, cioè lo stesso
    algoritmo prima applicato automaticamente, ma restituisce una **nuova**
    frazione e non modifica l'istanza, coerentemente con
    ``FrazioneAlgebrica.semplifica()``.

    Gli attributi ``m``, ``ms`` e ``msp`` sono frammenti MathML:

    - ``m``: valore senza segno;
    - ``ms``: valore con segno esplicito;
    - ``msp``: valore con il solo eventuale segno meno.
    """

    __hash__ = None

    def __init__(self, n, d=1):
        numeratore_n, denominatore_n = _interi_da_valore(n)
        numeratore_d, denominatore_d = _interi_da_valore(d)

        if numeratore_d == 0 or denominatore_d == 0:
            raise ZeroDivisionError("Il denominatore di una frazione non può essere zero.")

        numeratore = numeratore_n * denominatore_d
        denominatore = denominatore_n * numeratore_d
        if denominatore < 0:
            numeratore = -numeratore
            denominatore = -denominatore

        self.n = abs(int(numeratore))
        self.d = int(denominatore)
        self.segno = -1 if numeratore < 0 else 1

        if self.n == 0:
            self.d = 1
            self.segno = 1

        self._semplificazione = None
        self._imposta_rappresentazioni()

    def _imposta_rappresentazioni(self):
        """Ricalcola le rappresentazioni testuali e MathML della frazione."""
        if self.d == 1:
            nome = str(self.n)
            tex = str(self.n)
            self.m = f"<mn>{self.n}</mn>"
        else:
            nome = f"{self.n}/{self.d}"
            tex = (
                "<span class='fr'><span>" + str(self.n)
                + "</span><span class='fd'>" + str(self.d)
                + "</span></span>"
            )
            self.m = f"<mfrac><mn>{self.n}</mn><mn>{self.d}</mn></mfrac>"

        if self.n == 0:
            self.m = "<mn>0</mn>"

        simbolo = "&minus;" if self.segno < 0 else "+"
        self.val = simbolo + nome
        self.vale = ("&minus;" if self.segno < 0 else "") + nome
        self.t = simbolo + tex
        self.ts = ("&minus;" if self.segno < 0 else "") + tex
        self.ms = f"<mo>{simbolo}</mo>" + self.m
        self.msp = ("<mo>&minus;</mo>" if self.segno < 0 else "") + self.m

    def _frazione(self):
        return Fraction(self.segno * self.n, self.d)

    @classmethod
    def _da_fraction(cls, valore):
        valore = Fraction(valore)
        return cls(valore.numerator, valore.denominator)

    def semplifica(self):
        """Restituisce una nuova frazione ridotta; non modifica ``self``.

        Usa ``mcd``, lo stesso algoritmo di riduzione impiegato
        automaticamente dalla versione storica durante la creazione.
        La nuova istanza conserva i dati della semplificazione, così le
        librerie possono produrre la rappresentazione con i termini barrati.
        """
        divisore = mcd(self.n, self.d)
        nuovo_n = self.n // divisore
        nuovo_d = self.d // divisore
        risultato = frac(self.segno * nuovo_n, nuovo_d)
        risultato._semplificazione = {
            "n": self.n,
            "d": self.d,
            "n_nuovo": nuovo_n,
            "d_nuovo": nuovo_d,
            "divisore": divisore,
            "segno": self.segno,
        }
        return risultato

    def m_semplificazione(self, lato_n="destra", lato_d="destra"):
        """MathML della frazione con i termini originari barrati.

        Disponibile solo sulle frazioni ottenute da ``semplifica()``.
        Negli apici/pedici compare il risultato della divisione, non il
        divisore. ``lato_n`` e ``lato_d`` accettano ``destra`` o ``sinistra``.
        """
        info = self._semplificazione
        if not info:
            return self.m
        return frazione_annotata(
            info["n"],
            info["d"],
            info["n_nuovo"],
            info["d_nuovo"],
            lato_n=lato_n,
            lato_d=lato_d,
        )

    def abs(self):
        return frac(self.n, self.d)

    def rad_sem(self):
        """Restituisce [fattore esterno, radicando] per la radice semplificata."""
        if self.segno < 0:
            raise ValueError("La radice quadrata reale di una frazione negativa non è definita.")
        nn = semplifica_radice(self.n)
        dd = semplifica_radice(self.d)
        return [frac(nn[0], dd[0]), frac(nn[1], dd[1])]

    def radic(self):
        return self.segno >= 0 and radicabile(self.n) and radicabile(self.d)

    def pot(self, n):
        return self ** n

    def __add__(self, altro):
        try:
            segno2, n2, d2 = _segno_n_d(altro)
        except TypeError:
            return NotImplemented
        numeratore = self.segno * self.n * d2 + segno2 * n2 * self.d
        return frac(numeratore, self.d * d2)

    def __radd__(self, altro):
        return self + altro

    def __sub__(self, altro):
        try:
            segno2, n2, d2 = _segno_n_d(altro)
        except TypeError:
            return NotImplemented
        numeratore = self.segno * self.n * d2 - segno2 * n2 * self.d
        return frac(numeratore, self.d * d2)

    def __rsub__(self, altro):
        try:
            segno2, n2, d2 = _segno_n_d(altro)
        except TypeError:
            return NotImplemented
        numeratore = segno2 * n2 * self.d - self.segno * self.n * d2
        return frac(numeratore, d2 * self.d)

    def __mul__(self, altro):
        try:
            segno2, n2, d2 = _segno_n_d(altro)
        except TypeError:
            return NotImplemented
        numeratore = self.segno * segno2 * self.n * n2
        return frac(numeratore, self.d * d2)

    def __rmul__(self, altro):
        return self * altro

    def __truediv__(self, altro):
        try:
            segno2, n2, d2 = _segno_n_d(altro)
        except TypeError:
            return NotImplemented
        if n2 == 0:
            raise ZeroDivisionError("Divisione per zero.")
        numeratore = self.segno * segno2 * self.n * d2
        return frac(numeratore, self.d * n2)

    def __rtruediv__(self, altro):
        if self.n == 0:
            raise ZeroDivisionError("Divisione per zero.")
        try:
            segno2, n2, d2 = _segno_n_d(altro)
        except TypeError:
            return NotImplemented
        numeratore = segno2 * n2 * self.d
        return frac(numeratore, self.segno * self.n)

    def __div__(self, altro):
        return self.__truediv__(altro)

    def __neg__(self):
        return frac(-self.segno * self.n, self.d)

    def __pos__(self):
        return frac(self.segno * self.n, self.d)

    def __abs__(self):
        return self.abs()

    def __pow__(self, esponente):
        if not isinstance(esponente, int):
            raise TypeError("L'esponente di una frazione deve essere un intero.")
        if esponente < 0 and self.n == 0:
            raise ZeroDivisionError("Zero non può essere elevato a un esponente negativo.")
        if esponente >= 0:
            return frac((self.segno * self.n) ** esponente, self.d ** esponente)
        k = -esponente
        segno = self.segno if k % 2 else 1
        return frac(segno * self.d ** k, self.n ** k)

    def __eq__(self, altro):
        try:
            return self._frazione() == _as_fraction(altro)
        except (TypeError, ValueError, ZeroDivisionError):
            return False

    def __lt__(self, altro):
        return self._frazione() < _as_fraction(altro)

    def __le__(self, altro):
        return self._frazione() <= _as_fraction(altro)

    def __gt__(self, altro):
        return self._frazione() > _as_fraction(altro)

    def __ge__(self, altro):
        return self._frazione() >= _as_fraction(altro)

    def __float__(self):
        return float(self._frazione())

    def __int__(self):
        return int(self._frazione())

    def __bool__(self):
        return self.n != 0

    def __str__(self):
        if self.d == 1:
            return str(-self.n if self.segno < 0 else self.n)
        return f"{'-' if self.segno < 0 else ''}{self.n}/{self.d}"

    def __repr__(self):
        return f"frac({self.segno * self.n}, {self.d})"


# ---------------------------------------------------------------------------
# Radici e funzioni di supporto per frac
# ---------------------------------------------------------------------------


def radicabile(n):
    """Restituisce True se n è un quadrato perfetto non negativo."""
    if not isinstance(n, int) or n < 0:
        return False
    radice = math.isqrt(n)
    return radice * radice == n


def semplifica_radice(n):
    """Restituisce [fattore esterno, radicando] per sqrt(n), con n >= 0."""
    if not isinstance(n, int) or n < 0:
        raise ValueError("Il radicando deve essere un intero non negativo.")
    if n == 0:
        return [1, 0]

    esterno = 1
    interno = n
    for candidato in range(math.isqrt(interno), 1, -1):
        quadrato = candidato * candidato
        while interno % quadrato == 0:
            esterno *= candidato
            interno //= quadrato
    return [esterno, interno]


def inv(f):
    """Restituisce la frazione reciproca."""
    f = _come_frac(f)
    if f.n == 0:
        raise ZeroDivisionError("Non si può invertire una frazione nulla.")
    return frac(f.segno * f.d, f.n)


def frin(n):
    """Crea la frazione intera n/1."""
    return frac(n, 1)


def _come_frac(valore):
    if isinstance(valore, frac):
        return valore
    return frac(valore, 1)


# ---------------------------------------------------------------------------
# Funzioni MathML generiche
# ---------------------------------------------------------------------------


def mn(a):
    return "<mn>" + str(a) + "</mn>"


def mo(a):
    return "<mo>" + str(a) + "</mo>"


def mi(a):
    return "<mi>" + str(a) + "</mi>"


def riga(a):
    return "<mrow>" + str(a) + "</mrow>"


def mat(a):
    return "<math>" + str(a) + "</math>"


def normalizza_matematica_html(contenuto):
    """Converte le graffe MathML storiche in forme compatibili con i browser."""
    testo = "" if contenuto is None else str(contenuto)
    testo = testo.replace(
        "<mfenced open='{' close=''><mtable>",
        "<mo>{</mo><mtable>",
    )
    testo = testo.replace(
        '<mfenced open="{" close=""><mtable>',
        "<mo>{</mo><mtable>",
    )
    testo = testo.replace("</mtable></mfenced></mrow>", "</mtable></mrow>")
    testo = re.sub(
        r"<mfenced(?:\s[^>]*)?>",
        "<mo>(</mo>",
        testo,
    )
    testo = testo.replace("</mfenced>", "<mo>)</mo>")
    return testo




def parentesi(a):
    """Racchiude il contenuto tra parentesi tonde normali (non stretchy),
    evitando parentesi enormi con testo non centrato."""
    return "<mo>(</mo>" + str(a) + "<mo>)</mo>"


def potenza(a, n):
    """Scrive a^n; n può essere già MathML oppure un numero semplice."""
    esponente = str(n)
    if not esponente.lstrip().startswith("<"):
        esponente = mn(esponente)
    return "<msup>" + str(a) + esponente + "</msup>"


def potenza2(a, n):
    """Alias flessibile di potenza(), mantenuto per compatibilità."""
    return potenza(a, n)


def frazione(n, d):
    return "<mfrac>" + str(n) + str(d) + "</mfrac>"


LATI_ANNOTAZIONE = ("destra", "sinistra")


def _controlla_lato(lato):
    lato = str(lato).casefold()
    if lato not in LATI_ANNOTAZIONE:
        raise ValueError("Il lato deve essere 'destra' oppure 'sinistra'.")
    return lato


def numero_semplificato(valore, risultato, tipo="apice", lato="destra"):
    """MathML di un numero barrato con il risultato della divisione.

    ``tipo`` è ``apice`` per un numeratore o ``pedice`` per un denominatore.
    ``risultato`` è il valore dopo la divisione (per 12/6 → 2), non il
    divisore (6). Il lato può essere indipendentemente ``destra`` o
    ``sinistra``; per la sinistra si usa ``mmultiscripts`` con
    ``mprescripts``, compatibile con Qt WebEngine.

    La barra diagonale è disegnata con un overlay CSS dentro ``mtext``:
    Qt WebEngine riconosce ``menclose`` ma non ne disegna la cancellazione,
    quindi il solo ``menclose`` lascerebbe il numero apparentemente pulito.
    """
    tipo = str(tipo).casefold()
    if tipo not in ("apice", "pedice"):
        raise ValueError("Il tipo deve essere 'apice' oppure 'pedice'.")
    lato = _controlla_lato(lato)

    base = (
        "<mtext><span style='display:inline-block;position:relative;"
        "padding:0 2px;'>"
        f"{valore}"
        "<span class='barra-semplificazione' style='position:absolute;"
        "left:-1px;right:-1px;top:52%;height:2px;background:black;"
        "transform:rotate(-24deg);transform-origin:center;"
        "pointer-events:none;'></span>"
        "</span></mtext>"
    )
    esito = mn(risultato)

    if lato == "destra":
        if tipo == "apice":
            return f"<msup>{base}{esito}</msup>"
        return f"<msub>{base}{esito}</msub>"

    if tipo == "apice":
        return (
            f"<mmultiscripts>{base}<none/><none/>"
            f"<mprescripts/><none/>{esito}</mmultiscripts>"
        )
    return (
        f"<mmultiscripts>{base}<none/><none/>"
        f"<mprescripts/>{esito}<none/></mmultiscripts>"
    )


def frazione_annotata(
    n,
    d,
    n_risultato=None,
    d_risultato=None,
    lato_n="destra",
    lato_d="destra",
):
    """Frazione MathML con annotazioni indipendenti su numeratore e denominatore."""
    numeratore = (
        mn(n) if n_risultato is None
        else numero_semplificato(n, n_risultato, "apice", lato_n)
    )
    denominatore = (
        mn(d) if d_risultato is None
        else numero_semplificato(d, d_risultato, "pedice", lato_d)
    )
    return frazione(numeratore, denominatore)


def semplifica_termini_incrociati(primo, secondo, divisore):
    """Divide entrambi i termini per ``divisore``.

    Restituisce la coppia di valori dopo la cancellazione. La coppia è
    indivisibile: non è possibile alterare un solo termine senza l'altro,
    così la cancellazione resta matematicamente equivalente.
    """
    divisore = int(divisore)
    if divisore <= 0:
        raise ValueError("Il divisore deve essere positivo.")
    primo = int(primo)
    secondo = int(secondo)
    if primo % divisore or secondo % divisore:
        raise ValueError("Entrambi i termini devono essere divisibili per il divisore.")
    return primo // divisore, secondo // divisore


def prodotto_annotato(parti, risultato=None, operatore="×"):
    """Compose in una riga MathML più frazioni annotate, con risultato finale."""
    testo = mo(operatore).join(str(parte) for parte in parti)
    if risultato is not None:
        testo += mo("=") + str(getattr(risultato, "m", risultato))
    return riga(testo)


def ugu(a, b):
    return riga(a) + mo("=") + riga(b)


def radice(indice, radicando):
    return "<mroot>" + str(radicando) + str(indice) + "</mroot>"


def radiceq(radicando):
    return "<msqrt>" + str(radicando) + "</msqrt>"


def spazio():
    return "<span class='bianco'></span>"


def span(a):
    return "<span class='dimi2'>" + str(a) + "</span>"


def logb(base, argomento):
    """Scrive un logaritmo in base assegnata."""
    return "<msub>" + mo("log") + mn(str(base)) + "</msub>" + parentesi(riga(argomento))


def l(n):
    lettere_esercizi = ["a", "b", "c", "d", "e"]
    return " " + lettere_esercizi[n] + ") "


# ---------------------------------------------------------------------------
# Scrittura dei monomi e dei binomi
# ---------------------------------------------------------------------------


def _scrivi_monomio(num, lettera="", grado=0, aggiungi_piu=False):
    coeff = _come_frac(num)
    if coeff.n == 0:
        return ""

    segno = mo("&minus;") if coeff.segno < 0 else (mo("+") if aggiungi_piu else "")
    ha_parte_letterale = bool(lettera) and grado > 0

    if ha_parte_letterale and coeff.n == 1 and coeff.d == 1:
        coefficiente = ""
    else:
        coefficiente = coeff.m

    if not ha_parte_letterale:
        parte_letterale = ""
    elif grado == 1:
        parte_letterale = mi(lettera)
    else:
        parte_letterale = potenza(mi(lettera), mn(str(grado)))

    return segno + coefficiente + parte_letterale


def smono(num, let, pot):
    """Scrive un monomio mostrando il segno + oppure - anche se positivo."""
    return _scrivi_monomio(num, let, pot, aggiungi_piu=True)


def smono1(num, let, pot):
    """Scrive un monomio senza il + iniziale, mantenendo l'eventuale meno."""
    return _scrivi_monomio(num, let, pot, aggiungi_piu=False)


def bi(coeff_x, termine_noto):
    """Scrive ax+b in una riga MathML, senza + iniziale."""
    a = _come_frac(coeff_x)
    b = _come_frac(termine_noto)
    if a.n == 0:
        return riga(smono1(b, "", 0))
    return riga(smono1(a, "x", 1) + smono(b, "", 0))


def bi2(coeff_x, termine_noto):
    """Scrive ax+b mostrando anche il + iniziale del termine in x."""
    a = _come_frac(coeff_x)
    b = _come_frac(termine_noto)
    if a.n == 0:
        return riga(smono1(b, "", 0))
    return riga(smono(a, "x", 1) + smono(b, "", 0))


# ---------------------------------------------------------------------------
# Generazione di numeri e coefficienti per gli esercizi
# ---------------------------------------------------------------------------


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


def soluzioni(coeff_x, termine_noto):
    """Risoluzione MathML di coeff_x*x + termine_noto > 0."""
    a = _come_frac(coeff_x)
    b = _come_frac(termine_noto)
    insieme_reali = "<mi mathvariant='double-struck'>R</mi>"

    if a.n == 0:
        if b.n > 0 and b.segno > 0:
            return mi("x") + mo("&isin;") + insieme_reali
        return mi("x") + mo("&notin;") + insieme_reali

    verso = "&gt;" if a.segno > 0 else "&lt;"
    risultato = (-b / a).msp
    return mi("x") + mo(verso) + riga(risultato)


def scrivisegno(segno, dove):
    return mo("+") if int(segno) * int(dove) == 1 else mo("&minus;")


def frs():
    """Frazione casuale pari a +1 oppure -1."""
    return frac(1 if random.randint(0, 1) else -1, 1)


def fracas(a, b):
    """Intero casuale con segno, restituito come frac."""
    return frac(rnum(a, b), 1)


def rnfr(a, b):
    """Frazione intera casuale, senza imporre il segno."""
    return frac(random.randint(a, b), 1)


# ---------------------------------------------------------------------------
# Notazione scientifica e grandezze fisiche
# ---------------------------------------------------------------------------


def sci(n):
    """Restituisce [mantissa, esponente] in notazione scientifica."""
    valore = float(n)
    if not math.isfinite(valore):
        raise ValueError("La notazione scientifica richiede un numero finito.")
    if valore == 0:
        return [0, 0]

    esponente = int(math.floor(math.log10(abs(valore))))
    mantissa = valore / (10 ** esponente)

    # Corregge eventuali scarti numerici ai bordi dovuti ai float.
    if abs(mantissa) >= 10:
        mantissa /= 10
        esponente += 1
    elif abs(mantissa) < 1:
        mantissa *= 10
        esponente -= 1
    return [mantissa, esponente]


def scr_sci(val, po):
    mantissa = round(val, 2)
    esponente = po

    # Corregge la mantissa se l'arrotondamento la porta a 10
    if abs(mantissa) >= 10:
        mantissa /= 10
        esponente += 1

    coefficiente = mn(f"{mantissa:.2f}")

    if esponente == 0:
        return coefficiente

    if esponente == 1:
        return coefficiente + mo("&middot;") + mn("10")

    return coefficiente + mo("&middot;") + potenza(
        mn("10"), mn(str(esponente))
    )


class grand:
    """Grandezza fisica con valore numerico ed esponenti delle unità SI.

    Il vettore delle unità segue l'ordine [m, Kg, s, K, A].
    """

    _unita = ["m", "Kg", "s", "K", "A"]

    def __init__(self, val, u):
        self.val = val
        vettore = list(u)
        if len(vettore) > len(self._unita):
            raise ValueError("Il vettore delle unità deve avere al massimo cinque elementi.")
        self.u = vettore + [0] * (len(self._unita) - len(vettore))

        self.sc, self.po = sci(self.val)
        numeratore = ""
        denominatore = ""
        ha_positivi = any(i > 0 for i in self.u)
        ha_negativi = any(i < 0 for i in self.u)

        for esponente, unita in zip(self.u, self._unita):
            if esponente > 0:
                numeratore += mi(unita) if esponente == 1 else potenza(mi(unita), mn(str(esponente)))
            elif esponente < 0:
                valore = abs(esponente)
                denominatore += mi(unita) if valore == 1 else potenza(mi(unita), mn(str(valore)))

        if ha_negativi and ha_positivi:
            self.uni = frazione(riga(numeratore), riga(denominatore))
        elif ha_negativi:
            self.uni = frazione(riga(mn("1")), riga(denominatore))
        elif ha_positivi:
            self.uni = riga(numeratore)
        else:
            self.uni = ""

        self.scrivi = mn(str(self.val)) + self.uni
        self.sci = scr_sci(self.sc, self.po) + self.uni

    def __add__(self, altra):
        if not isinstance(altra, grand):
            return NotImplemented
        if self.u != altra.u:
            raise ValueError("Non si possono sommare grandezze con unità diverse.")
        return grand(self.val + altra.val, self.u)

    def __sub__(self, altra):
        if not isinstance(altra, grand):
            return NotImplemented
        if self.u != altra.u:
            raise ValueError("Non si possono sottrarre grandezze con unità diverse.")
        return grand(self.val - altra.val, self.u)


# ---------------------------------------------------------------------------
# Polinomi in x
# ---------------------------------------------------------------------------


def _come_polinomio(valore):
    if isinstance(valore, polix):
        return valore
    if isinstance(valore, (frac, Fraction, int, float)):
        return polix([_come_frac(valore)])
    raise TypeError(f"Non posso convertire {type(valore).__name__} in un polinomio.")


class polix:
    """Polinomio in x con coefficienti frazionari esatti.

    I coefficienti sono memorizzati dal termine noto al coefficiente di grado
    massimo. Per esempio ``polix([-4, 5, -2, 3])`` rappresenta
    ``3*x**3 - 2*x**2 + 5*x - 4``.
    """

    __hash__ = None

    def __init__(self, p):
        if isinstance(p, polix):
            coefficienti = list(p.p)
        elif isinstance(p, (frac, Fraction, int, float)):
            coefficienti = [_come_frac(p)]
        else:
            coefficienti = [_come_frac(c) for c in p]

        if not coefficienti:
            coefficienti = [frac(0, 1)]

        while len(coefficienti) > 1 and coefficienti[-1].n == 0:
            coefficienti.pop()

        self.p = coefficienti

    @property
    def grado(self):
        return -1 if self.is_zero else len(self.p) - 1

    @property
    def is_zero(self):
        return len(self.p) == 1 and self.p[0].n == 0

    @property
    def coefficiente_dominante(self):
        return self.p[-1]

    def scrivi(self):
        termini = []
        for grado in range(self.grado, -1, -1):
            coeff = self.p[grado]
            if coeff.n == 0:
                continue
            if not termini:
                termini.append(smono1(coeff, "x", grado))
            else:
                termini.append(smono(coeff, "x", grado))
        return "".join(termini) if termini else mn("0")

    def scrivip(self):
        """Alias storico di scrivi(): non aggiunge un + iniziale."""
        return self.scrivi()

    def espressione(self):
        """Restituisce una rappresentazione testuale leggibile del polinomio."""
        termini = []
        for grado in range(self.grado, -1, -1):
            coeff = self.p[grado]
            if coeff.n == 0:
                continue
            segno = "-" if coeff.segno < 0 else "+"
            if grado > 0 and coeff.n == 1 and coeff.d == 1:
                valore = ""
            elif coeff.d == 1:
                valore = str(coeff.n)
            else:
                valore = f"{coeff.n}/{coeff.d}"
            if grado == 1:
                parte = valore + "x"
            elif grado > 1:
                parte = valore + f"x^{grado}"
            else:
                parte = valore
            if not termini:
                termini.append(("-" if coeff.segno < 0 else "") + parte)
            else:
                termini.append(segno + parte)
        return "".join(termini) if termini else "0"

    def __len__(self):
        return len(self.p)
    
    def scomponi(self):
        """Restituisce fattori con coefficienti razionali."""
        if self.is_zero or self.grado <= 0:
            return [polix(self)]
        fattori = _fattori_monic(self)
        fattori[0] = fattori[0] * self.coefficiente_dominante
        return fattori

    def dividi(self, altro):
        """Restituisce quoziente e resto della divisione tra polinomi."""
        return _divisione_polix(self, _come_polinomio(altro))

    def radici_reali(self):
        """Radici reali esatte per polinomi di grado 1 o 2."""
        return _radici_reali_polix(self)

    def __iter__(self):
        return iter(self.p)

    def __getitem__(self, indice):
        return self.p[indice]

    def __bool__(self):
        return not self.is_zero

    def __repr__(self):
        return f"polix([{', '.join(repr(c) for c in self.p)}])"

    def __str__(self):
        return self.espressione()

    def __eq__(self, altro):
        try:
            altro = _come_polinomio(altro)
        except TypeError:
            return False
        return len(self.p) == len(altro.p) and all(a == b for a, b in zip(self.p, altro.p))

    def __add__(self, altro):
        if isinstance(altro, FrazioneAlgebrica):
            return altro + self
        altro = _come_polinomio(altro)
        lunghezza = max(len(self.p), len(altro.p))
        risultato = []
        for i in range(lunghezza):
            a = self.p[i] if i < len(self.p) else frac(0, 1)
            b = altro.p[i] if i < len(altro.p) else frac(0, 1)
            risultato.append(a + b)
        return polix(risultato)

    def __radd__(self, altro):
        return self + altro

    def __sub__(self, altro):
        if isinstance(altro, FrazioneAlgebrica):
            return FrazioneAlgebrica(self, 1) - altro
        altro = _come_polinomio(altro)
        lunghezza = max(len(self.p), len(altro.p))
        risultato = []
        for i in range(lunghezza):
            a = self.p[i] if i < len(self.p) else frac(0, 1)
            b = altro.p[i] if i < len(altro.p) else frac(0, 1)
            risultato.append(a - b)
        return polix(risultato)

    def __rsub__(self, altro):
        return _come_polinomio(altro) - self

    def __neg__(self):
        return polix([-c for c in self.p])

    def __pos__(self):
        return polix(self.p)

    def __mul__(self, altro):
        if isinstance(altro, FrazioneAlgebrica):
            return altro * self
        if isinstance(altro, (frac, Fraction, int, float)):
            scalare = _come_frac(altro)
            return polix([c * scalare for c in self.p])

        altro = _come_polinomio(altro)
        if self.is_zero or altro.is_zero:
            return polix([frac(0, 1)])

        risultato = [frac(0, 1) for _ in range(len(self.p) + len(altro.p) - 1)]
        for i, a in enumerate(self.p):
            for j, b in enumerate(altro.p):
                risultato[i + j] = risultato[i + j] + a * b
        return polix(risultato)

    def __rmul__(self, altro):
        return self * altro

    def __truediv__(self, altro):
        if isinstance(altro, FrazioneAlgebrica):
            return FrazioneAlgebrica(self, 1) / altro

        if isinstance(altro, polix):
            if altro.is_zero:
                raise ZeroDivisionError("Divisione per il polinomio nullo.")
            if altro.grado == 0:
                scalare = altro.p[0]
                return polix([c / scalare for c in self.p])
            return FrazioneAlgebrica(self, altro)

        scalare = _come_frac(altro)
        if scalare.n == 0:
            raise ZeroDivisionError("Divisione per zero.")
        return polix([c / scalare for c in self.p])

    def __rtruediv__(self, altro):
        if self.is_zero:
            raise ZeroDivisionError("Divisione per il polinomio nullo.")
        numeratore = _come_polinomio(altro)
        if self.grado == 0:
            return numeratore / self.p[0]
        return FrazioneAlgebrica(numeratore, self)

    def __pow__(self, esponente):
        if not isinstance(esponente, int):
            raise TypeError("L'esponente di un polinomio deve essere un intero.")
        if esponente < 0:
            if self.is_zero:
                raise ZeroDivisionError("Il polinomio nullo non ammette potenze negative.")
            if self.grado == 0:
                return polix([frac(1, 1) / self.p[0] ** (-esponente)])
            return FrazioneAlgebrica(polix([frac(1, 1)]), self ** (-esponente))

        risultato = polix([frac(1, 1)])
        base = polix(self)
        pot = esponente
        while pot:
            if pot % 2:
                risultato = risultato * base
            pot //= 2
            if pot:
                base = base * base
        return risultato

    def __call__(self, valore):
        """Valuta il polinomio in un numero o in una frazione."""
        x = _come_frac(valore)
        risultato = frac(0, 1)
        for coeff in reversed(self.p):
            risultato = risultato * x + coeff
        return risultato

    @classmethod
    def da_espressione(cls, espressione):
        """Analizza un'espressione in x e la riduce automaticamente.

        Sono supportati numeri interi e decimali, x, parentesi, +, -, *, /,
        potenze intere con ^ oppure ** e moltiplicazioni implicite come 2x,
        3(x+1), (x+1)(x-2).

        Se nell'espressione compare una divisione per un polinomio non
        costante, il risultato è un oggetto FrazioneAlgebrica.
        """
        return _ParserPolinomio(espressione).analizza()

    @classmethod
    def parse(cls, espressione):
        return cls.da_espressione(espressione)


# ---------------------------------------------------------------------------
# Frazioni algebriche
# ---------------------------------------------------------------------------


def _coeff_fraction(polinomio):
    """Coefficienti di un polix come fractions.Fraction."""
    return [Fraction(c.segno * c.n, c.d) for c in polinomio.p]


def _polix_da_coeff_fraction(coefficienti):
    return polix([frac(c.numerator, c.denominator) for c in coefficienti])


def _mcm_interi(a, b):
    a, b = abs(int(a)), abs(int(b))
    if not a or not b:
        return 0
    return abs(a * b) // math.gcd(a, b)


def _divisori_interi(n):
    n = abs(int(n))
    if n == 0:
        return [0]
    piccoli, grandi = [], []
    limite = math.isqrt(n)
    for d in range(1, limite + 1):
        if n % d == 0:
            piccoli.append(d)
            if d * d != n:
                grandi.append(n // d)
    return piccoli + grandi[::-1]


def _valuta_coeff_fraction(coefficienti, x):
    risultato = Fraction(0)
    for coeff in reversed(coefficienti):
        risultato = risultato * x + coeff
    return risultato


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


# ---------------------------------------------------------------------------
# Radici reali e condizioni di esistenza
# ---------------------------------------------------------------------------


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

# ---------------------------------------------------------------------------
# Frazioni algebriche
# ---------------------------------------------------------------------------


def _lista_polix_da_input(valore, lato):
    """Accetta un polix singolo o una lista/tupla di polix."""
    if isinstance(valore, polix):
        return [polix(valore)]

    if (
        isinstance(valore, (list, tuple))
        and valore
        and all(isinstance(v, polix) for v in valore)
    ):
        return [polix(v) for v in valore]

    if isinstance(valore, (list, tuple)) and not valore:
        return [polix([1])]

    return [_come_polinomio(valore)]


def _prodotto_polix(fattori):
    risultato = polix([1])
    for fattore in fattori:
        risultato = risultato * fattore
    return risultato


def _unisci_condizioni(*liste):
    risultato = []

    for lista in liste:
        for condizione in lista:
            p = _come_polinomio(condizione)
            if not p.is_zero:
                risultato.append(polix(p))

    return risultato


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


class FrazioneAlgebrica:
    """Numeratore sviluppato, denominatore fattorizzato.

    Il numeratore è sempre un solo polix.
    Il denominatore conserva i polix ricevuti come fattori separati.

    Le operazioni non semplificano mai sopra e sotto.
    semplifica() restituisce invece una nuova frazione semplificata,
    conservando tutte le condizioni di esistenza originali.
    """

    __hash__ = None

    def __init__(self, numeratore, denominatore=1, *, condizioni=None):
        fattori_numeratore = _lista_polix_da_input(
            numeratore, "numeratore"
        )
        self.n = _prodotto_polix(fattori_numeratore)

        fattori_denominatore = _lista_polix_da_input(
            denominatore, "denominatore"
        )

        if any(f.is_zero for f in fattori_denominatore):
            raise ZeroDivisionError(
                "Il denominatore della frazione algebrica non può essere nullo."
            )

        # Coefficienti dominanti positivi al denominatore.
        # Il segno viene trasferito al numeratore.
        for i, fattore in enumerate(fattori_denominatore):
            if fattore.coefficiente_dominante.segno < 0:
                fattori_denominatore[i] = -fattore
                self.n = -self.n

        self._fattori_denominatore = tuple(fattori_denominatore)
        self.numeratore = self.n

        self._condizioni = _unisci_condizioni(
            [*fattori_denominatore],
            condizioni or [],
        )

    @property
    def fattori_denominatore(self):
        return tuple(polix(f) for f in self._fattori_denominatore)

    @property
    def fattori_den(self):
        return self.fattori_denominatore

    @property
    def d(self):
        """Denominatore sviluppato, mantenuto per compatibilità."""
        return _prodotto_polix(self._fattori_denominatore)

    @property
    def denominatore(self):
        return self.d

    @property
    def condizioni(self):
        return tuple(polix(c) for c in self._condizioni)

    def condizioni_esistenza(self):
        """Restituisce le radici reali da escludere."""
        risultato = []
        chiavi = set()

        for condizione in self._condizioni:
            for radice in condizione.radici_reali():
                chiave = (
                    ("Q", radice)
                    if isinstance(radice, Fraction)
                    else ("R", radice)
                )

                if chiave not in chiavi:
                    chiavi.add(chiave)
                    risultato.append(radice)

        return risultato

    @property
    def ce(self):
        return self.condizioni_esistenza()

    def condizioni_esistenza_testo(self):
        radici = self.condizioni_esistenza()

        if not radici:
            return "Nessuna esclusione reale."

        return ", ".join(
            f"x ≠ {_formatta_fraction(r) if isinstance(r, Fraction) else r}"
            for r in radici
        )

    def scrivi(self):
        if not self._fattori_denominatore:
            denominatore = mn("1")
        else:
            parti = []

            for fattore in self._fattori_denominatore:
                if fattore.grado == 0:
                    parti.append(fattore.scrivip())
                else:
                    parti.append(parentesi(riga(fattore.scrivip())))

            denominatore = "".join(parti)

        return frazione(
            riga(self.n.scrivip()),
            riga(denominatore)
        )

    def scrivip(self):
        return self.scrivi()

    @property
    def m(self):
        return self.scrivi()

    def scomponi(self):
        """Restituisce i fattori razionali sopra e sotto."""
        fattori_sotto = []

        for fattore in self._fattori_denominatore:
            fattori_sotto.extend(fattore.scomponi())

        return {
            "numeratore": self.n.scomponi(),
            "denominatore": fattori_sotto,
        }

    def semplifica(self):
        """Restituisce una nuova frazione semplificata.

        Non modifica l'oggetto originale.
        Le CE originali vengono conservate anche dopo le cancellazioni.
        """
        numeratore = polix(self.n)
        denominatore_ridotto = []

        for fattore_den in self._fattori_denominatore:
            for fattore in fattore_den.scomponi():

                if fattore.grado == 0:
                    numeratore = numeratore / fattore.p[0]
                    continue

                quoziente, resto = _divisione_polix(
                    numeratore, fattore
                )

                if resto.is_zero:
                    numeratore = quoziente
                else:
                    denominatore_ridotto.append(fattore)

        if numeratore.is_zero:
            denominatore_ridotto = []

        return FrazioneAlgebrica(
            numeratore,
            denominatore_ridotto or [polix([1])],
            condizioni=self._condizioni,
        )

    def __repr__(self):
        return (
            f"FrazioneAlgebrica({self.n!r}, "
            f"{list(self._fattori_denominatore)!r})"
        )

    def __str__(self):
        sotto = "".join(
            f"({f.espressione()})"
            for f in self._fattori_denominatore
        ) or "1"

        return f"({self.n.espressione()})/({sotto})"

    def __neg__(self):
        return FrazioneAlgebrica(
            -self.n,
            self._fattori_denominatore,
            condizioni=self._condizioni,
        )

    def __add__(self, altro):
        return somma_frazioni(self, altro)

    def __radd__(self, altro):
        return somma_frazioni(self, altro)

    def __sub__(self, altro):
        return somma_frazioni(
            self, -_come_frazione_algebrica(altro)
        )

    def __rsub__(self, altro):
        return somma_frazioni(
            _come_frazione_algebrica(altro), -self
        )

    def __mul__(self, altro):
        altro = _come_frazione_algebrica(altro)

        return FrazioneAlgebrica(
            self.n * altro.n,
            list(self._fattori_denominatore)
            + list(altro._fattori_denominatore),
            condizioni=_unisci_condizioni(
                self._condizioni, altro._condizioni
            ),
        )

    def __rmul__(self, altro):
        return self * altro

    def __truediv__(self, altro):
        altro = _come_frazione_algebrica(altro)

        if altro.n.is_zero:
            raise ZeroDivisionError(
                "Divisione per la frazione algebrica nulla."
            )

        return FrazioneAlgebrica(
            self.n * altro.d,
            list(self._fattori_denominatore) + [polix(altro.n)],
            condizioni=_unisci_condizioni(
                self._condizioni,
                altro._condizioni,
                [altro.n],
            ),
        )

    def __rtruediv__(self, altro):
        return _come_frazione_algebrica(altro) / self

    def __pow__(self, esponente):
        if not isinstance(esponente, int):
            raise TypeError(
                "L'esponente di una frazione algebrica deve essere un intero."
            )

        if esponente == 0:
            return FrazioneAlgebrica(
                1, 1, condizioni=self._condizioni
            )

        if esponente > 0:
            fattori = list(self._fattori_denominatore) * esponente

            return FrazioneAlgebrica(
                self.n ** esponente,
                fattori,
                condizioni=self._condizioni,
            )

        if self.n.is_zero:
            raise ZeroDivisionError(
                "La frazione algebrica nulla non ammette potenze negative."
            )

        numeratore = self.d ** (-esponente)
        denominatore = [self.n] * (-esponente)

        return FrazioneAlgebrica(
            numeratore,
            denominatore,
            condizioni=_unisci_condizioni(
                self._condizioni, [self.n]
            ),
        )

    def __eq__(self, altro):
        try:
            altro = _come_frazione_algebrica(altro)
        except (TypeError, ValueError, ZeroDivisionError):
            return False

        return self.n * altro.d == altro.n * self.d


def _come_frazione_algebrica(valore):
    if isinstance(valore, FrazioneAlgebrica):
        return valore

    return FrazioneAlgebrica(_come_polinomio(valore), 1)


def somma_frazioni(*frazioni):
    """Somma da due a tre frazioni usando il MCM dei denominatori."""
    if not 2 <= len(frazioni) <= 3:
        raise ValueError(
            "somma_frazioni accetta da due a tre addendi."
        )

    frazioni = [
        _come_frazione_algebrica(f)
        for f in frazioni
    ]

    fattorizzazioni = [
        _fattorizza_denominatore(f._fattori_denominatore)
        for f in frazioni
    ]

    conteggi_per_frazione = []
    rappresentanti = {}
    massimi = {}

    for coeff_den, fattori in fattorizzazioni:
        conteggi, reps = _chiavi_conteggio(fattori)
        conteggi_per_frazione.append((coeff_den, conteggi))
        rappresentanti.update(reps)

        for chiave, quantita in conteggi.items():
            massimi[chiave] = max(
                massimi.get(chiave, 0), quantita
            )

    chiavi_ordinate = sorted(
        massimi,
        key=lambda k: (
            len(k) - 1,
            tuple((v.numerator, v.denominator) for v in k)
        )
    )

    fattori_mcm = []

    for chiave in chiavi_ordinate:
        fattori_mcm.extend(
            [rappresentanti[chiave]] * massimi[chiave]
        )

    termini = []

    for frazione, (coeff_den, conteggi) in zip(
        frazioni, conteggi_per_frazione
    ):
        termine = frazione.n / frac(
            coeff_den.numerator,
            coeff_den.denominator
        )

        for chiave in chiavi_ordinate:
            mancanti = (
                massimi[chiave] - conteggi.get(chiave, 0)
            )

            if mancanti:
                termine = termine * (
                    rappresentanti[chiave] ** mancanti
                )

        termini.append(termine)

    numeratore = polix([0])

    for termine in termini:
        numeratore = numeratore + termine

    condizioni = []

    for f in frazioni:
        condizioni = _unisci_condizioni(
            condizioni, f._condizioni
        )

    return FrazioneAlgebrica(
        numeratore,
        fattori_mcm or [polix([1])],
        condizioni=condizioni,
    )


class fraz_alg(FrazioneAlgebrica):
    """Compatibilità con la vecchia classe fraz_alg(n, d, sig)."""

    def __init__(self, n, d, sig=1):
        self.sig = 1 if int(sig) >= 0 else -1
        self.c = frac(self.sig, 1)
        self.segno = mo("+") if self.sig > 0 else mo("&minus;")
        super().__init__(n, d)

    def scrivi(self, dove=1):
        return scrivisegno(self.sig, dove) + super().scrivi()

    def scrivip(self, dove=1):
        risultato = super().scrivi()

        if int(dove) * self.sig != 1:
            return mo("&minus;") + risultato

        return risultato


# ---------------------------------------------------------------------------
# Analizzatore sicuro di espressioni in x (non usa eval)
# ---------------------------------------------------------------------------


class _ParserPolinomio:
    _token = re.compile(r"\s*(\d+(?:[.,]\d+)?|[xX]|\*\*|[+\-*/^()])")

    def __init__(self, testo):
        if not isinstance(testo, str) or not testo.strip():
            raise ValueError("L'espressione da analizzare non può essere vuota.")
        testo = testo.replace("−", "-").replace("–", "-").replace("×", "*").replace("·", "*")
        self.tokens = self._tokenizza(testo)
        self.posizione = 0

    @classmethod
    def _tokenizza(cls, testo):
        tokens = []
        posizione = 0
        while posizione < len(testo):
            if testo[posizione].isspace():
                posizione += 1
                continue
            match = cls._token.match(testo, posizione)
            if not match:
                raise ValueError(f"Carattere non riconosciuto nell'espressione: {testo[posizione]!r}")
            tokens.append(match.group(1))
            posizione = match.end()

        # Inserisce la moltiplicazione implicita: 2x, 3(...), (...)(...), x(...).
        risultato = []
        termina_valore = lambda t: t == ")" or t.lower() == "x" or bool(re.fullmatch(r"\d+(?:[.,]\d+)?", t))
        inizia_valore = lambda t: t == "(" or t.lower() == "x" or bool(re.fullmatch(r"\d+(?:[.,]\d+)?", t))

        for i, token in enumerate(tokens):
            if risultato:
                precedente = risultato[-1]
                if termina_valore(precedente) and inizia_valore(token):
                    # Due numeri separati da spazio non sono una moltiplicazione implicita.
                    if not (re.fullmatch(r"\d+(?:[.,]\d+)?", precedente) and re.fullmatch(r"\d+(?:[.,]\d+)?", token)):
                        risultato.append("*")
            risultato.append(token)
        return risultato

    def _corrente(self):
        if self.posizione >= len(self.tokens):
            return None
        return self.tokens[self.posizione]

    def _accetta(self, token):
        if self._corrente() == token:
            self.posizione += 1
            return True
        return False

    def analizza(self):
        risultato = self._espressione()
        if self._corrente() is not None:
            raise ValueError(f"Token inatteso: {self._corrente()!r}")
        return risultato

    def _espressione(self):
        risultato = self._termine()
        while self._corrente() in ("+", "-"):
            operatore = self._corrente()
            self.posizione += 1
            altro = self._termine()
            risultato = risultato + altro if operatore == "+" else risultato - altro
        return risultato

    def _termine(self):
        risultato = self._unario()
        while self._corrente() in ("*", "/"):
            operatore = self._corrente()
            self.posizione += 1
            altro = self._unario()
            risultato = risultato * altro if operatore == "*" else risultato / altro
        return risultato

    def _unario(self):
        if self._accetta("+"):
            return self._unario()
        if self._accetta("-"):
            return -self._unario()
        return self._potenza()

    def _potenza(self):
        base = self._atomo()
        if self._accetta("^") or self._accetta("**"):
            esponente = self._esponente_intero()
            base = base ** esponente
        return base

    def _esponente_intero(self):
        segno = 1
        if self._accetta("+"):
            pass
        elif self._accetta("-"):
            segno = -1

        parentesi = self._accetta("(")
        token = self._corrente()
        if token is None or not re.fullmatch(r"\d+(?:[.,]\d+)?", token):
            raise ValueError("L'esponente deve essere un numero intero.")
        self.posizione += 1
        valore = Fraction(token.replace(",", "."))
        if valore.denominator != 1:
            raise ValueError("L'esponente deve essere un numero intero.")
        if parentesi and not self._accetta(")"):
            raise ValueError("Parentesi non chiusa nell'esponente.")
        return segno * int(valore)

    def _atomo(self):
        token = self._corrente()
        if token is None:
            raise ValueError("Espressione incompleta.")

        if self._accetta("("):
            risultato = self._espressione()
            if not self._accetta(")"):
                raise ValueError("Parentesi non chiusa nell'espressione.")
            return risultato

        if token.lower() == "x":
            self.posizione += 1
            return polix([frac(0, 1), frac(1, 1)])

        if re.fullmatch(r"\d+(?:[.,]\d+)?", token):
            self.posizione += 1
            valore = Fraction(token.replace(",", "."))
            return polix([frac(valore.numerator, valore.denominator)])

        raise ValueError(f"Elemento inatteso nell'espressione: {token!r}")


def polinomio_da_espressione(espressione):
    """Funzione esterna equivalente a polix.da_espressione()."""
    return polix.da_espressione(espressione)


# ---------------------------------------------------------------------------
# Piccoli alias storici
# ---------------------------------------------------------------------------


def m_sp(n):
    """Spazio MathML invisibile, mantenuto per compatibilità."""
    return "<mphantom><mi>" + ("a" * int(n)) + "</mi></mphantom>"

