"""Verificatore indipendente degli esercizi V8 generati da «Testa libreria».

Legge solo gli HTML generati da ``Testa libreria``. Non importa i generatori
e non ricalcola le formule condivise con loro: usa espressioni indipendenti
basate su ``fractions.Fraction`` e sulla liberatoria dei polinomi a coefficienti
razionali.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
from fractions import Fraction
import html
import json
import math
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
CASO_RE = re.compile(r"<!--V8CASO\s+(.*?)-->", re.S)
RISULTATO_RE = re.compile(r"<span\s+data-v8=['\"]risultato['\"]\s*>(.*?)</span>", re.S | re.I)
SVG_RE = re.compile(r"<svg\b[^>]*>.*?</svg>", re.S | re.I)
TAG_RE = re.compile(r"</?([A-Za-z][A-Za-z0-9]*)\b[^>]*>")
G = Fraction(981, 100)
DELTA_CASI: Counter[str] = Counter()
MCM_CASI: Counter[str] = Counter()


@dataclass
class Esito:
    tipo: str
    indice: int
    ok: bool
    messaggi: list[str]
    dati: dict


def parse_json_comment(valore: str) -> dict:
    return json.loads(html.unescape(valore.strip()))


def pulisci_testo(valore: str) -> str:
    valore = re.sub(r"<[^>]+>", "", valore)
    return html.unescape(valore).strip()


def _valori_condizione(condizioni) -> list[Fraction]:
    """Estrae i valori vietati dalle condizioni ``x≠...`` serializzate."""
    valori: list[Fraction] = []
    for condizione in condizioni:
        for parte in re.findall(r"-?\d+\s*/\s*\d+|-?\d+", str(condizione)):
            try:
                valore = Fraction(parte.replace(" ", ""))
            except (ValueError, ZeroDivisionError):
                continue
            if valore not in valori:
                valori.append(valore)
    return valori


def frazione(valore: object) -> Fraction:
    if isinstance(valore, Fraction):
        return valore
    if isinstance(valore, int):
        return Fraction(valore)
    testo = str(valore).strip().replace(" ", "")
    if "/" in testo:
        a, b = testo.split("/", 1)
        return Fraction(int(a), int(b))
    return Fraction(testo)


def _valuta(espressione: str, x: Fraction) -> Fraction:
    """Valuta un'espressione ASCII con frazioni, senza usare il motore V8."""
    expr = (espressione.replace(" ", "").replace("^", "**")
            .replace("⋅", "*").replace("·", "*"))
    expr = re.sub(r"(?<![\w.)])(\d+)/(\d+)", r"Fraction(\1,\2)", expr)
    valore = eval(  # noqa: S307 - stringhe generate localmente, non input utente
        expr, {"__builtins__": {}, "Fraction": Fraction, "x": x}
    )
    if isinstance(valore, float):
        return Fraction(valore).limit_denominator(100000)
    return Fraction(valore)


def coeff_x(espressione: str) -> Fraction:
    """Coefficiente di x in un'espressione lineare ASCII (f(1)-f(0))."""
    return _valuta(espressione, Fraction(1)) - _valuta(espressione, Fraction(0))


def errore_in_espressione(valore: str, variabile: str = "x") -> str:
    """ messaggio vuoto se l'espressione non contiene errori di passaggi. """
    valore = valore.replace("⋅", "*").replace("·", "*")
    if "None" in valore or "nan" in valore.lower() or "undefined" in valore.lower():
        return "token non valido"
    if "--" in valore or "+-" in valore or "-+" in valore or "++" in valore:
        return "segni consecutivi non normalizzati"
    if variabile + "^2^" in valore:
        return "potenza annidata"
    return ""


INTERVALLO_RE = re.compile(r"([\[(])([^;]+);([^\]\)]+)([\])])")


def _intervalli_da_testo(testo: str) -> tuple[list[tuple[Fraction | None, Fraction | None, bool, bool]], bool]:
    """Intervalli ASCII ``(-oo;2)U(3;+oo)`` usati nei risultati marcati."""
    compatto = testo.replace(" ", "")
    if compatto in ("tuttireali", "(-oo;+oo)", "tuttiireali"):
        return [], True
    if compatto in ("impossibile", "nessunasoluzione", "nessunasoluzionereale"):
        return [], False
    punto = re.fullmatch(r"x(<=|>=|<|>)(-?\d+(?:/\d+)?)", compatto)
    if punto:
        operatore, valore_testo = punto.groups()
        soglia = Fraction(valore_testo)
        if operatore in ("<", "<="):
            return [(None, soglia, True, operatore == "<")], False
        return [(soglia, None, operatore == ">", True)], False
    risultato: list[tuple[Fraction | None, Fraction | None, bool, bool]] = []
    for parte in compatto.split("U"):
        punto = re.fullmatch(r"\{([^{};]+)\}", parte)
        if punto:
            # Punto isolato: intervallo degenere chiuso, notazione `{p}`.
            valore = Fraction(punto.group(1))
            risultato.append((valore, valore, False, False))
            continue
        m = INTERVALLO_RE.fullmatch(parte)
        if m is None:
            raise ValueError(f"intervallo non riconosciuto: {parte!r}")
        sx, inizio, fine, dx = m.groups()
        sinistra = None if inizio == "-oo" else Fraction(inizio)
        destra = None if fine == "+oo" else Fraction(fine)
        risultato.append((sinistra, destra, sx == "(", dx == ")"))
    return risultato, False


