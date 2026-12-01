"""Risolutori modulari per equazioni, disequazioni e sistemi.

Ogni risolutore riconosce una famiglia supportata e restituisce un esito
strutturato. Le equazioni fratte non eliminano i denominatori in automatico:
l'eliminazione è una strategia esplicita. Il comportamento predefinito cerca
candidati dai polinomi e li verifica sempre nell'equazione originaria.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
import re
from typing import Any, Iterable

from Motore import equazioni
from Motore.nodi import Gruppo, Numero, Operazione, Radice, Variabile, valore_esatto

from .polynomial import Polinomio, da_nodo, mcm, mcd, mcm_strutturato


@dataclass
class RisultatoRisoluzione:
    stato: str
    soluzioni: list[Fraction] = field(default_factory=list)
    escluse: list[Fraction] = field(default_factory=list)
    condizioni: tuple[str, ...] = ()
    verifiche: dict[str, bool] = field(default_factory=dict)
    mcm_denominatori: str | None = None
    note: tuple[str, ...] = ()

    @property
    def descrizione(self) -> str:
        return {
            "determinata": "una soluzione",
            "multiple": "più soluzioni",
            "impossibile": "nessuna soluzione",
            "identita": "identità",
            "ammissibili": "tutti i valori ammissibili",
            "non_supportata": "famiglia non supportata",
        }.get(self.stato, self.stato)


@dataclass(frozen=True)
class EspressioneRazionale:
    numeratore: Polinomio
    denominatore: Polinomio
    condizioni: tuple[str, ...]
    limiti: tuple[str, ...] = ()

    @property
    def ridotta(self) -> "EspressioneRazionale":
        divisore = mcd(self.numeratore, self.denominatore)
        n = self.numeratore.dividi(divisore)
        d = self.denominatore.dividi(divisore)
        if n is None or d is None:
            return self
        return EspressioneRazionale(n, d, self.condizioni, self.limiti)


def _unico(nodo: Any, variabile: str) -> bool:
    try:
        return all(not isinstance(v, Variabile) or v.nome == variabile
                   for _, v in _iter_variabili(nodo))
    except TypeError:
        return False


def _iter_variabili(nodo: Any):
    if isinstance(nodo, Variabile):
        yield nodo
        return
    if isinstance(nodo, Operazione):
        figli = nodo.figli
    elif isinstance(nodo, Gruppo):
        figli = (nodo.nodo,)
    elif isinstance(nodo, Radice):
        figli = (nodo.indice, nodo.radicando)
    else:
        figli = ()
    for figlio in figli:
        yield from _iter_variabili(figlio)


def da_espressione(nodo: Any, variabile: str = "x") -> EspressioneRazionale | None:
    """Converte un AST in frazione di polinomi, quando supportato."""

    def ricorrente(attuale: Any) -> EspressioneRazionale | None:
        if isinstance(attuale, Gruppo):
            return ricorrente(attuale.nodo)
        polinomio = da_nodo(attuale, variabile)
        if polinomio is not None:
            return EspressioneRazionale(polinomio, Polinomio((Fraction(1),)), (), ())
        if not isinstance(attuale, Operazione):
            return None
        op = attuale.operatore
        figli = attuale.figli
        if op == "-" and attuale.unario and len(figli) == 1:
            interno = ricorrente(figli[0])
            if interno is None:
                return None
            return EspressioneRazionale(interno.numeratore.neg(), interno.denominatore,
                                        interno.condizioni, interno.limiti)
        if op == "-" and not attuale.unario and len(figli) == 2:
            a, b = ricorrente(figli[0]), ricorrente(figli[1])
            return _combina(a, b, "sottrazione")
        if op == "+" and not attuale.unario:
            accumulatore: EspressioneRazionale | None = EspressioneRazionale(
                Polinomio((Fraction(0),)), Polinomio((Fraction(1),)), (), ())
            for figlio in figli:
                accumulatore = _combina(accumulatore, ricorrente(figlio), "somma")
                if accumulatore is None:
                    return None
            return accumulatore
        if op == "*" and not attuale.unario:
            accumulatore = EspressioneRazionale(
                Polinomio((Fraction(1),)), Polinomio((Fraction(1),)), (), ())
            for figlio in figli:
                accumulatore = _combina(accumulatore, ricorrente(figlio), "prodotto")
                if accumulatore is None:
                    return None
            return accumulatore
        if op == "/" and not attuale.unario and len(figli) == 2:
            a, b = ricorrente(figli[0]), ricorrente(figli[1])
            return _combina(a, b, "divisione", attuale.figli[1])
        if op == "^" and not attuale.unario and len(figli) == 2:
            base = ricorrente(figli[0])
            esponente = figli[1]
            if base is None or not isinstance(esponente, Numero):
                return None
            n = esponente.valore
            if n.denominator != 1 or n < 0 or n > 12:
                return None
            risultato = EspressioneRazionale(
                Polinomio((Fraction(1),)), Polinomio((Fraction(1),)), (), ())
            for _ in range(int(n)):
                risultato = _combina(risultato, base, "prodotto")
                if risultato is None:
                    return None
            return risultato
        return None

    def _combina(a: EspressioneRazionale | None, b: EspressioneRazionale | None,
                 operazione: str, nodo_divisore: Any = None) -> EspressioneRazionale | None:
        if a is None or b is None:
            return None
        condizioni = tuple(dict.fromkeys(a.condizioni + b.condizioni))
        limiti = tuple(dict.fromkeys(a.limiti + b.limiti))
        if operazione == "somma":
            n = a.numeratore.prodotto(b.denominatore).somma(b.numeratore.prodotto(a.denominatore))
            d = a.denominatore.prodotto(b.denominatore)
        elif operazione == "sottrazione":
            n = a.numeratore.prodotto(b.denominatore).somma(b.numeratore.neg().prodotto(a.denominatore))
            d = a.denominatore.prodotto(b.denominatore)
        elif operazione == "prodotto":
            n, d = a.numeratore.prodotto(b.numeratore), a.denominatore.prodotto(b.denominatore)
        else:
            if b.numeratore.grado == 0 and b.numeratore.coefficienti[0] == 0:
                condizioni += (f"{variabile} non ammesso: divisore nullo",)
            if b.numeratore.grado > 0:
                radici = b.numeratore.radici_razionali()
                condizioni += tuple(f"{variabile}≠{r}" for r in radici)
                if len(radici) < b.numeratore.grado:
                    limiti += ("numeratore_del_divisore_non_risolto",)
            n = a.numeratore.prodotto(b.denominatore)
            d = a.denominatore.prodotto(b.numeratore)
        if d.grado == 0 and d.coefficienti[0] == 0:
            return None
        return EspressioneRazionale(n, d, condizioni, limiti)

    return ricorrente(nodo)


def sostituisci_variabili(nodo: Any, valori: dict[str, Fraction]) -> Any:
    if isinstance(nodo, Variabile) and nodo.nome in valori:
        return Numero(valori[nodo.nome])
    if isinstance(nodo, Operazione):
        return Operazione(nodo.operatore,
                          tuple(sostituisci_variabili(f, valori) for f in nodo.figli),
                          nodo.unario)
    if isinstance(nodo, Gruppo):
        return Gruppo(sostituisci_variabili(nodo.nodo, valori), nodo.esplicito)
    if isinstance(nodo, Radice):
        return Radice(sostituisci_variabili(nodo.indice, valori),
                      sostituisci_variabili(nodo.radicando, valori))
    return nodo


def _valori_originari(equazione: Any, valore: Fraction, variabile: str) -> tuple[Fraction, Fraction] | None:
    try:
        sx = valore_esatto(sostituisci_variabili(equazione.sinistra.radice, {variabile: valore}))
        dx = valore_esatto(sostituisci_variabili(equazione.destra.radice, {variabile: valore}))
    except (ValueError, ZeroDivisionError, OverflowError):
        return None
    return sx, dx


def risolvi_equazione_fratta(testo: str, *, variabile: str = "x",
                             eliminare_denominatori: bool = False) -> RisultatoRisoluzione:
    """Risolve un'equazione fratta supportata, verificando sempre l'originale."""
    eq = equazioni.da_testo(testo)
    sx = da_espressione(eq.sinistra.radice, variabile)
    dx = da_espressione(eq.destra.radice, variabile)
    if sx is None or dx is None:
        return RisultatoRisoluzione("non_supportata", note=("espressione non polinomiale",))
    differenza = _combina_pubblica(sx, dx, "sottrazione")
    if differenza is None:
        return RisultatoRisoluzione("non_supportata", note=("sottrazione non supportata",))
    condizioni = tuple(dict.fromkeys(sx.condizioni + dx.condizioni))
    limiti = tuple(dict.fromkeys(sx.limiti + dx.limiti + differenza.limiti))
    numeratore, denominatore = differenza.numeratore, differenza.denominatore
    mcm_testo = None
    if eliminare_denominatori:
        commune = mcm_strutturato([sx.denominatore, dx.denominatore])
        mcm_testo = commune.testo()
    if numeratore.grado == 0 and numeratore.coefficienti[0] == 0:
        stato = "identita" if denominatore.grado == 0 else "ammissibili"
        return RisultatoRisoluzione(stato, condizioni=condizioni, mcm_denominatori=mcm_testo,
                                    note=limiti)
    candidati = sorted(set(numeratore.radici_razionali()))
    ammessi: list[Fraction] = []
    escluse: list[Fraction] = []
    verifiche: dict[str, bool] = {}
    for candidato in candidati:
        copy = _valori_originari(eq, candidato, variabile)
        valido = copy is not None and copy[0] == copy[1] and denominatore.valuta(candidato) != 0
        verifiche[str(candidato)] = valido
        (ammessi if valido else escluse).append(candidato)
    if ammessi:
        stato = "determinata" if len(ammessi) == 1 else "multiple"
    else:
        stato = "impossibile"
    return RisultatoRisoluzione(stato, ammessi, escluse, condizioni, verifiche,
                                mcm_testo, limiti)


def _combina_pubblica(a: EspressioneRazionale, b: EspressioneRazionale,
                      operazione: str) -> EspressioneRazionale | None:
    """Sottrazione razionale usata dal risolutore dell'equazione."""
    if operazione != "sottrazione":
        return None
    n = a.numeratore.prodotto(b.denominatore).somma(b.numeratore.neg().prodotto(a.denominatore))
    d = a.denominatore.prodotto(b.denominatore)
    if d.grado == 0 and d.coefficienti[0] == 0:
        return None
    return EspressioneRazionale(n, d, tuple(dict.fromkeys(a.condizioni + b.condizioni)),
                                tuple(dict.fromkeys(a.limiti + b.limiti)))


