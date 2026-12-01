# Rapporto finale — Verifichissimo V8

Incarnazione: generatore ricorsivo di espressioni (Parte A) e miglioramento dello studio dei segni (Parte B).
Lavoro eseguito **solo** in `verifichissimo_v8`. Nessuna modifica a V7, ad altre versioni, al motore fisico o alle librerie fisiche di collaudo.

---

## 1. Generatore

### Classe modificata
`Motore/espressioni.py` → classe `espressioni` (quella effettivamente presente nel progetto). Il generatore usa l'AST già esistente (`Numero`, `Operazione`, `iter_nodi`, `nodo_in`, `sostituisci`) e non è un generatore parallelo.

### Metodi aggiunti alla classe
- `testo_compatto()` — rendering con parentesi minime ma corrette.
- `da_valore(valore, ...)` — livello 0: nodo foglia con il valore noto.
- `genera_somma(valore, ...)` — algoritmo 1.
- `genera_prodotto(valore, ...)` — algoritmo 2.
- `genera_livelli(obiettivo, ...)` — coordinatore dei livelli.

Funzioni ausiliarie private nello stesso modulo: `_intervallo_termini`, `_somma_casuale`, `_ast_somma`, `_ast_prodotto`, `_scomponi`, `_fattori_casuali`, `_conta_nodi`, `_conta_operatori`, `_conta_prodotti`, `_testo_compatto`, `_profondita`.
Nuovi tipi di dati: `LivelloGenerato`, `GenerazioneRicorsiva` (copia immutabile di ogni livello + parametri + seed).

### Come funzionano gli algoritmi
- **Somme**: scelto il numero di termini nell'intervallo configurato, ogni termine viene estratto entro il limite rispettando la disuguaglianza del residuo `max(-M, R-(r-1)M) ≤ a ≤ min(M, R+(r-1)M)`; l'ultimo residuo viene verificato esattamente. Termini positivi e negativi, ordine casuale. `_intervallo_termini()` esclude a priori le configurazioni non fattibili (`|valore| > numero_termini × limite`), evitando cicli inutili.
- **Prodotti**: ricerca tra i divisori del valore con fattori entro il limite, segno gestito esplicitamente, casi speciali zero / ±1 / primi / composti / potenze perfette; se non esiste una scomposizione ammissibile restituisce un'indicazione controllata di impossibilità (nessun ciclo infinito).
- **Livelli**: livello 1 sempre somma, livello 2 introduce i prodotti, dal livello 3 la scelta del nodo da espandere e dell'algoritmo è casuale. Ogni sostituzione sostituisce un nodo con una sottoespressione dello **stesso valore esatto**, verificata prima dell'accettazione; dopo ogni livello viene rivalutata l'intera espressione.

### Parametri configurabili
`valore iniziale`, `limite`, `minimo/massimo_termini`, `minimo/massimo_fattori`, `livelli`, `massimo_nodi`, `massimo_profondita`, `probabilita_somma`, `probabilita_prodotti`, `lascia_non_sviluppati`, `limita_anche_target`, `seed`.

### Conservazione del risultato
Confronto esatto fra valore del nodo sostituito e valore della nuova sottoespressione (`Fraction`/interi, mai `float`), più rivalutazione dell'intera espressione a ogni livello. Test con valutatore indipendente basato su `ast` del Python: nessun errore.

---

## 2. Collaudo

| Elemento | Risultato |
|---|---|
| Generazioni totali | **30.000** (10.000 somme + 10.000 prodotti + 10.000 ricorsivi) |
| Seed | uno per generazione, registrati nei report; 500 generazioni ripetute per la riproducibilità |
| Limiti provati | M = 5, 9, 20 |
| Livelli provati | 1, 2, 3, 4, 5, 6, 8 |
| Errori | **0** |
| Prodotti impossibili | 2.735 / 10.000 — gestiti come impossibilità controllata, non come errore |
| Tempo | 16,72 s |
| Rapporto JSON | `tests/risultati/verifica_generatore_v8.json` (33 campioni con seed, parametri e tutti i livelli) |
| HTML / PDF | `Output/test_collaudo_generatore_v8.html` / `.pdf` |