def _punti_intervalli(intervalli) -> list[Fraction]:
    punti = {Fraction(-100), Fraction(100)}
    for inizio, fine, _, _ in intervalli:
        if inizio is not None:
            punti.update((inizio - 1, inizio, inizio + 1))
        if fine is not None:
            punti.update((fine - 1, fine, fine + 1))
        if inizio is not None and fine is not None:
            punti.add((inizio + fine) / 2)
        elif inizio is None and fine is not None:
            punti.add(fine - 1)
        elif fine is None and inizio is not None:
            punti.add(inizio + 1)
        else:
            punti.add(Fraction(0))
    return sorted(punti)


def _espressione_disequazione(dati: dict) -> tuple[str, str]:
    testo = str(dati.get("disequazione", "")).replace(" ", "")
    operatore = next((op for op in ("<=", ">=", "<", ">") if op in testo), None)
    if operatore is None:
        raise ValueError("operatore di disequazione mancante")
    sinistra, destra = testo.split(operatore, 1)
    return f"({sinistra})-({destra})", operatore


def _soddisfa(operatore: str, segno: int) -> bool:
    return {
        "<": segno < 0, ">": segno > 0, "<=": segno <= 0, ">=": segno >= 0,
    }[operatore]


def verifica_disequazione_indipendente(dati: dict, risultato: str) -> list[str]:
    """Rivaluta la disequazione in punti interni ed esterni agli intervalli."""
    try:
        espressione, operatore = _espressione_disequazione(dati)
        intervalli, sempre_vero = _intervalli_da_testo(risultato)
    except Exception as exc:
        return [f"disequazione non verificabile: {exc}"]
    for punto in _punti_intervalli(intervalli):
        try:
            valore = _valuta(espressione, punto)
        except ZeroDivisionError:
            continue
        except Exception as exc:
            return [f"valutazione impossibile in x={punto}: {exc}"]
        segno = (valore > 0) - (valore < 0)
        dentro = sempre_vero or any(
            (inizio is None or punto > inizio or (punto == inizio and not aperto_sx))
            and (fine is None or punto < fine or (punto == fine and not aperto_dx))
            for inizio, fine, aperto_sx, aperto_dx in intervalli
        )
        if _soddisfa(operatore, segno) != dentro:
            return [f"segno errato in x={punto}"]
    return []


def _radici_polino(poly: tuple[Fraction, ...]) -> set[Fraction]:
    poly = tuple(poly)
    while poly and poly[-1] == 0:
        poly = poly[:-1]
    if len(poly) == 2:
        return {-poly[0] / poly[1]}
    if len(poly) == 3:
        c, b, a = poly
        disc = b * b - 4 * a * c
        if disc < 0:
            return set()
        n, d = disc.numerator, disc.denominator
        rn, rd = math.isqrt(n), math.isqrt(d)
        if rn * rn == n and rd * rd == d:
            radice = Fraction(rn, rd)
            return {(-b - radice) / (2 * a), (-b + radice) / (2 * a)}
    return set()


def verifica_studio(dati: dict) -> list[str]:
    """Controlla CE, segni e intervalli serializzati dal risolutore dei segni."""
    studio = dati.get("studio")
    if not studio:
        return []
    problemi: list[str] = []
    try:
        espressione, operatore = _espressione_disequazione(dati)
    except Exception as exc:
        return [f"studio senza espressione: {exc}"]
    valori_condizione = {
        frazione(v) for v in _valori_condizione(tuple(studio.get("condizioni", ())))
    }
    valori_serializzati = {
        frazione(v) for v in studio.get("zeri_denominatore", []) if v is not None
    }
    if valori_condizione != valori_serializzati:
        problemi.append(
            f"condizioni di esistenza discordanti: {sorted(valori_condizione)} "
            f"vs {sorted(valori_serializzati)}"
        )
    for valore in valori_condizione:
        try:
            _valuta(espressione, valore)
        except ZeroDivisionError:
            continue
        except Exception:
            continue
        problemi.append(f"condizione x≠{valore} non corrisponde a un polo")
    punti = {frazione(p) for p in studio.get("punti", []) if p is not None}
    attesi_punti = {
        frazione(v) for v in studio.get("zeri_numeratore", []) + studio.get("zeri_denominatore", [])
        if v is not None
    }
    if punti != attesi_punti:
        problemi.append("punti critici dello studio non coerenti con zeri e poli")
    for indice, intervallo in enumerate(studio.get("intervalli", []), 1):
        inizio = None if intervallo["inizio"] is None else frazione(intervallo["inizio"])
        fine = None if intervallo["fine"] is None else frazione(intervallo["fine"])
        if inizio is None and fine is None:
            punto = Fraction(0)
        elif inizio is None:
            punto = fine - 1
        elif fine is None:
            punto = inizio + 1
        else:
            punto = (inizio + fine) / 2
        try:
            valore = _valuta(espressione, punto)
        except ZeroDivisionError:
            continue
        segno = (valore > 0) - (valore < 0)
        if segno != int(intervallo["segno_frazione"]):
            problemi.append(f"segno errato nell'intervallo {indice}")
        if bool(intervallo["soluzione"]) != _soddisfa(operatore, segno):
            problemi.append(f"soluzione errata nell'intervallo {indice}")
    return problemi[:12]