@dataclass
class Intervallo:
    inizio: Fraction | None
    fine: Fraction | None
    aperto_inizio: bool = True
    aperto_fine: bool = True
    segno_numeratore: int = 0
    segno_denominatore: int = 0
    segno_frazione: int = 0
    soluzione: bool = False

    def __str__(self) -> str:
        sinistra = "-∞" if self.inizio is None else str(self.inizio)
        destra = "+∞" if self.fine is None else str(self.fine)
        a = "(" if self.aperto_inizio else "["
        b = ")" if self.aperto_fine else "]"
        return f"{a}{sinistra}; {destra}{b}"


@dataclass
class StudioSegno:
    frazione: str
    operatore: str
    punti: list[Fraction]
    zeri_numeratore: list[Fraction]
    zeri_denominatore: list[Fraction]
    fattori: dict[str, tuple[tuple[Fraction, ...], tuple[Fraction, ...]]]
    intervalli: list[Intervallo]
    condizioni: tuple[str, ...]
    note: tuple[str, ...] = ()
    confronto_numerico: bool = False

    @property
    def soluzione(self) -> list[Intervallo]:
        return [i for i in self.intervalli if i.soluzione]


def _segno(valore: Fraction) -> int:
    return (valore > 0) - (valore < 0)


def studia_segno(testo: str, operatore: str = ">", *, variabile: str = "x") -> StudioSegno:
    """Studio del segno di una frazione algebrica su intervalli esatti."""
    operatore = {"<=": "≤", ">=": "≥"}.get(operatore, operatore)
    if operatore not in (">", "<", "≥", "≤"):
        raise ValueError(f"Operatore non supportato: {operatore}")
    espressione = da_espressione(__import__("Motore").parser.parse(testo), variabile)
    if espressione is None:
        return StudioSegno(testo, operatore, [], [], [], {}, [], (), ("espressione non supportata",))

    # Espressione numericamente-zero: evita la riduzione (il contenuto del
    # polinomio nullo è zero) e valuta direttamente il confronto con 0.
    if (all(c == 0 for c in espressione.numeratore.coefficienti)
            and espressione.denominatore.grado == 0
            and espressione.denominatore.coefficienti[0] != 0):
        vero = {
            ">": False, "<": False, "≥": True, "≤": True,
        }[operatore]
        intervallo_numerico = Intervallo(None, None, True, True, 0, 1, 0, vero)
        return StudioSegno(
            testo, operatore, [], [], [], {},
            [intervallo_numerico] if vero else [],
            espressione.condizioni, (), confronto_numerico=True,
        )

    ridotta = espressione.ridotta

    # Dopo le semplificazioni può restare un confronto tra soli numeri.
    # In quel caso la verità non dipende da x: S=R oppure S=∅.  Il confronto
    # è tra frazioni esatte, mai tra numeri approssimati.
    if ridotta.numeratore.grado == 0 and espressione.denominatore.grado == 0:
        denominatore = espressione.denominatore.coefficienti[0]
        if denominatore != 0:
            valore = Fraction(ridotta.numeratore.coefficienti[0]) / Fraction(denominatore)
            vero = {
                ">": valore > 0, "<": valore < 0,
                "≥": valore >= 0, "≤": valore <= 0,
            }[operatore]
            intervallo_numerico = Intervallo(
                None, None, True, True, _segno(valore), 1, _segno(valore), vero,
            )
            return StudioSegno(
                testo, operatore, [], [], [], {},
                [intervallo_numerico] if vero else [],
                espressione.condizioni, (), confronto_numerico=True,
            )

    zeri_n = sorted(set(ridotta.numeratore.radici_razionali()))
    zeri_d = sorted(set(espressione.denominatore.radici_razionali()))
    punti = sorted(set(zeri_n + zeri_d))
    fattori: dict[str, tuple[tuple[Fraction, ...], tuple[Fraction, ...]]] = {}
    for nome, polinomio in (("numeratore", ridotta.numeratore), ("denominatore", ridotta.denominatore)):
        zeri_fattore: list[Fraction] = []
        segni: list[Fraction] = []
        fattori_estratti = polinomio.fattori()
        for fattore, molteplicita in fattori_estratti:
            radici = fattore.radici_razionali()
            zeri_fattore.extend(radici * molteplicita)
            segni.append(fattore.valuta(punti[0] + 1 if punti else Fraction(1)))
        fattori[nome] = (tuple(sorted(set(zeri_fattore))), tuple(segni))
    limiti: list[str] = list(espressione.limiti)
    if ridotta.numeratore.grado > 0 and len(zeri_n) < ridotta.numeratore.grado:
        limiti.append("zeri_numeratore_parziali")
    if espressione.denominatore.grado > 0 and len(zeri_d) < espressione.denominatore.grado:
        limiti.append("zeri_denominatore_parziali")
    estremi: list[Fraction | None] = [None, *punti, None]
    intervalli: list[Intervallo] = []
    for i in range(len(estremi) - 1):
        inizio, fine = estremi[i], estremi[i + 1]
        if inizio is None:
            campione = (fine or Fraction(0)) - 1
        elif fine is None:
            campione = inizio + 1
        else:
            campione = (inizio + fine) / 2
        sn = _segno(ridotta.numeratore.valuta(campione))
        sd = _segno(ridotta.denominatore.valuta(campione))
        sf = sn * sd
        resolutiva = sf > 0 if operatore in (">", "≥") else sf < 0
        intervalli.append(Intervallo(inizio, fine, True, True, sn, sd, sf, resolutiva))
    for intervallo in intervalli:
        includi_fine = (intervallo.fine in zeri_n and operatore in ("≥", "≤")
                        and intervallo.soluzione)
        includi_inizio = (intervallo.inizio in zeri_n and operatore in ("≥", "≤")
                          and intervallo.soluzione)
        intervallo.aperto_fine = not includi_fine
        intervallo.aperto_inizio = not includi_inizio
    return StudioSegno(testo, operatore, punti, zeri_n, zeri_d, fattori,
                       intervalli, espressione.condizioni, tuple(limiti))