Altri collaudi rieseguiti nell'ultima sessione:
- `colaudo_famiglie_v8.py`: **1.000 generazioni reali** (20 × 25 famiglie × 2 varianti), **8.160** blocchi MathML controllati, **2.160** SVG di segno, 0 errori; PDF `famiglie_interi_seed_20261128.pdf`, `famiglie_frazioni_seed_20261128.pdf`.
- `verifica_studio_segni_v8.py`: **18 casi**, **619 controlli**, 0 errori.
- `verifica_classificazione_v8.py`: 83 casi, OK.
- `verifica_mcm_v8.py`: 10 casi, OK; `Output/test_mcm_v8.html` / `.pdf`.
- `verifica_indipendente_v8.py`: 690 esercizi su 6 HTML (matematica, fisica, misto), **0 errori**.
- `verifica_correzioni_v8.py`: OK (MathML, confronti esatti, tabella, corpo libero).

### Problemi corretti durante il collaudo
1. Alcune configurazioni di somma non fattibili (`|obiettivo| > termini × limite`) generavano errori: ora aggregate in `_intervallo_termini()` e scartate dal generatore, escluse dal collaudo.
2. Il test considerava "operando fuori limite" il valore iniziale non limitato: corretto (il limite riguarda gli operandi, non il target; `limita_anche_target` è separato).
3. Il controllo di completezza del report richiedeva 10.000 prodotti anche quando 2.735 richieste erano impossibili: ora confronta i conteggi attesi reali.
4. `foglie_segno()` negava due volte i numeri negativi: ora usa il valutatore indipendente.
5. HTML del collaudo con `span.ascii` che overflowava: `overflow-wrap:anywhere` e `min-width:0`.
6. In `_colonne()` l'uso di `or` su `Fraction(0)` cambiava il campione: sostituito con controlli `is None`.
7. L'ultimo intervallo illimitato veniva campionato esattamente sullo zero (segnava `0` invece di `+`/`−`): corretto.
8. Le colonne della tabella mostravano l'intervallo **dopo** il punto critico invece che prima: riordinate come intervallo → punto → intervallo.
9. **Rendering reale**: la regola CSS globale `.figura-v7 text { font-size:12px }` in `Grafica/svg.py` sovrascriveva l'attributo `font-size` dei singoli `<text>`; nel browser i simboli `+`/`−` risultavano tutti 12 px. Rimosso `font-size` dalla regola globale: ora i simboli renderizzano a 18 px, grassetto, colori scuri.

### Limiti ancora presenti
- Le richieste di prodotto senza fattorizzazione ammissibile restano impossibili per costruzione (comportamento previsto, non errore).
- `studia_segno()` gestisce radici razionali esatte; le radici non razionali sono segnalate come `zeri_*_parziali` e non vengono inventate.
- La rasterizzazione PDF non espone il testo degli SVG come testo selezionabile (sono vettori): il controllo PDF è stato fatto su validità del file, numero di pagine e sul DOM renderizzato dell'HTML corrispondente.

---

## 3. Grafica

### Componenti modificati
- `Grafica/studio_segno.py`: tabella compatta riscritta e nuovo `diagramma_segno()`.
- `Grafica/svg.py`: rimossa la regola CSS che forzava `font-size:12px`; aggiunto `grassetto` a `SVG.testo()`.
- `Grafica/__init__.py`: esporta `diagramma_segno`.
- `Grafica/catalogo.py`: `studio_segno` accetta `vista="diagramma"` (oltre a `"retta"` e alla tabella predefinita).
- `metodi/collaudo_v8_famiglie.py`: accanto alla tabella viene inserito il diagramma, derivato dallo **stesso** `StudioSegno`.

La tabella dei segni generica `Grafica/tabella_segni_insiemi.py` (usata da `mat_F/G/H`) non è stata sostituita: i test preesistenti `verifica_correzioni_v8.py` passano ancora.

### Tabella compatta
Altezza ridotta da 268 px a **166 px massimi** nei casi di prova (calcolo: `38 + righe × 22 + 16`, contro `44 + righe × 32` precedenti); margini e larghezza etichette ridotti; righe da 32 a 22 px. Simboli `+`/`−` a 18 px, **grassetto 700**, colori scuri e ad alto contrasto (`#0b3d16` / `#7a1410`), centrati nella cella. Verificati nel browser: 495 simboli renderizzati tutti a 18 px e 700, nessuna sovrapposizione di testo.