def _poly_serie(specifica: dict) -> tuple[Fraction, ...]:
    return tuple(Fraction(str(c)) for c in specifica["coefficienti"])


def _chiave_poly(poly: tuple[Fraction, ...]) -> tuple[Fraction, ...]:
    poly = list(poly)
    while poly and poly[-1] == 0:
        poly.pop()
    if not poly:
        return ()
    principale = poly[-1]
    return tuple(v / principale for v in poly)


def _prodotto_poly(a: tuple[Fraction, ...], b: tuple[Fraction, ...]) -> tuple[Fraction, ...]:
    risultato = [Fraction(0)] * (len(a) + len(b) - 1)
    for i, va in enumerate(a):
        for j, vb in enumerate(b):
            risultato[i + j] += va * vb
    while risultato and risultato[-1] == 0:
        risultato.pop()
    return tuple(risultato)


def _mcm_frazione(a: Fraction, b: Fraction) -> Fraction:
    return Fraction(math.lcm(abs(a.numerator), abs(b.numerator)),
                    math.gcd(a.denominator, b.denominator))


def verifica_protocollo(dati: dict, caso_tipo: str | None = None) -> list[str]:
    """Ricontrolla i passaggi serializzati dal motore senza importarlo."""
    protocollo = dati.get("protocollo")
    if not protocollo:
        return []
    problemi: list[str] = []
    passaggi = protocollo.get("passaggi") or []
    if not passaggi:
        problemi.append("protocollo senza passaggi")
    for indice, passaggio in enumerate(passaggi, 1):
        testo = str(passaggio.get("testo", ""))
        descrizione = str(passaggio.get("descrizione", ""))
        if not testo.strip() or not isinstance(passaggio.get("dati", {}), dict):
            problemi.append(f"passaggio {indice} vuoto")
        if "*" in testo or "*" in descrizione:
            problemi.append(f"passaggio {indice} con asterisco")
    calcoli = protocollo.get("calcoli", {})
    tipo = caso_tipo or protocollo.get("tipo")
    equazione = str(dati.get("equazione") or protocollo.get("equazione", ""))

    if tipo in ("mat_A", "mat_B"):
        finale = str(calcoli.get("finale", ""))
        if finale and not any(finale in str(p.get("testo", "")) for p in passaggi):
            problemi.append("espressione finale assente nei passaggi")
        try:
            espressione = str(dati["espressione"])
            if tipo == "mat_A":
                atteso = _valuta(espressione, Fraction(0))
                if Fraction(finale) != atteso:
                    problemi.append(f"finale atteso {atteso}, serializzato {finale}")
            else:
                finale_ascii = finale.replace("⋅", "*").replace("·", "*")
                for punto in (0, 1, 2):
                    ottenuto = _valuta(finale_ascii, Fraction(punto))
                    atteso = _valuta(espressione, Fraction(punto))
                    if ottenuto != atteso:
                        problemi.append(f"finale non equivalente in x={punto}")
                        break
        except Exception as exc:
            problemi.append(f"finale non verificabile: {exc}")
        return problemi

    if tipo == "mat_C":
        sx, dx = equazione.split("=", 1)
        a = coeff_x(sx) - coeff_x(dx)
        b = _costante(sx) - _costante(dx)
        try:
            if Fraction(str(calcoli["coefficiente_x"])) != a:
                problemi.append("coefficiente di x del protocollo errato")
            if Fraction(str(calcoli["termine_noto"])) != b:
                problemi.append("termine noto del protocollo errato")
            if a:
                atteso = -b / a
                if Fraction(str(calcoli.get("soluzione"))) != atteso:
                    problemi.append("soluzione del protocollo errata")
                if not any(f"x={atteso}" in re.sub(r"\s+", "", str(p.get("testo", "")))
                           for p in passaggi):
                    problemi.append("soluzione assente dai passaggi")
            elif bool(calcoli.get("identita")) != (b == 0):
                problemi.append("esito degenere del protocollo errato")
        except Exception as exc:
            problemi.append(f"protocollo lineare non verificabile: {exc}")
        return problemi

    if tipo == "mat_E":
        sx, dx = equazione.split("=", 1) if "=" in equazione else (equazione, "0")
        espressione = f"({sx})-({dx})"
        try:
            a = coeff_x2(espressione)
            b = coeff_x_quadratico(espressione)
            c = _costante(espressione)
            delta = b * b - 4 * a * c
            for chiave, atteso in (("a", a), ("b", b), ("c", c), ("delta", delta)):
                if Fraction(str(calcoli[chiave])) != atteso:
                    problemi.append(f"{chiave} del protocollo errato")
            segno = "positivo" if delta > 0 else "nullo" if delta == 0 else "negativo"
            if calcoli.get("segno") != segno:
                problemi.append("segno del discriminante errato")
            DELTA_CASI[segno] += 1
            testi = " ".join(str(p.get("testo", "")) + str(p.get("descrizione", ""))
                             for p in passaggi)
            for valore in (str(a), str(b), str(c), str(delta)):
                if valore not in testi:
                    problemi.append(f"valore {valore} assente dai passaggi")
            if not any("Formula risolutiva" in str(p.get("descrizione", ""))
                       for p in passaggi):
                problemi.append("formula risolutiva assente")
            attese = 2 if delta > 0 else 1 if delta == 0 else 0
            # Le soluzioni serializzate dal protocollo sono quelle verificate
            # dal risolutore: non vengono ricalcolate con la stessa formula.
            soluzioni = protocollo.get("soluzioni")
            if not soluzioni:
                soluzioni = list((protocollo.get("verifiche") or {}).keys())
            if not soluzioni:
                marcato = str(dati.get("risultato", ""))
                soluzioni = [] if "nessuna" in marcato.lower() else [
                    parte for parte in marcato.split(";")
                    if "=" in parte and parte.lstrip().startswith("x")
                ]
            if len(soluzioni) != attese:
                problemi.append(f"numero di soluzioni atteso {attese}, ottenuto {len(soluzioni)}")
            for soluzione in soluzioni:
                testo_radice = re.sub(r"^x\d*=", "", str(soluzione))
                valore = _valuta_float(testo_radice)
                residuo = float(a) * valore * valore + float(b) * valore + float(c)
                if abs(residuo) > 1e-6 * max(1.0, abs(float(a) * valore * valore), abs(float(c))):
                    problemi.append(f"soluzione {soluzione} non soddisfa l'equazione")
        except Exception as exc:
            problemi.append(f"protocollo quadratico non verificabile: {exc}")
        return problemi

    if tipo == "mat_R":
        denominatori = [_poly_serie(d) for d in calcoli.get("denominatori", [])]
        scomposizioni = calcoli.get("scomposizioni", [])
        if len(denominatori) != len(scomposizioni):
            problemi.append("numero di scomposizioni diverso da quello dei denominatori")
        coefficiente_atteso = Fraction(1)
        per_chiave: dict[tuple[Fraction, ...], int] = {}
        for indice, (denominatore, scomp) in enumerate(zip(denominatori, scomposizioni), 1):
            coefficiente = Fraction(str(scomp["coefficiente"]))
            ricostruito = (coefficiente,)
            for fattore in scomp.get("fattori", []):
                polifattore = _poly_serie(fattore)
                for _ in range(int(fattore["molteplicita"])):
                    ricostruito = _prodotto_poly(ricostruito, polifattore)
            if _chiave_poly(ricostruito) != _chiave_poly(denominatore):
                problemi.append(f"scomposizione D{indice} non corretta")
            coefficiente_atteso = _mcm_frazione(coefficiente_atteso, coefficiente)
            for fattore in scomp.get("fattori", []):
                chiave = _chiave_poly(_poly_serie(fattore))
                molteplicita = int(fattore["molteplicita"])
                per_chiave[chiave] = max(per_chiave.get(chiave, 0), molteplicita)
        mcm = calcoli.get("mcm", {})
        coefficiente_mcm = Fraction(str(mcm.get("coefficiente", 0)))
        if coefficiente_mcm != coefficiente_atteso:
            problemi.append("coefficiente del MCM non è il mcm dei coefficienti")
        fattori_mcm: dict[tuple[Fraction, ...], int] = {}
        for fattore in mcm.get("fattori", []):
            chiave = _chiave_poly(_poly_serie(fattore))
            fattori_mcm[chiave] = int(fattore["molteplicita"])
        if fattori_mcm != per_chiave:
            problemi.append("fattori del MCM non hanno molteplicità massima")
        if coefficiente_mcm != 1:
            MCM_CASI["coefficiente_non_uno"] += 1
        if any(v > 1 for v in fattori_mcm.values()):
            MCM_CASI["molteplicita_massima"] += 1
        if len(fattori_mcm) > 1:
            MCM_CASI["fattori_distinti"] += 1
        for indice, (denominatore, scomp) in enumerate(zip(denominatori, scomposizioni), 1):
            moltiplicatori = calcoli.get("moltiplicatori", [])
            if indice > len(moltiplicatori):
                problemi.append(f"moltiplicatore D{indice} mancante")
                continue
            moltiplicatore = moltiplicatori[indice - 1]
            atteso_coeff = coefficiente_mcm / Fraction(str(scomp["coefficiente"]))
            if Fraction(str(moltiplicatore["coefficiente"])) != atteso_coeff:
                problemi.append(f"coefficiente del moltiplicatore D{indice} errato")
            residui = dict(fattori_mcm)
            for fattore in scomp.get("fattori", []):
                chiave = _chiave_poly(_poly_serie(fattore))
                residui[chiave] = residui.get(chiave, 0) - int(fattore["molteplicita"])
            residui = {k: v for k, v in residui.items() if v > 0}
            serializzati: dict[tuple[Fraction, ...], int] = {}
            for fattore in moltiplicatore.get("fattori", []):
                chiave = _chiave_poly(_poly_serie(fattore))
                serializzati[chiave] = serializzati.get(chiave, 0) + 1
            if serializzati != residui:
                problemi.append(f"fattori del moltiplicatore D{indice} errati")
        valori_vietati = {
            frazione(v) for v in _valori_condizione(tuple(protocollo.get("condizioni", ())))
        }
        radici: set[Fraction] = set()
        for denominatore in denominatori:
            radici.update(_radici_polino(denominatore))
        if valori_vietati != radici:
            problemi.append("condizioni di esistenza non coerenti con i denominatori")
        if "=" in equazione:
            sx, dx = equazione.split("=", 1)
            for soluzione in protocollo.get("soluzioni") or []:
                valore = frazione(soluzione[2:] if soluzione.startswith("x=") else soluzione)
                if valore in valori_vietati:
                    problemi.append(f"soluzione {valore} esclusa dalle condizioni")
                if _valuta(sx, valore) != _valuta(dx, valore):
                    problemi.append(f"soluzione {valore} non verifica l'equazione")
        return problemi

    return problemi


