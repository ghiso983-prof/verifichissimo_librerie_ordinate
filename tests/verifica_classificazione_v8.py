"""Verifica della forma normale e della classificazione grado 1 / grado 2.

La batteria è divisa per categorie esplicite:

* equazioni di secondo grado;
* equazioni di primo grado;
* equazioni che non sono né di primo né di secondo grado (generiche, fratte,
  goniometriche);
* identità e impossibili, comprese ``1=1``, ``1=2``, ``0*x=0`` e ``0*x=1``.

Copre sia il motore simbolico sia il generatore ``mat_E``: quest'ultimo non
deve più etichettare come "secondo grado" un'equazione che, ridotta, ha
coefficiente ``a = 0``.
"""

from __future__ import annotations

import html
import json
import random
import re
from fractions import Fraction
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
for percorso in (ROOT, ROOT / "metodi"):
    if str(percorso) not in sys.path:
        sys.path.insert(0, str(percorso))

from Motore import equazioni, espressioni  # noqa: E402
from collaudo_v8_matematica import mat_E  # noqa: E402

ERRORI: list[str] = []

SECONDO_GRADO = (
    "x^2-5*x+6=0",
    "x*x-5*x+6=0",
    "2*x^2+4*x-6=0",
    "(x+2)^2=0",
    "3*x^2+1=0",
    "x^2-2=0",
    "sqrt(4)*x^2-x=0",
)

PRIMO_GRADO = (
    "x-3=0",
    "2*x+1=x-3",
    "5=2*x+1",
    "(x+1)^2-(x-1)^2=0",
)

NESSUN_TIPO = {
    "x^3-x=0": "generica",
    "x*y=1": "generica",
    "1/x+1=0": "fratta",
    "2*sen(x)+3*sen(x)=0": "goniometrica",
    "sen(x)+cos(x)=0": "goniometrica",
}

IDENTITA_IMPOSSIBILI = {
    "1=1": True,
    "1=2": False,
    "2+3=5": True,
    "0*x=0": True,
    "0*x=1": False,
    "2<3": True,
    "2>3": False,
}


def controlla(condizione: bool, messaggio: str) -> None:
    if not condizione:
        ERRORI.append(messaggio)


def verifica_forma_normale() -> None:
    casi = {
        "2*x+3*x": [0, Fraction(5)],
        "x*x-5*x+6": [Fraction(6), Fraction(-5), Fraction(1)],
        "(x+1)^2-(x-1)^2": [Fraction(0), Fraction(4)],
        "x^3-x": [Fraction(0), Fraction(-1), Fraction(0), Fraction(1)],
    }
    for testo, attesi in casi.items():
        forma = espressioni(testo).forma_normale()
        controlla(forma.coefficienti() == attesi,
                  f"{testo}: coefficienti {forma.coefficienti()}, attesi {attesi}")

    controlla(espressioni("sen(x)+cos(x)").classifica() == "non_polinomiale",
              "sen(x)+cos(x) classificata come polinomiale")
    controlla(espressioni("2*sen(x)+3*sen(x)").classifica() == "non_polinomiale",
              "termini con funzioni uguali non restano non polinomiali")
    controlla(espressioni("sqrt(4)*x^2-x").classifica() == "secondo_grado",
              "funzione con argomento costante non trattata come fattore costante")
    controlla(espressioni("sen(x)*x^2").classifica() == "non_polinomiale",
              "funzione con argomento variabile accettata come fattore polinomiale")


def verifica_famiglie() -> None:
    attesi: dict[str, str] = {}
    attesi.update({equazione: "secondo_grado" for equazione in SECONDO_GRADO})
    attesi.update({equazione: "primo_grado" for equazione in PRIMO_GRADO})
    attesi.update(NESSUN_TIPO)
    attesi.update({equazione: "numerica" for equazione in IDENTITA_IMPOSSIBILI})

    for equazione_testo, famiglia_attesa in attesi.items():
        ottenuta = equazioni.da_testo(equazione_testo).famiglia()
        controlla(ottenuta == famiglia_attesa,
                  f"{equazione_testo}: famiglia {ottenuta}, attesa {famiglia_attesa}")