### Diagramma cartesiano del segno
Nuova funzione `diagramma_segno(studio)`:
- assi x e y con frecce, origine `O` quando rientra nel riquadro;
- valori critici sull'asse x, linee verticali tratteggiate, etichette distribuite su più livelli quando i punti sono ravvicinati (nessuna sovrapposizione fino a 8 punti critici);
- regioni tratteggiate **sopra** l'asse per il segno `+` (pattern `/`) e **sotto** per `−` (pattern `\\`), con simbolo grande dentro ogni regione e frecce verso l'infinito;
- zeri (cerchio pieno se estremo chiuso della soluzione, vuoto se escluso), poli (croce rossa), punti esclusi dalle condizioni (cerchio vuoto blu); il fattore comune semplificato resta quindi come punto critico escluso;
- scala x lineare calcolata con frazioni esatte (conversione in pixel solo in fase di disegno); altezza adattiva 141–166 px nei casi provati.

Tabella e diagramma leggono entrambi `studio.intervalli`, `studio.punti`, `studio.zeri_numeratore`, `studio.zeri_denominatore` e `studio.condizioni`: nessuna seconda valutazione della funzione. Il test `verifica_studio_segni_v8.py` calcola i segni attesi in modo indipendente dai fattori noti e li confronta con entrambi i renderer.

Casi coperti: zero semplice, zero negativo, due zeri semplici, zero doppio, zeri multipli, polo semplice, polo doppio, zeri e poli, fattore comune semplice e doppio, radici frazionarie, radici ravvicinate, valori misti, sei e otto punti critici, soluzione vuota, tutto il dominio, punto escluso esplicito.

### HTML e PDF controllati
- `Output/test_studio_segni_v8.html` / `.pdf` — 18 casi, 36 SVG, 9 pagine PDF (534 KB).
- `tests/risultati/famiglie_interi_seed_20261128.html` e `famiglie_frazioni_seed_20261128.html` — 1.080 SVG ciascuno (tabella + diagramma per caso); nel browser: simboli a 18 px, massima altezza 186 px, zero sovrapposizioni di testo.
- `Output/famiglie_interi_seed_20261128.pdf` (551 pagine, 27,9 MB) e `famiglie_frazioni_seed_20261128.pdf`.
- `Output/test_collaudo_generatore_v8.html` / `.pdf`, `Output/test_mcm_v8.html` / `.pdf`, `Output/test_collaudo_v8_matematica.html`, `Output/test_collaudo_v8_fisica.html`.
- Controllo grafico reale: pagine aperte nel browser integrato e geometria degli elementi renderizzati misurata via DOM (`getBoundingClientRect`, `getComputedStyle`). **Il modello corrente non può visualizzare immagini**, quindi gli screenshot sono stati prodotti ma non ispezionati visivamente; il giudizio si basa su misure del rendering effettivo e sui controlli automatici.

---

## 4. Regressioni

Test preesistenti rieseguiti dopo tutte le modifiche: `colaudo_completo_v8.py` (che comprende costruzione librerie, verifica classificazione, due sessioni "Testa libreria" per materia, verifica indipendente, collaudo famiglie, collaudo generatore, nuovo collaudo segni e nuovo collaudo GUI), `verifica_correzioni_v8.py`, `verifica_mcm_v8.py`, `verifica_classificazione_v8.py`. Tutti superati.

Componenti condivisi modificati: `Grafica/svg.py` (stile del testo), `Grafica/catalogo.py` (nuova vista), `Grafica/__init__.py`, `Grafica/studio_segno.py`. La modifica a `svg.py` interessava anche le figure di fisica: le sessioni fisiche e `test_collaudo_v8_fisica.html` sono state rigenerate e verificate (450 esercizi, 0 errori). Nessun problema riscontrato in altre funzioni.

File diagnostici temporanei (`tests/_diag_*`, `tests/_patch_temp.py`, `tests/_gui_probe.py`) rimossi.

---

## 5. Secondo incarico — finestra principale e anteprima

### Analisi prima della modifica

Ho identificato il comportamento reale prima di toccare il codice:

- l'anteprima non era un `QToolTip` né un widget interno, ma una **finestra `QDialog` separata** con stile `Qt.Tool`, creata in **tre copie quasi identiche**: `GenerateTab` e `LevelsTab` in `ui/main_window.py`, `ExercisesTab` in `ui/exercises_tab.py`;
- ogni anteprima veniva mostrata con `show()` e poi forzata in alto con `raise_()`, con geometria `QCursor.pos() + (12, 12)` senza limiti di schermo;
- il `QWebEngineView` riceveva normalmente mouse e focus, quindi la finestra flottante intercettava i click sulle righe dell'elenco;
- la chiusura avveniva solo su `QEvent.Leave` della viewport della lista. Mancavano la chiusura su cambio pagina, su uscita dalla finestra, su deattivazione, su ricaricamento dell'elenco e, nei livelli, sul passaggio tra pulsanti.

Questo spiega tutti i sintomi segnalati: anteprima bloccata sopra l'elenco, selezione impedita, lampeggi nei passaggi rapidi e finestra principale non sempre visibile.

### Modifiche (solo V8, nessun refactoring generale)

- Nuovo modulo mirato `ui/anteprima_hover.py` con due funzioni:
  - `crea_anteprima()` crea un `QDialog` con `Qt.FramelessWindowHint | Qt.Tool | Qt.WindowDoesNotAcceptFocus`, `WA_ShowWithoutActivating` e `WA_TransparentForMouseEvents` sul dialogo e sul `QWebEngineView`;
  - `posiziona_anteprima()` mette il riquadro a destra (o a sinistra) dell'elenco quando c'è spazio, altrimenti vicino al cursore, sempre con clamp dentro `area_disponibile()`.
- Rimosso `raise_()` dalle tre pagine: l'anteprima non viene più portata forzatamente sopra l'elenco.
- Aggiunto `_chiudi_anteprima_hover()` a `hideEvent()` delle tre pagine, a `update_exercises()` di `GenerateTab`/`ExercisesTab` e al passaggio tra pulsanti di `LevelsTab` (con controllo della posizione del cursore per evitare il lampeggio).
- `MainWindow._mostra_pagina()` chiude tutte le anteprime prima di cambiare pagina, in modalità classica e a dock; `closeEvent()` e un event filter su `QEvent.WindowDeactivate` / `QEvent.Hide` le chiudono rispettivamente alla chiusura e quando si esce dalla finestra.
- Non sono stati modificati la generazione degli esercizi, la selezione delle righe, il motore matematico né la logica di produzione HTML/PDF.

### Verifica

Nuovo test automatico `tests/verifica_anteprima_v8.py`, eseguito con piattaforma Qt `offscreen`, che istanzia la vera `MainWindow` e verifica:

- finestra principale visibile e anteprima non attiva;
- flag e attributi Qt corretti su tutte e tre le pagine (nessun furto di focus, trasparenza ai click, assenza di `WindowStaysOnTopHint`);
- geometria dentro l'area utilizzabile e posizionamento a lato dell'elenco quando possibile;
- riutilizzo della stessa finestra su segnali duplicati e su passaggi rapidi tra righe diverse;
- sparizione immediata su uscita dalla viewport, su uscita dai pulsanti dei livelli, su cambio pagina, su deattivazione della finestra e su chiusura;
- sparizione dopo il ricaricamento dell'elenco.

Risultato: **`VERIFICA_ANTEPRIMA_V8: OK (71 controlli)`**, 0 errori. Report: `tests/risultati/verifica_anteprima_v8.json`.

### Nota sulle copie di sicurezza

Per il primo incarico le copie `.bak` sono state create prima delle modifiche in `Configurazione/Backup/generatore_ricorsivo_studio_segni_20261129`. Per il secondo incarico, individuata la causa, ho creato `Configurazione/Backup/anteprima_finestra_20261129` con le copie dei file UI e del test nello stato finale corretto; non esisteva una copia preliminare di quei file UI.

### Limiti residui

- Il test GUI usa Qt in modalità `offscreen`: verifica in modo deterministico flag, attributi, geometria, eventi e visibilità, ma non riproduce il gestore finestre di Windows. Il comportamento visivo finale andrebbe confermato anche avviando `verifichissimo_v8.py` sul desktop.
- La trasparenza ai click rende l'anteprima un riquadro puramente informativo: non è possibile selezionare testo o scorrerlo con il mouse all'interno della finestra flottante.