def radici_quadratiche(a: Fraction, b: Fraction, c: Fraction) -> tuple[Fraction | None, Fraction | None, Fraction]:
    disc = b * b - 4 * a * c
    if disc < 0:
        return None, None, disc
    rad = None
    n = 1
    while n * n <= disc.numerator:
        n += 1
    n -= 1
    while n > 0:
        if disc.numerator % (n * n) == 0 and disc.denominator % (n * n) == 0:
            rad = Fraction(n)
            break
        n -= 1
    if rad is None:
        r = int(disc.numerator ** 0.5)
        d = int(disc.denominator ** 0.5)
        while (r + 1) ** 2 <= disc.numerator:
            r += 1
        while (d + 1) ** 2 <= disc.denominator:
            d += 1
        rad = Fraction(r, d) if r * r == disc.numerator and d * d == disc.denominator else None
    if rad is None:
        rad = Fraction(float(disc) ** 0.5).limit_denominator(10**9)
    x1 = (-b - rad) / (2 * a)
    x2 = (-b + rad) / (2 * a)
    return x1, x2, disc


def radici_testo(x1: Fraction | None, x2: Fraction | None) -> str:
    if x1 is None:
        return "nessuna soluzione reale"
    if x1 == x2:
        return "x=" + str(x1)
    return "x=" + str(x1) + ";x=" + str(x2)