def _esclusi_da_condizioni(condizioni: Iterable[str]) -> list[Fraction]:
    """Traduce etichette ``x≠a`` (o ``x!=a``) in valori esatti."""
    esclusi: set[Fraction] = set()
    for condizione in condizioni:
        corrispondenza = re.fullmatch(r"\s*[A-Za-z_]\w*\s*(?:≠|!=)\s*(.+?)\s*", str(condizione))
        if not corrispondenza:
            continue
        try:
            esclusi.add(Fraction(corrispondenza.group(1).replace(" ", "")))
        except (ValueError, ZeroDivisionError):
            continue
    return sorted(esclusi)


def _intervallo_tagliato(intervallo: Intervallo, esclusi: list[Fraction]) -> list[Intervallo]:
    """Taglia un intervallo attorno ai punti esclusi, conservando i segni."""
    parti: list[Intervallo] = []
    corrente = intervallo
    for punto in esclusi:
        if corrente.inizio is not None and punto <= corrente.inizio:
            if punto == corrente.inizio and not corrente.aperto_inizio:
                corrente = Intervallo(
                    corrente.inizio, corrente.fine, True, corrente.aperto_fine,
                    corrente.segno_numeratore, corrente.segno_denominatore,
                    corrente.segno_frazione, corrente.soluzione,
                )
            continue
        if corrente.fine is not None and punto >= corrente.fine:
            if punto == corrente.fine and not corrente.aperto_fine:
                corrente = Intervallo(
                    corrente.inizio, corrente.fine, corrente.aperto_inizio, True,
                    corrente.segno_numeratore, corrente.segno_denominatore,
                    corrente.segno_frazione, corrente.soluzione,
                )
            continue
        parti.append(Intervallo(
            corrente.inizio, punto, corrente.aperto_inizio, True,
            corrente.segno_numeratore, corrente.segno_denominatore,
            corrente.segno_frazione, corrente.soluzione,
        ))
        corrente = Intervallo(
            punto, corrente.fine, True, corrente.aperto_fine,
            corrente.segno_numeratore, corrente.segno_denominatore,
            corrente.segno_frazione, corrente.soluzione,
        )
    parti.append(corrente)
    return parti


