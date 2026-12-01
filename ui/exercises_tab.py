"""Pagina «Genera esercizi» allineata a «Genera verifiche».

La struttura visiva e i collegamenti sono copiati dalla pagina delle verifiche,
con le differenze richieste: il pulsante genera un PDF di esercizi, la quantità
sta dentro ogni esercizio selezionato, non ci sono nominativi né alternative e
i parametri tipografici sono solo visivi.
"""

from __future__ import annotations

import re
from functools import partial

from PySide6.QtCore import QEvent, QSize, Qt, Signal
from PySide6.QtGui import QFontMetrics
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QSplitter,
    QStyle,
    QToolButton,
    QWidget,
)
from PySide6.QtWebEngineWidgets import QWebEngineView
from shiboken6 import isValid

from Configurazione.modelli import InfoEsercizio
from Impaginazione.layout_anteprima import genera_anteprima_esercizio
from services.esercizi import (
    AnalisiImpaginazioneEsercizi,
    SelezioneEsercizio,
    analizza_impaginazione,
    genera_esercizi_da_selezioni,
    genera_pdf_raccolta,
)
from services.services import V2Services
from ui.anteprima_hover import crea_anteprima, posiziona_anteprima
from ui.disposizione_finestre import compatta_form
from ui.ui_caricamento import carica_ui, w
from ui.widgets import EsercizioRiga