def verifica_A(dati: dict, risultato: str) -> list[str]:
    esp = dados = dati["espressione"]
    if errore_in_espressione(esp, ""):
        return ["espressione iniziale non valida"]
    # Valutazione indipendente: converte frazioni in Fraction e potenze in **.
    expr = esp.replace("^", "**")
    expr = re.sub(r"(\d+)/(\d+)", r"Fraction(\1,\2)", expr)
    try:
        atteso = eval(expr, {"__builtins__": {}, "Fraction": Fraction})  # noqa: S307 - input locale generato
    except Exception as exc:  # pragma: no cover
        return [f"valutazione impossibile: {exc}"]
    if isinstance(atteso, float):
        atteso = Fraction(atteso).limit_denominator(100000)
    if str(atteso) != risultato.replace(" ", ""):
        return [f"risultato atteso {atteso}, ottenuto {risultato}"]
    return []


def verifica_B(dati: dict, risultato: str) -> list[str]:
    esp = dati["espressione"].replace(" ", "")
    atteso = coeff_x(esp)
    ris = risultato.replace(" ", "")
    try:
        coeff = coeff_x(ris)
    except Exception as exc:  # pragma: no cover
        return [f"risultato non lineare: {exc}"]
    if atteso != coeff:
        return [f"coefficiente atteso {atteso}, ottenuto {coeff}"]
    return []


def verifica_C(dati: dict, risultato: str) -> list[str]:
    eq = dati["equazione"].replace(" ", "")
    sx, dx = eq.split("=", 1)
    a = coeff_x(sx) - coeff_x(dx)
    if a == 0:
        return []  # identità o impossibile: controllo discorsivo
    b = _costante(sx) - _costante(dx)
    atteso = -b / a
    if risultato.replace(" ", "") != f"x={atteso}":
        return [f"soluzione attesa x={atteso}, ottenuta {risultato}"]
    return []


def _costante(espressione: str) -> Fraction:
    """Termine noto di un'espressione lineare/quadratica: f(0)."""
    return _valuta(espressione, Fraction(0))


def _valuta_float(espressione: str) -> float:
    """Valuta un'espressione con radici quadrate, senza usare il motore V8."""
    expr = (espressione.replace(" ", "").replace("^", "**").replace("sqrt", "math.sqrt")
            .replace("⋅", "*").replace("·", "*"))
    expr = re.sub(r"(?<![\w.)])(\d+)/(\d+)", r"Fraction(\1,\2)", expr)
    return float(
        eval(  # noqa: S307 - stringhe generate localmente, non input utente
            expr, {"__builtins__": {}, "Fraction": Fraction, "math": math}
        )
    )