def confronto_numerico(sinistra: str, destra: str, operatore: str,
                       condizioni: Iterable[str] = ()) -> StudioSegno:
    """Risolve un confronto tra due numeri esatti come S=R oppure S=∅."""
    operatore = {"<=": "≤", ">=": "≥"}.get(operatore, operatore)
    if operatore not in (">", "<", "≥", "≤"):
        raise ValueError(f"Operatore non supportato: {operatore}")
    parser = __import__("Motore").parser
    valore_sx = valore_esatto(parser.parse(str(sinistra)))
    valore_dx = valore_esatto(parser.parse(str(destra)))
    vero = {
        ">": valore_sx > valore_dx, "<": valore_sx < valore_dx,
        "≥": valore_sx >= valore_dx, "≤": valore_sx <= valore_dx,
    }[operatore]
    segno = _segno(valore_sx - valore_dx)
    studio = StudioSegno(
        f"{sinistra}{operatore}{destra}", operatore, [], [], [], {},
        [Intervallo(None, None, True, True, segno, 1, segno, vero)] if vero else [],
        tuple(condizioni), (), confronto_numerico=True,
    )
    return interseconda_condizioni(studio)


def interseconda_condizioni(studio: StudioSegno) -> StudioSegno:
    """Interseca l'insieme soluzione con le condizioni di esistenza.

    È necessario soprattutto quando il confronto è diventato puramente
    numerico: in quel caso ``S=R`` o ``S=∅`` vanno comunque intersecati con
    eventuali condizioni come ``x≠2``.
    """
    esclusi = _esclusi_da_condizioni(studio.condizioni)
    if not esclusi:
        return studio
    intervalli: list[Intervallo] = []
    for intervallo in studio.intervalli:
        intervalli.extend(_intervallo_tagliato(intervallo, esclusi))
    punti = sorted(set(studio.punti) | set(esclusi))
    return StudioSegno(
        studio.frazione, studio.operatore, punti, studio.zeri_numeratore,
        studio.zeri_denominatore, studio.fattori, intervalli, studio.condizioni,
        studio.note, studio.confronto_numerico,
    )


