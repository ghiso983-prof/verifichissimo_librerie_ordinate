"""Collaudo automatico della finestra principale e dell'anteprima degli esercizi.

La GUI viene avviata con la piattaforma offscreen: non serve un server X e non
viene mostrata alcuna finestra reale. Vengono verificati i requisiti del
secondo incarico senza modificare la generazione degli esercizi né la selezione.

Eseguibile con::

    py -3.12 tests/verifica_anteprima_v8.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QTWEBENGINE_DISABLE_SANDBOX", "1")

from PySide6.QtCore import QEvent, Qt  # noqa: E402
from PySide6.QtGui import QCursor  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication, QPushButton, QWidget  # noqa: E402

from layout.adattamento_gui import area_disponibile  # noqa: E402
from layout.identificatori import ID_PAGINE  # noqa: E402
from ui.anteprima_hover import crea_anteprima, posiziona_anteprima  # noqa: E402
from ui.main_window import MainWindow  # noqa: E402

RISULTATI = ROOT / "tests" / "risultati"
ERRORI: list[str] = []
CONTROLLI = 0
DETTAGLI: list[dict[str, object]] = []


def controlla(condizione: bool, messaggio: str) -> None:
    global CONTROLLI
    CONTROLLI += 1
    if not condizione:
        ERRORI.append(messaggio)


def sezione(nome: str) -> None:
    DETTAGLI.append({"sezione": nome, "controlli": CONTROLLI})


def controlla_finestra(dialogo, pagina, etichetta: str) -> None:
    """Proprietà che valgono per tutte e tre le anteprime."""
    controlla(dialogo.parent() is pagina, f"{etichetta}: parent errato")
    controlla(bool(dialogo.windowFlags() & Qt.Tool), f"{etichetta}: non è una tool window")
    controlla(bool(dialogo.windowFlags() & Qt.FramelessWindowHint),
              f"{etichetta}: non è frameless")
    controlla(bool(dialogo.windowFlags() & Qt.WindowDoesNotAcceptFocus),
              f"{etichetta}: può ricevere il focus")
    controlla(not bool(dialogo.windowFlags() & Qt.WindowStaysOnTopHint),
              f"{etichetta}: rimane sempre sopra la finestra principale")
    controlla(dialogo.testAttribute(Qt.WA_ShowWithoutActivating),
              f"{etichetta}: mostrandosi ruba l'attivazione")
    controlla(dialogo.testAttribute(Qt.WA_TransparentForMouseEvents),
              f"{etichetta}: intercetta i click sull'elenco")
    vista = dialogo.findChild(QWidget, "visualizzatore")
    controlla(vista is not None, f"{etichetta}: visualizzatore mancante")
    if vista is not None:
        controlla(vista.testAttribute(Qt.WA_TransparentForMouseEvents),
                  f"{etichetta}: il visualizzatore intercetta i click")
    area = area_disponibile(dialogo)
    geometria = dialogo.geometry()
    controlla(geometria.left() >= area.left() and geometria.right() <= area.right()
              and geometria.top() >= area.top() and geometria.bottom() <= area.bottom(),
              f"{etichetta}: anteprima fuori dall'area visibile: {geometria}")


def verifica_lista(finestra, tab, etichetta: str) -> None:
    """Percorso comune di «Genera verifiche» e «Genera esercizi»."""
    controlla(tab._anteprima_hover is None, f"{etichetta}: anteprima iniziale presente")
    elemento = tab.exercise_list.item(0)
    tab.exercise_list.setCurrentItem(elemento)
    tab.mostra_anteprima_esercizio(elemento)
    dialogo = tab._anteprima_hover
    controlla(dialogo is not None and dialogo.isVisible(),
              f"{etichetta}: anteprima non mostrata")
    if dialogo is None:
        return
    dialogo_iniziale = dialogo
    identificativo = tab._anteprima_id
    testo = tab.ultima_anteprima
    controlla(finestra.isVisible(), f"{etichetta}: finestra principale non visibile")
    controlla(not dialogo.isActiveWindow(), f"{etichetta}: anteprima attiva")
    controlla(identificativo is not None and bool(testo),
              f"{etichetta}: contenuto o identificativo mancante")
    controlla_finestra(dialogo, tab, etichetta)

    # Segnali duplicati e passaggi rapidi: la stessa finestra viene riutilizzata
    # e il contenuto viene aggiornato solo quando cambia l'esercizio.
    tab.mostra_anteprima_esercizio(elemento)
    controlla(tab._anteprima_hover is dialogo_iniziale,
              f"{etichetta}: creata una seconda anteprima")
    controlla(tab._anteprima_id == identificativo and tab.ultima_anteprima == testo,
              f"{etichetta}: aggiornamento ridondante sullo stesso esercizio")
    if tab.exercise_list.count() > 1:
        altro = tab.exercise_list.item(1)
        tab.mostra_anteprima_esercizio(altro)
        controlla(tab._anteprima_hover is dialogo_iniziale and dialogo.isVisible(),
                  f"{etichetta}: lampeggio nel passaggio rapido tra righe")
        controlla(tab._anteprima_id != identificativo,
                  f"{etichetta}: contenuto non aggiornato cambiando riga")

    # Uscita del cursore dalla lista: sparizione immediata.
    QApplication.sendEvent(tab.exercise_list.viewport(), QEvent(QEvent.Leave))
    controlla(not dialogo.isVisible(), f"{etichetta}: anteprima non nascosta all'uscita")

    # Uscita dalla pagina: sparizione immediata anche senza evento Leave.
    tab.mostra_anteprima_esercizio(elemento)
    tab.hide()
    controlla(not dialogo.isVisible(), f"{etichetta}: anteprima rimasta cambiando pagina")
    tab.show()

    # Ricarica dell'elenco: nessuna anteprima agganciata a righe distrutte.
    tab.mostra_anteprima_esercizio(elemento)
    tab.update_exercises()
    controlla(not dialogo.isVisible(), f"{etichetta}: anteprima rimasta dopo il ricaricamento")


def verifica_livelli(finestra, tab) -> None:
    """Il percorso dei pulsanti dei livelli ha regole di uscita proprie."""
    if not tab.posizioni:
        tab.aggiungi_gruppo()
    controlla(bool(tab.posizioni), "Livelli: nessun gruppo creato")
    if not tab.posizioni:
        return
    widget = tab.posizioni[0]
    # Nella disposizione a dock il gruppo può essere in un pannello non ancora
    # mostrato: lo rendiamo visibile per poter simulare l'hover sui pulsanti.
    widget.show()
    QApplication.processEvents()
    pulsanti = list(widget._pulsanti.values())
    controlla(bool(pulsanti), "Livelli: nessun pulsante esercizio")
    if not pulsanti:
        return
    pulsante = pulsanti[0]
    esercizio = pulsante.property("esercizio")
    tab.mostra_anteprima_esercizio(esercizio)
    dialogo = tab._anteprima_hover
    controlla(dialogo is not None and dialogo.isVisible(),
              "Livelli: anteprima non mostrata")
    if dialogo is None:
        return
    controlla_finestra(dialogo, tab, "Livelli")

    # Se il cursore passa da un pulsante a un altro, l'anteprima non deve
    # lampeggiare: il Leave del primo pulsante non la nasconde.
    if len(pulsanti) > 1:
        QCursor.setPos(pulsanti[1].mapToGlobal(pulsanti[1].rect().center()))
        QApplication.sendEvent(pulsante, QEvent(QEvent.Leave))
        controlla(dialogo.isVisible(),
                  "Livelli: lampeggio passando da un pulsante all'altro")
    QCursor.setPos(finestra.mapToGlobal(finestra.rect().topLeft()))
    QApplication.sendEvent(pulsante, QEvent(QEvent.Leave))
    controlla(not dialogo.isVisible(),
              "Livelli: anteprima non nascosta uscendo dal pulsante")

    tab.mostra_anteprima_esercizio(esercizio)
    QApplication.sendEvent(widget.lista.viewport(), QEvent(QEvent.Leave))
    controlla(not dialogo.isVisible(),
              "Livelli: anteprima non nascosta uscendo dalla lista")


def verifica_posizionamento() -> None:
    """Il riquadro va a lato dell'elenco quando c'è spazio e resta sullo schermo."""
    dialogo, _vista = crea_anteprima(QApplication.instance().activeWindow())
    area = area_disponibile(dialogo)
    elenco = QWidget()
    elenco.setGeometry(100, 100, 100, 100)
    elenco.show()
    posiziona_anteprima(dialogo, elenco)
    geometria = dialogo.geometry()
    controlla(geometria.left() >= area.left() and geometria.right() <= area.right()
              and geometria.top() >= area.top() and geometria.bottom() <= area.bottom(),
              "Posizionamento: anteprima fuori dallo schermo")
    if 100 + 12 + dialogo.width() <= area.right():
        controlla(geometria.left() == 212,
                  "Posizionamento: anteprima non messa a destra dell'elenco")
        controlla(not geometria.intersects(elenco.geometry()),
                  "Posizionamento: anteprima sovrapposta all'elenco")
    elenco.setGeometry(area.right() - 120, 100, 100, 100)
    posiziona_anteprima(dialogo, elenco)
    geometria = dialogo.geometry()
    controlla(geometria.right() <= area.right() and geometria.left() >= area.left(),
              "Posizionamento: clamp sul bordo destro mancante")
    elenco.close()
    dialogo.close()


def main() -> int:
    app = QApplication.instance() or QApplication([])
    finestra = MainWindow()
    finestra.show()
    finestra.activateWindow()
    QTest.qWait(20)

    verifica_posizionamento()
    sezione("posizionamento")

    verifica_lista(finestra, finestra.generate_tab, "Genera verifiche")
    sezione("genera_verifiche")
    verifica_lista(finestra, finestra.exercises_tab, "Genera esercizi")
    sezione("genera_esercizi")
    finestra._mostra_pagina(ID_PAGINE.index("verifiche_per_livelli"))
    QTest.qWait(20)
    verifica_livelli(finestra, finestra.levels_tab)
    sezione("verifiche_per_livelli")

    # Uscita dalla finestra: deattivazione della finestra principale.
    for tab in (finestra.generate_tab, finestra.exercises_tab):
        if tab.exercise_list.count():
            tab.mostra_anteprima_esercizio(tab.exercise_list.item(0))
    QApplication.sendEvent(finestra, QEvent(QEvent.WindowDeactivate))
    for tab in (finestra.generate_tab, finestra.levels_tab, finestra.exercises_tab):
        anteriore = getattr(tab, "_anteprima_hover", None)
        controlla(anteriore is None or not anteriore.isVisible(),
                  "Uscita dalla finestra: anteprima ancora visibile")
    sezione("uscita_finestra")

    # Cambio pagina dalla navigazione principale, in qualsiasi modalità di layout.
    if finestra.generate_tab.exercise_list.count():
        finestra.generate_tab.mostra_anteprima_esercizio(
            finestra.generate_tab.exercise_list.item(0))
    finestra.nav.setCurrentRow((finestra.nav.currentRow() + 1) % finestra.nav.count())
    for tab in (finestra.generate_tab, finestra.levels_tab, finestra.exercises_tab):
        anteriore = getattr(tab, "_anteprima_hover", None)
        controlla(anteriore is None or not anteriore.isVisible(),
                  "Cambio pagina: anteprima ancora visibile")
    sezione("cambio_pagina")

    # Chiusura dell'applicazione.
    if finestra.exercises_tab.exercise_list.count():
        finestra.exercises_tab.mostra_anteprima_esercizio(
            finestra.exercises_tab.exercise_list.item(0))
    finestra.close()
    anteriore = finestra.exercises_tab._anteprima_hover
    controlla(anteriore is None or not anteriore.isVisible(),
              "Chiusura: anteprima ancora visibile")
    sezione("chiusura")

    RISULTATI.mkdir(parents=True, exist_ok=True)
    report = {
        "controlli": CONTROLLI,
        "errori": ERRORI,
        "piattaforma": os.environ.get("QT_QPA_PLATFORM"),
        "dettagli": DETTAGLI,
    }
    (RISULTATI / "verifica_anteprima_v8.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if ERRORI:
        print(f"VERIFICA_ANTEPRIMA_V8: FALLITA ({len(ERRORI)} errori su {CONTROLLI} controlli)")
        for errore in ERRORI[:40]:
            print("- " + errore)
        return 1
    print(f"VERIFICA_ANTEPRIMA_V8: OK ({CONTROLLI} controlli)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