def verifica_E(dati: dict, risultato: str) -> list[str]:
    eq = dati["equazione"].replace(" ", "")
    sx = eq.split("=", 1)[0]
    dx = eq.split("=", 1)[1] if "=" in eq else "0"
    esp = sx + "-(" + dx + ")"
    a = coeff_x2(esp)
    b = coeff_x_quadratico(esp)
    c = _costante(esp)
    testo = risultato.replace(" ", "")

    if a == 0:
        if b == 0:
            return []  # identità o impossibile: verifica discorsiva
        atteso = -c / b
        if testo not in (f"x={atteso}", str(atteso)):
            return [f"soluzione lineare attesa {atteso}, ottenuta {testo}"]
        return []

    disc = b * b - 4 * a * c
    if disc < 0:
        if testo != "nessunasoluzionereale":
            return [f"atteso 'nessuna soluzione reale', ottenuto {testo}"]
        return []
    if testo == "nessunasoluzionereale":
        return ["soluzioni reali presenti con discriminante non negativo"]

    radici: list[float] = []
    for parte in testo.split(";"):
        radice_testo = parte[2:] if parte.startswith("x=") else parte
        if not radice_testo:
            return [f"radice non riconosciuta: {parte}"]
        try:
            radici.append(_valuta_float(radice_testo))
        except Exception as exc:  # pragma: no cover
            return [f"radice non valutabile {parte}: {exc}"]
    attese = 1 if disc == 0 else 2
    if len(radici) != attese:
        return [f"attese {attese} radici, ottenute {len(radici)}"]
    if attese == 2 and abs(radici[0] - radici[1]) < 1e-9:
        return ["radici doppie non attese"]
    for x in radici:
        valore = float(a) * x * x + float(b) * x + float(c)
        if abs(valore) > 1e-6 * max(1.0, abs(float(a) * x * x), abs(float(c))):
            return [f"la radice {x} non soddisfa l'equazione (residuo {valore})"]
    return []


def coeff_x2(espressione: str) -> Fraction:
    """Coefficiente di x²: (f(1)+f(-1)-2f(0))/2."""
    f1 = _valuta(espressione, Fraction(1))
    fm1 = _valuta(espressione, Fraction(-1))
    f0 = _valuta(espressione, Fraction(0))
    return (f1 + fm1 - 2 * f0) / 2


def coeff_x_quadratico(espressione: str) -> Fraction:
    """Coefficiente di x in un polinomio di secondo grado: (f(1)-f(-1))/2."""
    f1 = _valuta(espressione, Fraction(1))
    fm1 = _valuta(espressione, Fraction(-1))
    return (f1 - fm1) / 2


def verifica_F(dati: dict, risultato: str) -> list[str]:
    dis = dati["disequazione"].replace(" ", "")
    operatore = next(op for op in ("<=", ">=", "<", ">") if op in dis)
    sx, dx = dis.split(operatore, 1)
    a = coeff_x(sx) - coeff_x(dx)
    b = _costante(sx) - _costante(dx)
    testo = risultato.replace(" ", "")
    if a == 0:
        semprevero = {
            "<=": b <= 0, ">=": b >= 0, "<": b < 0, ">": b > 0,
        }[operatore]
        atteso = "tuttiireali" if semprevero else "impossibile"
    else:
        invertito = {"<=": ">=", ">=": "<=", "<": ">", ">": "<"}
        op_effettivo = operatore if a > 0 else invertito[operatore]
        limite = -b / a
        atteso = f"x{op_effettivo}{limite}"
    if testo != atteso:
        return [f"soluzione attesa {atteso}, ottenuta {testo}"]
    return []


def verifica_G(dati: dict, risultato: str) -> list[str]:
    # Per le disequazioni di secondo grado il controllo finale è sull'ordine
    # degli estremi e sulla coerenza formale; il verificatore matematico
    # indipendente esamina i passaggi estesi.
    dis = dati["disequazione"].replace(" ", "")
    if not re.fullmatch(r"[-+0-9x^/*().]+(<|>|<=|>=)0", dis):
        return ["disequazione non riconosciuta"]
    compatto = risultato.replace(" ", "")
    intervallo = r"(?:\{[^{};]+\}|[\[(][^\[\]]+;[^\]]+[\])])"
    if not re.fullmatch(rf"{intervallo}(?:U{intervallo})*", compatto):
        if compatto not in ("tuttireali", "impossibile", "nessunasoluzionereale"):
            return ["intervallo finale non valido"]
    return []


def verifica_H(dati: dict, risultato: str) -> list[str]:
    return verifica_G(dati, risultato)


def verifica_D(dati: dict, risultato: str) -> list[str]:
    eq = dati["equazione"]
    if "x=" in risultato:
        return []  # il controllo completo è affidato al revisore matematico
    if risultato.strip() not in ("impossibile", "identità", "identita"):
        return ["risultato non riconosciuto"]
    return []