@dataclass
class RisultatoSistema:
    stato: str
    punto: tuple[Fraction, Fraction] | None = None
    equazioni: tuple[str, ...] = ()

    @property
    def descrizione(self) -> str:
        return {"determinato": "sistema determinato",
                "impossibile": "sistema impossibile",
                "indeterminato": "sistema indeterminato",
                "non_supportata": "sistema non supportato"}.get(self.stato, self.stato)


def risolvi_sistema(equazioni_testo: Iterable[str], *, x: str = "x", y: str = "y") -> RisultatoSistema:
    """Risolutore per sistemi lineari di due equazioni in due incognite."""
    testi = tuple(equazioni_testo)
    if len(testi) != 2:
        return RisultatoSistema("non_supportata", equazioni=testi)
    coefficienti: list[tuple[Fraction, Fraction, Fraction]] = []
    for testo in testi:
        eq = equazioni.da_testo(testo)
        nodo = Operazione("-", (eq.sinistra.radice, eq.destra.radice))
        try:
            costante = valore_esatto(sostituisci_variabili(nodo, {x: Fraction(0), y: Fraction(0)}))
            cx = valore_esatto(sostituisci_variabili(nodo, {x: Fraction(1), y: Fraction(0)})) - costante
            cy = valore_esatto(sostituisci_variabili(nodo, {x: Fraction(0), y: Fraction(1)})) - costante
        except (ValueError, ZeroDivisionError):
            return RisultatoSistema("non_supportata", equazioni=testi)
        coefficienti.append((cx, cy, -costante))
    (a, b, c), (d, e, f) = coefficienti
    determinante = a * e - b * d
    if determinante != 0:
        return RisultatoSistema("determinato", ((c * e - b * f) / determinante,
                                                (a * f - c * d) / determinante), testi)
    if a * f - c * d != 0 or b * f - c * e != 0:
        return RisultatoSistema("impossibile", equazioni=testi)
    return RisultatoSistema("indeterminato", equazioni=testi)