class EsercizioRigaSoloAggiunta(EsercizioRiga):
    """Riga della libreria con solo il pulsante «+».

    Il pulsante cerchiato delle alternative è rimosso e il segnale
    ``alternativa`` non viene collegato: questa pagina genera esercizi singoli,
    non verifiche con alternative sulla stessa posizione.
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._rimuovi_alternativa()
        self.piu.setToolTip("Aggiungi agli esercizi")

    def _rimuovi_alternativa(self) -> None:
        alternativa = self.pulsante_alternativa
        area = w(self, "area_pulsanti", QWidget)
        disposizione = area.layout()
        if disposizione is not None:
            disposizione.removeWidget(alternativa)
        try:
            alternativa.clicked.disconnect(self.alternativa.emit)
        except RuntimeError:
            pass
        alternativa.setParent(None)
        alternativa.deleteLater()
        self.pulsante_alternativa = None  # type: ignore[assignment]

    def eventFilter(self, oggetto, evento) -> bool:
        if oggetto in (self, self.nome):
            if evento.type() == QEvent.MouseButtonDblClick:
                return True
            if evento.type() == QEvent.Enter:
                self.hover.emit()
                return True
        return super().eventFilter(oggetto, evento)


class RigaEsercizioSelezionato(QWidget):
    """Riga della raccolta: nome, controlli e quantità invece dei punti."""

    rimuovi = Signal()
    su = Signal()
    giu = Signal()
    quantitaCambiato = Signal(int)
    altezzaCambiata = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        carica_ui(self, "RigaEsercizioSelezionato")
        self.layout().setStretch(0, 1)
        self.layout().setStretch(1, 0)
        self.layout().itemAt(0).setAlignment(Qt.AlignTop)
        self.layout().itemAt(1).setAlignment(Qt.AlignVCenter)

        self.nome = w(self, "nome", QLabel)
        self._testo_pieno = ""
        self.nome.setWordWrap(False)
        self.pulsante_rimuovi = w(self, "rimuovi", QToolButton)
        self.pulsante_su = w(self, "su", QToolButton)
        self.pulsante_giu = w(self, "giu", QToolButton)
        self.quantita_spin = w(self, "quantita", QSpinBox)
        for pulsante, icona in (
            (self.pulsante_rimuovi, QStyle.StandardPixmap.SP_TrashIcon),
            (self.pulsante_su, QStyle.StandardPixmap.SP_ArrowUp),
            (self.pulsante_giu, QStyle.StandardPixmap.SP_ArrowDown),
        ):
            pulsante.setIcon(self.style().standardIcon(icona))
            pulsante.setToolButtonStyle(Qt.ToolButtonIconOnly)
        self.quantita_spin.setRange(1, 1000)
        self.quantita_spin.setValue(10)
        self.pulsante_rimuovi.clicked.connect(self.rimuovi.emit)
        self.pulsante_su.clicked.connect(self.su.emit)
        self.pulsante_giu.clicked.connect(self.giu.emit)
        self.quantita_spin.valueChanged.connect(self.quantitaCambiato.emit)

    def resizeEvent(self, evento) -> None:  # noqa: N802
        super().resizeEvent(evento)
        self._aggiorna_testo()
        self.altezzaCambiata.emit()

    def _aggiorna_testo(self) -> None:
        controlli = w(self, "area_controlli", QWidget)
        occupato = controlli.sizeHint().width() + self.layout().spacing() + 6
        disponibile = max(80, self.width() - occupato)
        metriche = QFontMetrics(self.nome.font())
        self.nome.setText(
            metriche.elidedText(self._testo_pieno, Qt.ElideRight, disponibile)
        )

    def altezza_per_larghezza(self, larghezza: int) -> int:
        metriche = QFontMetrics(self.nome.font())
        righe = max(1, self._testo_pieno.count("\n") + 1)
        return max(56, metriche.lineSpacing() * righe + 16)

    def impostaNome(self, testo: str) -> None:  # noqa: N802
        self._testo_pieno = str(testo)
        self.nome.setWordWrap(False)
        self._aggiorna_testo()
        self.altezzaCambiata.emit()

    def impostaQuantita(self, valore: int) -> None:  # noqa: N802
        bloccato = self.quantita_spin.blockSignals(True)
        try:
            self.quantita_spin.setValue(max(1, int(valore)))
        finally:
            self.quantita_spin.blockSignals(bloccato)


class ExercisesTab(QWidget):
    """Terza sezione principale: raccolta PDF di esercizi, senza verifiche."""

    QUANTITA_INIZIALE = 10
    # I quattro campi tipografici sono solo visivi: per ora non modificano la
    # grafica degli esercizi, quindi la generazione usa questi valori fissi.
    FONT_SIZE_FISSO = 20
    FORMATO_PAGINA_FISSO = "A4"

    def __init__(self, services: V2Services) -> None:
        super().__init__()
        self.services = services
        self.selezioni: list[SelezioneEsercizio] = []
        self.ultima_anteprima = ""
        self._anteprima_hover: QDialog | None = None
        self._anteprima_view: QWebEngineView | None = None
        self._anteprima_id: str | None = None
        self._righe_composizione: dict[int, RigaEsercizioSelezionato] = {}

        carica_ui(self, "ExercisesTab")
        self.materia = w(self, "materia", QComboBox)
        self.library = w(self, "library", QComboBox)
        self.livello = w(self, "livello", QComboBox)
        self.exercise_list = w(self, "exercise_list", QListWidget)
        self.description = w(self, "description", QLabel)
        self.composition = w(self, "composition", QListWidget)
        self.name = w(self, "name", QLineEdit)
        self.font_size = w(self, "font_size", QSpinBox)
        self.format = w(self, "format", QComboBox)
        self.font_family = w(self, "font_family", QComboBox)

        if self.materia.count() == 0:
            self.materia.addItems(["Matematica", "Fisica"])
        if self.format.count() == 0:
            self.format.addItems(["A4", "Letter", "Legal"])
        if self.font_family.count() == 0:
            self.font_family.addItems(["Arial", "Verdana", "Times"])
        self.exercise_list.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.exercise_list.clear()
        self.composition.clear()
        self.description.setText("Descrizione: -")
        self.font_size.setRange(8, 72)
        self.font_size.setValue(self.FONT_SIZE_FISSO)
        self.name.setText("esercizi")

        # Nessuno di questi controlli è collegato: modificano le verifiche e
        # non gli esercizi. Restano visibili per identità grafica con l'altra
        # pagina, ma per ora non hanno effetto sulla generazione.
        for controllo in (self.name, self.font_size, self.format, self.font_family):
            controllo.setToolTip("Solo grafica: per ora non modifica gli esercizi.")

        genera = w(self, "genera", QPushButton)
        genera.setProperty("primary", True)
        genera.clicked.connect(self.generate)
        w(self, "svuota", QPushButton).clicked.connect(self.clear_exercises)
        splitter = w(self, "splitter", QSplitter)
        if hasattr(splitter, "imposta_proporzioni"):
            splitter.imposta_proporzioni(40, 60)
        else:
            splitter.setSizes([400, 600])

        self.materia.currentTextChanged.connect(self.update_libraries)
        self.library.currentTextChanged.connect(self.update_livelli)
        self.livello.currentIndexChanged.connect(self.update_exercises)
        self.exercise_list.itemSelectionChanged.connect(self.update_description)
        self.exercise_list.viewport().setMouseTracking(True)
        self.exercise_list.viewport().installEventFilter(self)
        self.exercise_list.itemEntered.connect(self.mostra_anteprima_esercizio)
        self.update_libraries()
        self.refresh_composition()

        combo_compatte = (self.format, self.font_family)
        politiche = {combo: combo.sizePolicy() for combo in combo_compatte}
        compatta_form(self)
        for combo, politica in politiche.items():
            combo.setSizePolicy(politica)

    # ------------------------------------------------------------------ UI

    def update_libraries(self) -> None:
        materia = self.materia.currentText()
        nomi = [
            lib.nome for lib in self.services.gestore.librerie
            if lib.materia == materia
        ]
        self.library.blockSignals(True)
        try:
            self.library.clear()
            self.library.addItems(nomi)
        finally:
            self.library.blockSignals(False)
        self.update_livelli()

    def update_livelli(self) -> None:
        lib = next(
            (x for x in self.services.gestore.librerie if x.nome == self.library.currentText()),
            None,
        )
        self.livello.blockSignals(True)
        try:
            self.livello.clear()
            if lib is not None:
                for chiave, esercizi in lib.livelli.items():
                    etichetta = esercizi[0].etichetta_livello if esercizi else chiave
                    self.livello.addItem(str(etichetta), chiave)
        finally:
            self.livello.blockSignals(False)
        self.update_exercises()

    def _pulisci_righe_esercizi(self) -> None:
        for indice in range(self.exercise_list.count()):
            elemento = self.exercise_list.item(indice)
            riga = self.exercise_list.itemWidget(elemento)
            if riga is not None:
                self.exercise_list.setItemWidget(elemento, None)
                riga.deleteLater()
        self.exercise_list.clear()

    def update_exercises(self) -> None:
        # Le righe referenziate dall'anteprima stanno per essere distrutte.
        self._chiudi_anteprima_hover()
        self._pulisci_righe_esercizi()
        lib = next(
            (x for x in self.services.gestore.librerie if x.nome == self.library.currentText()),
            None,
        )
        if lib is None:
            return
        chiave_livello = self.livello.currentData()
        esercizi = lib.livelli.get(chiave_livello, []) if chiave_livello is not None else []
        for esercizio in esercizi:
            elemento = QListWidgetItem()
            elemento.setData(Qt.UserRole, esercizio)
            elemento.setSizeHint(QSize(10, 44))
            riga = EsercizioRigaSoloAggiunta()
            riga.impostaNome(esercizio.nome_visualizzato)
            riga.aggiungi.connect(partial(self._aggiungi_da_riga, elemento))
            riga.hover.connect(partial(self.mostra_anteprima_esercizio, elemento))
            self.exercise_list.addItem(elemento)
            self.exercise_list.setItemWidget(elemento, riga)

    def _seleziona_esercizio_da_riga(self, elemento: QListWidgetItem) -> None:
        self.exercise_list.clearSelection()
        elemento.setSelected(True)
        self.exercise_list.setCurrentItem(elemento)

    def _aggiungi_da_riga(self, elemento: QListWidgetItem) -> None:
        self._seleziona_esercizio_da_riga(elemento)
        self.add_exercise()

    def update_description(self) -> None:
        elementi = self.exercise_list.selectedItems()
        if not elementi:
            self.description.setText("Descrizione: -")
            return
        esercizio = elementi[0].data(Qt.UserRole)
        self.description.setText(f"Descrizione: {esercizio.descrizione}")

    def add_exercise(self) -> None:
        elementi = self.exercise_list.selectedItems()
        if not elementi:
            QMessageBox.warning(self, "Esercizi", "Seleziona almeno un esercizio.")
            return
        esercizio = elementi[0].data(Qt.UserRole)
        if not isinstance(esercizio, InfoEsercizio):
            QMessageBox.warning(self, "Esercizi", "Seleziona un esercizio valido.")
            return
        self.selezioni.append(
            SelezioneEsercizio(esercizio=esercizio, quantita=self.QUANTITA_INIZIALE)
        )
        self.refresh_composition(len(self.selezioni))

    @staticmethod
    def _nome_breve_esercizio(esercizio) -> str:
        nome = str(getattr(esercizio, "nome_visualizzato", "") or "").strip()
        if nome:
            return nome
        nome = str(getattr(esercizio, "libreria", "")).replace("_", " ").strip()
        return nome[:1].upper() + nome[1:] if nome else "Esercizio"

    @staticmethod
    def _numeri_esercizio(esercizio) -> tuple[str, str]:
        livello = ""
        numero = getattr(esercizio, "numero", None)
        for valore in (
            getattr(esercizio, "etichetta_livello", ""),
            getattr(esercizio, "livello", ""),
        ):
            trovato = re.search(r"\d+", str(valore))
            if trovato:
                livello = trovato.group(0)
                break
        numero_testo = str(numero) if numero not in (None, "") else ""
        if not numero_testo:
            trovato = re.search(r"\d+", str(getattr(esercizio, "id_esercizio", "")))
            numero_testo = trovato.group(0) if trovato else "?"
        return livello or "?", numero_testo

    @classmethod
    def _etichetta_breve_esercizio(cls, esercizio) -> str:
        livello, numero = cls._numeri_esercizio(esercizio)
        return f"{cls._nome_breve_esercizio(esercizio)} ({livello},{numero})"

    @classmethod
    def _testo_posizione(cls, selezione: SelezioneEsercizio, indice: int) -> str:
        return f"P{indice}: {cls._etichetta_breve_esercizio(selezione.esercizio)}"

    def _pulisci_righe_composizione(self) -> None:
        for indice in range(self.composition.count()):
            elemento = self.composition.item(indice)
            riga = self.composition.itemWidget(elemento)
            if riga is not None:
                self.composition.setItemWidget(elemento, None)
                riga.deleteLater()
        self.composition.clear()
        self._righe_composizione.clear()

    def refresh_composition(self, id_selezionato: int | None = None) -> None:
        self._pulisci_righe_composizione()
        for indice, selezione in enumerate(self.selezioni, start=1):
            elemento = QListWidgetItem(self.composition)
            elemento.setData(Qt.UserRole, indice)
            elemento.setSizeHint(QSize(10, 56))
            riga = RigaEsercizioSelezionato()
            riga.impostaNome(self._testo_posizione(selezione, indice))
            riga.impostaQuantita(selezione.quantita)
            riga.altezzaCambiata.connect(self._aggiorna_altezze_composizione)
            riga.rimuovi.connect(partial(self.remove_position, indice))
            riga.su.connect(partial(self.move_position, indice, -1))
            riga.giu.connect(partial(self.move_position, indice, 1))
            riga.quantitaCambiato.connect(partial(self.imposta_quantita, indice))
            self.composition.setItemWidget(elemento, riga)
            self._righe_composizione[indice] = riga
        if id_selezionato is None and self.selezioni:
            id_selezionato = len(self.selezioni)
        if id_selezionato is not None:
            for riga in range(self.composition.count()):
                if self.composition.item(riga).data(Qt.UserRole) == id_selezionato:
                    self.composition.setCurrentRow(riga)
                    break
        self._aggiorna_altezze_composizione()

    def resizeEvent(self, evento) -> None:  # noqa: N802
        super().resizeEvent(evento)
        self._aggiorna_altezze_composizione()

    def _aggiorna_altezze_composizione(self) -> None:
        larghezza = max(self.composition.viewport().width() - 2, 220)
        for indice in range(self.composition.count()):
            elemento = self.composition.item(indice)
            riga = self.composition.itemWidget(elemento)
            if riga is None:
                continue
            dimensione = QSize(larghezza, riga.altezza_per_larghezza(larghezza))
            if elemento.sizeHint() != dimensione:
                elemento.setSizeHint(dimensione)

    def imposta_quantita(self, indice: int, valore: int) -> None:
        if 1 <= indice <= len(self.selezioni):
            self.selezioni[indice - 1].quantita = max(1, int(valore))

    def remove_position(self, indice: int) -> None:
        if 1 <= indice <= len(self.selezioni):
            self.selezioni.pop(indice - 1)
            self.refresh_composition()

    def move_position(self, indice: int, delta: int) -> None:
        destinazione = indice - 1 + delta
        if (
            1 <= indice <= len(self.selezioni)
            and 0 <= destinazione < len(self.selezioni)
        ):
            selezione = self.selezioni.pop(indice - 1)
            self.selezioni.insert(destinazione, selezione)
            self.refresh_composition(destinazione + 1)
            self.composition.setCurrentRow(destinazione)

    def clear_exercises(self) -> None:
        self.selezioni.clear()
        self.refresh_composition()

    # -------------------------------------------------------------- Anteprima

    def _chiudi_anteprima_hover(self) -> None:
        if self._anteprima_hover is not None:
            try:
                self._anteprima_hover.hide()
            except RuntimeError:
                self._anteprima_hover = None
                self._anteprima_view = None
        self._anteprima_id = None

    def hideEvent(self, evento) -> None:  # noqa: N802
        # Cambiando pagina l'anteprima non deve restare sopra la nuova vista.
        self._chiudi_anteprima_hover()
        super().hideEvent(evento)

    def eventFilter(self, oggetto, evento) -> bool:
        exercise_list = getattr(self, "exercise_list", None)
        if exercise_list is not None and not isValid(exercise_list):
            return False
        viewport = exercise_list.viewport() if exercise_list is not None else None
        if oggetto is viewport and evento.type() == QEvent.Leave:
            self._chiudi_anteprima_hover()
        return super().eventFilter(oggetto, evento)

    def mostra_anteprima_esercizio(self, elemento: QListWidgetItem) -> None:
        esercizio = elemento.data(Qt.UserRole)
        if not isinstance(esercizio, InfoEsercizio):
            return
        identificativo = str(esercizio.id_esercizio)
        if (
            self._anteprima_hover is not None
            and self._anteprima_id == identificativo
            and self._anteprima_hover.isVisible()
        ):
            return

        self.ultima_anteprima = genera_anteprima_esercizio(
            esercizio,
            0.0,
            self.FONT_SIZE_FISSO,
            mostra_punteggio=False,
        )
        if (
            self._anteprima_hover is None
            or self._anteprima_view is None
            or not isValid(self._anteprima_hover)
        ):
            self._anteprima_hover, self._anteprima_view = crea_anteprima(self)
            self._anteprima_id = None
        if self._anteprima_id != identificativo:
            self._anteprima_view.setHtml(self.ultima_anteprima)
            self._anteprima_id = identificativo
        posiziona_anteprima(self._anteprima_hover, self.exercise_list)
        self._anteprima_hover.show()

    # ------------------------------------------------------------ Generazione

    def analisi_impaginazione(self) -> AnalisiImpaginazioneEsercizi:
        esercizi = genera_esercizi_da_selezioni(self.selezioni)
        return analizza_impaginazione(
            esercizi, self.FONT_SIZE_FISSO, self.FORMATO_PAGINA_FISSO
        )

    def generate(self) -> None:
        try:
            if not self.selezioni:
                QMessageBox.warning(
                    self, "Esercizi", "Aggiungi almeno un esercizio."
                )
                return
            valida, errore = self.services.valida_cartella_output()
            if not valida:
                raise ValueError(errore)

            esercizi = genera_esercizi_da_selezioni(self.selezioni)
            analisi = analizza_impaginazione(
                esercizi, self.FONT_SIZE_FISSO, self.FORMATO_PAGINA_FISSO
            )
            if analisi.ha_problemi:
                QMessageBox.warning(
                    self,
                    "Impaginazione fuori margine",
                    "ATTENZIONE: il contenuto potrebbe uscire dai margini o "
                    "essere tagliato. La generazione è stata interrotta.\n\n"
                    + "\n".join(analisi.messaggi),
                )
                return

            percorso = genera_pdf_raccolta(
                esercizi,
                self.services.cartella_output(),
                self.FONT_SIZE_FISSO,
                self.FORMATO_PAGINA_FISSO,
                analisi=analisi,
            )
            QMessageBox.information(
                self,
                "Generazione completata",
                f"Un unico PDF creato in:\n{percorso}",
            )
        except Exception as exc:
            QMessageBox.critical(self, "Generazione", str(exc))


__all__ = ["ExercisesTab"]