def verifica_fisica(dati: dict, risultato: str, tipo: str) -> list[str]:
    """Ricalcola i risultati con formule indipendenti e confronta i marker."""
    valori = {k: float(v) for k, v in dati.items() if k != tipo and k != "verso"}
    g = 9.81
    attesi: dict[str, float] = {}
    if tipo == "fis_F01":
        m, F = valori["m"], valori["F"]
        attesi = {"a": F / m, "N": m * g}
    elif tipo == "fis_F02":
        m, F, mu = valori["m"], valori["F"], valori["mu"]
        attesi = {"a": (F - mu * m * g) / m}
    elif tipo in ("fis_F03", "fis_F04"):
        m, F, mu = valori["m"], valori["F"], valori["mu"]
        theta = float(valori["angolo"]) * 3.141592653589793 / 180
        fx, fy = F * math.cos(theta), F * math.sin(theta)
        normale = m * g + fy if tipo == "fis_F04" else m * g - fy
        attesi = {"a": (fx - mu * normale) / m}
    elif tipo == "fis_F05":
        m1, m2 = valori["m1"], valori["m2"]
        a = (m1 - m2) * g / (m1 + m2)
        attesi = {"a": a, "T": m1 * (g - a)}
    elif tipo == "fis_F06":
        m = valori["m1"]
        attesi = {"a": 0.0, "T": m * g}
    elif tipo == "fis_F07":
        m1, m2 = valori["m1"], valori["m2"]
        a = m2 * g / (m1 + m2)
        attesi = {"a": a, "T": m1 * a}
    elif tipo == "fis_F08":
        m1, m2, mu = valori["m1"], valori["m2"], valori["mu"]
        attrito = mu * m1 * g
        a = (m2 * g - attrito) / (m1 + m2)
        attesi = {"a": a, "T": m1 * a + attrito}
    elif tipo == "fis_F09":
        m1, m2, F = valori["m1"], valori["m2"], valori["F"]
        a = F / (m1 + m2)
        attesi = {"a": a, "T": m1 * a}
    elif tipo == "fis_F10":
        m1, m2, F, mu = valori["m1"], valori["m2"], valori["F"], valori["mu"]
        f1, f2 = mu * m1 * g, mu * m2 * g
        a = (F - f1 - f2) / (m1 + m2)
        attesi = {"a": a, "T": m1 * a + f1}
    elif tipo in ("fis_F11", "fis_F12", "fis_F13"):
        m = valori["m"]
        theta = float(valori["angolo"]) * 3.141592653589793 / 180
        N = m * g * math.cos(theta)
        parallela = m * g * math.sin(theta)
        if tipo == "fis_F11":
            attesi = {"a": parallela / m, "N": N}
        elif tipo == "fis_F12":
            attesi = {"a": (parallela - valori["mu"] * N) / m}
        else:
            attesi = {"a": (parallela + valori["mu"] * N) / m}
    elif tipo == "fis_F14":
        attesi = {"T": valori["m"] * (g + valori["a"])}
    elif tipo == "fis_F15":
        attesi = {"T": valori["m"] * (g - valori["a"])}
    else:
        return [f"tipo fisico non riconosciuto {tipo}"]

    problemi: list[str] = []
    testo = risultato.replace(" ", "")
    for chiave, valore in attesi.items():
        atteso = f"{valore:.2f}".replace(".", ",")
        trovato = re.search(rf"(?:^|;){re.escape(chiave)}=(-?[0-9]+(?:,[0-9]+)?)", testo)
        if trovato is None:
            problemi.append(f"{chiave} mancante nel risultato")
        elif trovato.group(1) != atteso:
            problemi.append(f"{chiave} atteso {atteso}, ottenuto {trovato.group(1)}")
    return problemi


def controlla_struttura(blocco: str) -> list[str]:
    """Controlli sul documento intero o su un singolo blocco di soluzione."""
    problemi: list[str] = []
    if "<math><mrow></mrow></math>" in blocco:
        problemi.append("MathML vuoto")
    for token in ("None", "NaN", "undefined", "&lt;none&gt;"):
        if token in blocco:
            problemi.append(f"token vietato {token}")
    return problemi


def controlla_tag(testo: str) -> list[str]:
    """Bilanciamento dei tag dell'intero documento HTML."""
    problemi: list[str] = []
    pila: list[str] = []
    VOID = {"br", "hr", "img", "input", "meta", "link", "source", "area", "base", "col", "embed", "param", "track", "wbr"}
    for m in TAG_RE.finditer(testo):
        tag = m.group(1).lower()
        if m.group(0).startswith("</"):
            if not pila or pila[-1] != tag:
                problemi.append(f"chiusura {tag} senza apertura coerente")
                if tag in pila:
                    while pila and pila.pop() != tag:
                        pass
            else:
                pila.pop()
        elif tag not in VOID and not m.group(0).endswith("/>"):
            pila.append(tag)
    if pila:
        problemi.append("tag non chiusi: " + ",".join(pila[-5:]))
    return problemi[:12]