def verifica_risoluzioni() -> None:
    casi = {
        "x-3=0": [(3, 1)],
        "2*x+1=x-3": [(-4, 1)],
        "5=2*x+1": [(2, 1)],
        "(x+1)^2-(x-1)^2=0": [(0, 1)],
        "x*x-5*x+6=0": [(2, 1), (3, 1)],
        "x^2-5*x+6=0": [(2, 1), (3, 1)],
        "(x+2)^2=0": [(-2, 1)],
        "2*x^2+4*x-6=0": [(-3, 1), (1, 1)],
        "3*x^2+1=0": [],
        "1/x+1=0": [(-1, 1)],
    }
    for equazione_testo, soluzioni_attese in casi.items():
        soluzioni = equazioni.da_testo(equazione_testo).risolvi()["soluzioni"]
        controlla(soluzioni == soluzioni_attese,
                  f"{equazione_testo}: soluzioni {soluzioni}, attese {soluzioni_attese}")

    irrazionali = equazioni.da_testo("x^2-2=0").risolvi()["soluzioni"]
    controlla(len(irrazionali) == 2 and all("√2" in str(s) for s in irrazionali),
              f"x^2-2=0: attese due radici con √2, ottenute {irrazionali}")

    for equazione_testo in ("x^3-x=0", "x*y=1",
                            "2*sen(x)+3*sen(x)=0", "sen(x)+cos(x)=0"):
        soluzioni = equazioni.da_testo(equazione_testo).risolvi()["soluzioni"]
        controlla(soluzioni is None,
                  f"{equazione_testo}: nessun risolutore previsto, ottenuto {soluzioni}")


def verifica_identita_e_impossibili() -> None:
    for equazione_testo, atteso in IDENTITA_IMPOSSIBILI.items():
        risultato = equazioni.da_testo(equazione_testo).risolvi()
        controlla(risultato["soluzioni"] is atteso,
                  f"{equazione_testo}: esito {risultato['soluzioni']}, atteso {atteso}")


def verifica_mat_E() -> None:
    for seed in range(60):
        random.seed(seed)
        testo, soluzione = mat_E()
        corrispondenza = re.search(r"V8CASO (.*?)-->", testo)
        if corrispondenza is None:
            ERRORI.append(f"seed {seed}: marcatore V8CASO assente")
            continue
        payload = json.loads(html.unescape(corrispondenza.group(1)))
        dati = payload["dati"]
        equazione_testo = dati["equazione"]
        famiglia = equazioni.da_testo(equazione_testo).famiglia()
        controlla(famiglia == "secondo_grado",
                  f"seed {seed}: {equazione_testo} classificata {famiglia}")
        controlla(dati["variante"] != "primo_grado",
                  f"seed {seed}: variante primo_grado in mat_E")
        controlla("Risolvi l'equazione di secondo grado" in testo,
                  f"seed {seed}: titolo di secondo grado assente")
        controlla("equazione di primo grado" not in testo
                  and "equazione di primo grado" not in soluzione,
                  f"seed {seed}: mat_E contiene ancora un caso di primo grado")


def main() -> int:
    verifica_forma_normale()
    verifica_famiglie()
    verifica_risoluzioni()
    verifica_identita_e_impossibili()
    verifica_mat_E()
    casi = (len(SECONDO_GRADO) + len(PRIMO_GRADO) + len(NESSUN_TIPO)
            + len(IDENTITA_IMPOSSIBILI) + 60)
    if ERRORI:
        print("VERIFICA_CLASSIFICAZIONE_V8: FALLITA")
        for errore in ERRORI:
            print("- " + errore)
        return 1
    print(f"VERIFICA_CLASSIFICAZIONE_V8: OK ({casi} casi: secondo grado, "
          "primo grado, nessun tipo, identità/impossibili, mat_E)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