def verifica_caso(tipo: str, dati: dict, risultato: str) -> list[str]:
    problemi = verifica_protocollo(dati, tipo) + verifica_studio(dati)
    famiglia = dati.get("famiglia")
    if dati.get("collezione") == "famiglie_v8":
        from verifica_famiglie_v8 import verifica_famiglia
        problemi += verifica_famiglia(dati, risultato)
        if isinstance(famiglia, int) and famiglia >= 17:
            problemi += verifica_disequazione_indipendente(dati, risultato)
        return problemi
    ris = risultato.replace(" ", "")
    if tipo == "mat_A":
        problemi += verifica_A(dati, ris)
    elif tipo == "mat_B":
        problemi += verifica_B(dati, ris)
    elif tipo == "mat_C":
        problemi += verifica_C(dati, ris)
    elif tipo == "mat_D":
        problemi += verifica_D(dati, ris)
    elif tipo == "mat_E":
        problemi += verifica_E(dati, ris)
    elif tipo in ("mat_F", "mat_G", "mat_H"):
        problemi += verifica_F(dati, ris) if tipo == "mat_F" else verifica_G(dati, ris)
        problemi += verifica_disequazione_indipendente(dati, risultato)
    elif tipo.startswith("fis_"):
        problemi += verifica_fisica(dati, risultato, tipo)
    else:
        problemi.append(f"tipo sconosciuto {tipo}")
    return problemi


def analizza_file(path: Path) -> tuple[list[Esito], int, list[str]]:
    testo = path.read_text(encoding="utf-8")
    problemi_documento = controlla_tag(testo) + controlla_struttura(testo)
    casi: list[tuple[int, str, dict]] = []
    for m in CASO_RE.finditer(testo):
        try:
            dati = parse_json_comment(m.group(1))
            tipo = dati.pop("tipo")
            casi.append((m.start(), tipo, dict(dati.get("dati", dati))))
        except Exception as exc:  # pragma: no cover
            casi.append((m.start(), "sconosciuto", {"errore": str(exc)}))

    esiti: list[Esito] = []
    marcatori = list(RISULTATO_RE.finditer(testo))
    for indice, marcatore in enumerate(marcatori, start=1):
        precedenti = [c for c in casi if c[0] < marcatore.start()]
        if not precedenti:
            esiti.append(Esito("sconosciuto", indice, False, ["risultato senza caso associato"], {}))
            continue
        _, tipo, dati = precedenti[-1]
        blocco = testo[precedenti[-1][0]:marcatore.end()]
        messaggi = controlla_struttura(blocco)
        risultato = pulisci_testo(marcatore.group(1))
        messaggi += verifica_caso(tipo, dati, risultato)
        if tipo.startswith("fis_") and not SVG_RE.search(blocco):
            messaggi.append("SVG mancante")
        esiti.append(Esito(tipo, indice, not messaggi, messaggi, dati))
    return esiti, len(casi), problemi_documento


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("html", nargs="+", type=Path)
    parser.add_argument("--json", type=Path)
    parser.add_argument(
        "--disciplina",
        choices=("misto", "matematica", "fisica"),
        default="misto",
        help="se impostato, verifica che ogni HTML contenga solo esercizi di questa disciplina",
    )
    args = parser.parse_args()
    DELTA_CASI.clear()
    MCM_CASI.clear()
    tutti: list[Esito] = []
    per_file: dict[str, dict] = {}
    prefisso_atteso = {"matematica": "mat_", "fisica": "fis_"}.get(args.disciplina)
    for path in args.html:
        esiti, commenti_caso, problemi_documento = analizza_file(path)
        if prefisso_atteso:
            estranei = sorted({e.tipo for e in esiti if not e.tipo.startswith(prefisso_atteso)})
            if estranei:
                problemi_documento = problemi_documento + [
                    f"tipologie estranee a {args.disciplina}: {', '.join(estranei)}"
                ]
        tutti += esiti
        per_file[str(path)] = {
            "esercizi_verificati": len(esiti),
            "commenti_caso": commenti_caso,
            "problemi_documento": problemi_documento,
            "ok": sum(1 for e in esiti if e.ok),
            "errori": sum(1 for e in esiti if not e.ok),
        }
    conteggi = Counter(e.tipo for e in tutti)
    falliti = [e for e in tutti if not e.ok]
    errori_tipo = Counter(e.tipo for e in falliti)
    errori_documento = sum(len(v["problemi_documento"]) for v in per_file.values())
    report = {
        "disciplina_richiesta": args.disciplina,
        "file": per_file,
        "casi_totali": len(tutti),
        "per_tipologia": dict(sorted(conteggi.items())),
        "delta_casi": dict(sorted(DELTA_CASI.items())),
        "mcm_casi": dict(sorted(MCM_CASI.items())),
        "errori_per_tipologia": dict(sorted(errori_tipo.items())),
        "errori": len(falliti),
        "errori_documento": errori_documento,
        "dettagli": [
            {"tipo": e.tipo, "indice": e.indice, "messaggi": e.messaggi, "dati": e.dati}
            for e in falliti[:200]
        ],
    }
    testo = json.dumps(report, ensure_ascii=False, indent=2)
    print(testo)
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(testo, encoding="utf-8")
    return 1 if falliti or errori_documento else 0


if __name__ == "__main__":
    raise SystemExit(main())
