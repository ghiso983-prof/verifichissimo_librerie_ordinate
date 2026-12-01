# Rapporto finale — revisione correttiva matematica di Verifichissimo V8

Incarico: `C:\Users\ghiso\OneDrive\Documents\verifichissimo\istruzioni.txt` (revisione correttiva e collaudo matematico integrale).
Ambito: **solo** `verifichissimo_v8`. Nessuna modifica a V7, V6 o ad altre versioni; nessuna riscrittura del motore; nessuna libreria di produzione matematica modificata se non per difetti effettivamente individuati.

Ambiente e riproducibilità:

- interprete: `verifichissimo_v8\.venv\Scripts\python.exe`
- directory di lavoro: `verifichissimo_v8`
- seed canonico: `20261128`, `--quantita 20`
- rigenerazione: `tests\esegui_testa_libreria_v8.py` per `collaudo_v8_matematica`, `collaudo_v8_interi`, `collaudo_v8_frazioni`
- PDF finale: `Output_unificato_v8.pdf`, costruito da `tests\unifica_pdf_v8.py` (Chrome/Edge headless + `pypdf`, segnalibri e gate sul testo stampato)
- copia di sicurezza preventiva: `Configurazione\Backup\revisione_istruzioni_20261129`
- log integrale della sessione: `tests\risultati\verifica_finale_sessione.log`

---

## A. Analisi dei difetti

| # | Difetto e riferimento | Causa individuata | File e funzione | Correzione e verifica |
|---|---|---|---|---|
| 1 | **§3.1, pag. 1517** — equazione con coefficienti frazionari: pubblicato `x=-385/492`, corretto `x=-140/99`; un solo passaggio inutile (`-4/7=-4/7`) | Difetto del **generatore della famiglia 12** delle librerie di collaudo: il secondo prodotto veniva emesso come `h*(i-(x-j))`, introducendo un segno diverso quando `h` era negativo. Non era un difetto del risolutore. | `metodi\collaudo_v8_famiglie.py`, ciclo famiglia 12; `Motore\trasformazioni.py` per i passaggi inutili | Forma canonica a coefficiente frazionario unico ed esatto: `h*i*(x-j)`, con `h` e `i` entrambi non nulli. Il test permanente `verifica_regressioni_istruzioni.py::verifica_equazione` ricalcola l'equazione con `Fraction` e interpolazione esatta: `soluzione_motore = -140/99`, `soluzione_indipendente = -140/99`, **10 passaggi**, `passaggi_non_equivalenti = []`, `passaggi_inutili = []`. In `Motore\trasformazioni.py` le identità del tipo `-4/7=-4/7` vengono soppresse prima del rendering. |
| 2 | **§3.2, pagg. 493–494** — risultato finale `x=-44/49` corretto ma passaggi 7 e 11 non equivalenti (`-(-2)·10-2·(-x)` invece di `2·10+2·(-x)`) | `_nega()` introduceva un operatore unario annidato; il doppio segno negativo veniva poi distribuito in modo errato e il trasferimento di termine non conservava il valore del nodo. | `Motore\equazioni.py::_nega()` | Il segno viene **assorbito nei numeri** (e nel primo fattore numerico di un prodotto), senza unari annidati. Trasformazione di sola notazione, valore del nodo invariato. Test: **14 passaggi** tutti equivalenti, soluzione `-44/49`, 0 passaggi non equivalenti e 0 inutili. |
| 3 | **§4.1, pag. 533** — discriminante scritto `-198²-4·384·(-298)` invece di `(-198)²-4·384·(-298)` | `_potenza()` costruiva `<msup>` con la base non raggruppata; il testo della sostituzione dei coefficienti non parentesizzava `b`. | `Motore\protocolli.py::_potenza()`, `_parentesi()`, `protocollo_secondo_grado()` | La base è sempre `<mrow>`; `b`, `a`, `c` e il prodotto `4ac` sono racchiusi tra parentesi visibili nella formula e nella sostituzione; stessa correzione nella formula risolutiva. Test: `res.count("<msup>") == 1`, presenza di `(−198)2` e assenza di `−1982`; **80 casi di secondo grado** controllati, con elenco esplicito dei coefficienti `b` negativi. |
| 4 | **§4.2, pagg. 533, 1527** — formula risolutiva e frazioni appiattite / poco leggibili | `<mfrac>` riceveva figli non raggruppati (sequenze di simboli) e `<msqrt>` non raggruppava il radicando; entità `&middot;` residuali. | `Motore\protocolli.py::_frazione()`, `_radice()`; `metodi\metodi.py::normalizza_matematica_html()` | `<mfrac>` ha esattamente due figli `<mrow>`; `<msqrt>` ha un figlio `<mrow>`; `<mo>` uniformati a `⋅`. Verificato in anteprima HTML, documento HTML completo e PDF (vedi E). |
| 5 | **§4.3, §7** — forma normale non realmente collaudata; esercizi con pochissimi passaggi od operazioni inutili | Il generatore delle famiglie 12/13 produceva spesso strutture già ridotte; il renderer mostrava trasformazioni identitarie. | `metodi\collaudo_v8_famiglie.py` (famiglia 13), `Motore\trasformazioni.py`, `metodi\collaudo_v8_matematica.py::_righe_passaggi()` | La famiglia 13 genera ora parentesi annidate e prodotti prima della forma normale; i passaggi identitari vengono scartati. I prefissi numerici storici (`"1. "`) sono rimossi prima del renderer `<ol>`. **4.339 passaggi** totali nei tre HTML canonici. |
| 6 | **§5.1, pag. 268** — radice doppia: testo diceva `-1 aperto; -1 aperto`, risultato `[-1;-1]`; diagramma quasi vuoto | Lo zero isolato veniva ricostruito da una regola separata in fase di formattazione, diversa da quella di tabella e diagramma; la serializzazione non lo conservava. | `Frazioni\risolutori.py` (`StudioSegno.punti_soluzione`, `soluzione`), `Motore\protocolli.py::serializza_studio_segno()`, `metodi\collaudo_v8_matematica.py::_soluzione_intervalli()`, `Grafica\studio_segno.py` | Modello canonico unico: `punti_soluzione` confluisce in `soluzione` come intervallo degenere chiuso; tabella, diagramma, serializzazione e testo leggono la stessa proprietà. Notazione insiemistica esplicita `{p}`. I verificatori indipendenti accettano `{p}` come intervallo chiuso degenere. Test: `x^2+2*x+1<=0` → punto `-1` incluso, soluzione `{"inizio":"-1","fine":"-1","aperto_inizio":false,"aperto_fine":false}`; il PDF contiene `{−1}` a pag. 905. |
| 7 | **§6.1, pagg. 301–303** — il diagramma mostrava il segno della soluzione invece del segno effettivo della frazione (convenzione non uniforme) | Veniva riutilizzato il flag `soluzione` per colorare i segni degli intervalli. | `Grafica\studio_segno.py`, `Frazioni\risolutori.py`, `tests\verifica_studio_segni_v8.py` | La tabella e il diagramma mostrano `segno_frazione` (segni reali); l'insieme soluzione è un'informazione distinta (tratteggio/marcatori). Il verificatore calcola il segno in un campione esatto di ogni intervallo e lo confronta con tabella e diagramma. Risultati: `((3x-5)(x-2))/((x+2)(x-4))≤0` → `+,-,+,-,+`; `(3x+1)/((x-3)(3x+4))<0` → `-,+,-,+`. |
| 8 | **§6.2–6.3** — richiesto diagramma sul piano cartesiano; nel PDF c'era solo una linea orizzontale | Funzione di disegno assente; la tabella era l'unica rappresentazione. | `Grafica\studio_segno.py::diagramma_segno()` | Nuovo diagramma SVG vettoriale: assi x/y con frecce e origine `O`, valori critici ordinati con linee verticali tratteggiate, etichette distribuite su più livelli, tratteggio sopra/sotto l'asse per `+`/`−`, simboli grandi, zeri (cerchi) e poli (croci) distinti, estremi chiusi/aperti riconoscibili, lavoro in bianco e nero. Tabella e diagramma derivano dallo stesso `StudioSegno`. |
| 9 | **§8** — MCM non dimostrato con denominatori sviluppati; CE perse dopo semplificazione | I test usavano solo fattori lineari già scomposti. | `tests\verifica_mcm_v8.py::verifica_denominatori_sviluppati()`, `Frazioni\polynomial.py` (uso delle funzioni pubbliche esistenti) | Nuovo test: `6x-12=6(x-2)`, `4x+12=4(x+3)` → coefficiente MCM `12`, fattori `{2:1, -3:1}`, testo `12*(x -2)*(x +3)`, MCM multiplo di entrambi i denominatori; CE originarie `x≠2`, `x≠-3` conservate e soluzione algebrica `x=2` correttamente esclusa. **12 casi MCM** verificati; 80 casi con fattori distinti nel verificatore finale. |
| 10 | **§9** — generatore ricorsivo non adeguatamente collaudato; profondità e limiti non misurati | Mancavano contatori per limiti, livelli, profondità e tentativi. | `tests\colaudo_generatore_v8.py` (contatori aggiunti), `Motore\espressioni.py` (algoritmi preesistenti) | Vedi sezione C: 30.000 generazioni, limiti 5/9/20, livelli 1/2/3/4/5/6/8, profondità effettiva misurata, tentativi registrati, 500 riproducibilità, 0 errori. |
| 11 | **§10** — simbolo di moltiplicazione incoerente (`\cdot`, `*`, `×`, `·`) | Valori predefiniti storici e entità non uniformate a livello di nodo MathML. | `metodi\metodi.py::prodotto_annotato()`, `scr_sci()`, `normalizza_matematica_html()` | Default `⋅` (U+22C5) e uniformazione limitata ai nodi `<mo>`/entità, non sostituzioni cieche sul testo. Audit: HTML `*` 0, `×` 0, `·` 0, `⋅` = 1235/4537/4851; PDF `*` 0, `×` 0, `·` 0, `⋅` = 10623. |
| 12 | **§11.1** — nomi interni visibili accanto alle formule | `Passaggi.html()` inseriva `<span class='origine'>` con `PassaggioDidattico.origine`. | `Motore\protocolli.py::Passaggi.html()` | Metadati mantenuti solo nei commenti macchina `V8CASO` per il verificatore; mai nel contenuto visibile. Audit HTML e PDF: 0 nomi interni, 0 span `origine`. |
| 13 | **§11.2** — numerazioni duplicate del tipo `1. 1. Disequazione iniziale` | Alcune righe storiche contenevano già il prefisso numerico; il renderer `<ol>` lo aggiungeva di nuovo. | `metodi\collaudo_v8_matematica.py::_righe_passaggi()` | Prefissi rimossi prima del rendering; numerazione generata una sola volta. Audit: 0 numerazioni duplicate nei tre HTML e nel PDF. |
| 14 | **§11.3–11.4** — formule spezzate, overflow e svolgimenti ripetuti nella sezione esercizi | I risultati lunghi non andavano a capo; il corpo con passaggi veniva incluso sia nell'enunciato sia nella soluzione. | `motore_esercizi.py` (CSS), `metodi\collaudo_v8_famiglie.py::_enunciato()` | Aggiunta `span[data-v8='risultato']{overflow-wrap:anywhere;}`; `_enunciato()` emette solo consegna + formula, il corpo resta nella soluzione. Test: esercizi = svolgimenti (8/8, 25/25, 25/25), `passaggi_in_esercizi = []`; DOM browser `overflow = 0` su tutti e tre gli HTML. |

### Casi obbligatori di regressione (§13)

Sorgente: `tests\risultati\regressioni_istruzioni.json`, esito `OK`, **113 controlli**, 0 errori.

| Caso | Riferimento | Risultato misurato |
|---|---|---|
| Equazione con coefficienti frazionari | pag. 1517, es. 1 | motore `-140/99`, indipendente `-140/99`, 10 passaggi, 0 non equivalenti, 0 inutili |
| Equazione con parentesi e prodotti | pagg. 493–494, es. 1 | motore `-44/49`, indipendente `-44/49`, 14 passaggi, 0 non equivalenti, 0 inutili |
| Disequazione con radice doppia | pag. 268 | segno effettivo `[1,1]`, punto `-1`, soluzione chiusa degenere |
| Disequazione razionale con 4 punti critici | pag. 302 | segni effettivi `[1,-1,1,-1,1]`, punti `-2, 5/3, 2, 4` |
| Disequazione razionale con 3 punti critici | pag. 303 | segni effettivi `[-1,1,-1,1]`, punti `-4/3, -1/3, 3` |
| Secondo grado con `b<0` | pag. 533 | `(-198)²` strutturato; 80 casi di secondo grado controllati |
| Secondo grado con coefficienti frazionari | pag. 1527 | frazione e sostituzione con `<mrow>`; HTML e PDF coerenti |

---

## B. Risultati dei test matematici

### Numeri principali

| Misura | Valore |
|---|---|
| Esercizi generati e risolti nelle due librerie da 25 famiglie | **1000** = 25 famiglie × 20 generazioni × 2 varianti (`interi`, `frazioni`) |
| Esercizi aggiuntivi della raccolta `collaudo_v8_matematica` (seed canonico) | **160** = 8 famiglie × 20 |
| Esercizi verificati dal controllore indipendente (totale) | **1160** (160 + 500 + 500), **0 errori**, 0 problemi di documento |
| Commenti `V8CASO` letti / payload unici | **2320 / 1158** |
| Passaggi controllati nei tre HTML canonici | **4339** (matematica 1115, interi 1622, frazioni 1602) |
| Studi del segno presenti / con condizioni di esistenza / punti critici | **419 / 260 / 980** |
| Candidati provati | **1022** |
| Candidati accettati | **1000** |
| **Esercizi scartati e rigenerati** | **22** (vedi dettaglio sotto) |
| Errori matematici individuati nei test finali | **0** |

Dettaglio degli scarti (fonte: `tests\risultati\verifica_scarti_v8.json`; contatori diagnostic non invasivi aggiunti alle funzioni di generazione):

| Famiglia / variante | Tentativi | Accettati | Scartati e rigenerati |
|---|---:|---:|---:|
| `collaudo_v8_frazioni_es09` | 22 | 20 | 2 |
| `collaudo_v8_frazioni_es13` | 31 | 20 | 11 |
| `collaudo_v8_interi_es10` | 21 | 20 | 1 |
| `collaudo_v8_interi_es13` | 28 | 20 | 8 |
| Altre 46 combinazioni famiglia/variante | 920 | 920 | 0 |
| **Totale** | **1022** | **1000** | **22** |

Gli scarti riguardano esclusivamente la validazione della forma richiesta (equazioni che non ricadevano nella tipologia attesa, soluzioni doppie o assenti dove la famiglia ne richiedeva una sola). Nessun esercizio scartato è stato pubblicato.

### Controllo indipendente

`tests\verifica_indipendente_v8.py` ricalcola ogni esercizio con `fractions.Fraction` e un interprete AST separato dal motore; non usa la funzione che ha prodotto il risultato.

- `matematica_seed_20261128.html`: 160 esercizi, 320 commenti, 0 errori
- `interi_seed_20261128.html`: 500 esercizi, 1000 commenti, 0 errori
- `frazioni_seed_20261128.html`: 500 esercizi, 1000 commenti, 0 errori
- tipologie coperte: `mat_A` 20, `mat_B` 20, `mat_C` 60, `mat_D` 20, `mat_E` 180, `mat_F` 20, `mat_G` 180, `mat_H` 220, `mat_Q` 320, `mat_R` 120
- variazione del segno dei passaggi rispetto all'espressione iniziale: 43 negativi, 43 nulli, 94 positivi
- casi MCM con fattori distinti: 80
- errori per tipologia: nessuno

### Suite eseguite (tutte con esito positivo)

| Suite | Risultato |
|---|---|
| `verifica_regressioni_istruzioni.py` | OK, 113 controlli |
| `verifica_famiglie_v8.py` | OK, 1000 esercizi, 0 errori |
| `colaudo_famiglie_v8.py` | OK, 1000 casi reali, 7331 blocchi MathML, 720 SVG, 0 errori |
| `verifica_indipendente_v8.py` | OK, 1160 casi finali, 0 errori |
| `verifica_mcm_v8.py` | OK, 12 casi (scomposizione, MCM, barrature, moltiplicatori, equivalenza, ordine, HTML e PDF) |
| `verifica_classificazione_v8.py` | OK, 83 casi |
| `verifica_correzioni_v8.py` | OK (MathML, confronti esatti, tabella, FBD) |
| `verifica_metodi_pubblici_v8.py` | OK, 54 richieste pubbliche coperte |
| `verifica_studio_segni_v8.py` | OK, 18 casi, 619 controlli |
| `verifica_anteprima_v8.py` | OK, 71 controlli |
| `colaudo_generatore_v8.py` | OK, 30.000 generazioni, 0 errori |
| `colaudo_completo_v8.py` | OK: 83 classificazioni, 240 matematica, 450 fisica, 690 misto, 0 errori; `NOTAZIONE_V8: OK` su 13 documenti HTML/PDF |
| `editor_grafico_parametrico\tests` | 14 test `unittest`, tutti superati |

---

## C. Risultati del generatore ricorsivo

Fonte: `tests\risultati\verifica_generatore_v8.json`. **30.000 generazioni**, seed registrati per ogni caso, **0 errori**, durata 8,17 s.

| Algoritmo | Generazioni | Esito |
|---|---:|---|
| `genera_somma(valore, ...)` | 10.000 | 0 errori |
| `genera_prodotto(valore, ...)` | 10.000 | 0 errori; 2425 richieste impossibili gestite come impossibilità controllata, non come errore |
| generatore completo con livelli | 10.000 | 0 errori; 500 generazioni ripetute per la riproducibilità |

Distribuzione sui tre limiti numerici (il limite riguarda gli operandi scritti, non il target; `limita_anche_target` resta separato):

| Limite M | Somme | Prodotti | Ricorsivi |
|---:|---:|---:|---:|
| 5 | 3355 | 3390 | 3395 |
| 9 | 3312 | 3345 | 3256 |
| 20 | 3333 | 3265 | 3349 |

Distribuzione sui livelli richiesti:

| Livello richiesto | 1 | 2 | 3 | 4 | 5 | 6 | 8 |
|---:|---:|---:|---:|---:|---:|---:|---:|
| Generazioni | 1440 | 1345 | 1461 | 1444 | 1404 | 1456 | 1450 |

Profondità effettiva dell'albero AST misurata: 2 → 820, 3 → 509, 4 → 1061, 5 → 1322, 6 → 1415, 7 → 1425, 8 → 1470, 9 → 448, 10 → 1068, 11 → 384, 12 → 78. `genera_livelli()` applica il criterio `profondita_effettiva` e rigenera il livello quando `_profondita(nodo_livello) < indice`; nei 10.000 casi i tentativi usati sono 1 (9857), 2 (130) e 3 (13), senza fallimenti. Per ogni livello richiesto (1, 2, 3, 4, 5, 6, 8) esistono generazioni con profondità effettiva uguale o superiore.

Tentativi per raggiungere la profondità richiesta: 1 tentativo → 9857 casi, 2 tentativi → 130, 3 tentativi → 13. Fattori unitari espliciti nei prodotti semplici: 4060 (valori piccoli/primi, comportamento atteso); **0** nelle espressioni ricorsive complete. Ogni sostituzione è verificata per equivalenza esatta prima dell'accettazione e l'intera espressione viene rivalutata a ogni livello. Campioni con seed, parametri, testo e valore sono nel JSON; output: `Output\test_collaudo_generatore_v8.html` e `.pdf`.

---

## D. Risultati dello studio del segno

Fonte: `tests\risultati\verifica_studio_segni_v8.json` — **18 casi**, **619 controlli**, **0 errori**; `Output\test_studio_segni_v8.html` e `.pdf`.

Casi dedicati (un caso può rientrare in più categorie):

| Categoria | Casi dedicati | Esempio tra quelli eseguiti |
|---|---:|---|
| Zeri semplici | 3 | `zero semplice`, `zero negativo`, `due zeri semplici` |
| Zeri doppi / molteplicità pari | 5 | `zero doppio`, `zeri multipli`, `fattore comune doppio`, `soluzione vuota`, `tutto il dominio` |
| Zeri di molteplicità superiore | 1 | `zeri multipli` (`(x+3)²(x-2)³`) |
| Poli semplici | 1 | `polo semplice` |
| Poli doppi | 1 | `polo doppio` |
| Fattori comuni | 2 | `fattore comune ridotto`, `fattore comune doppio` |
| Valori frazionari | 3 | `radici frazionarie`, `radici ravvicinate`, `valori misti` |
| Quattro o più punti critici | 3 | `zeri e poli` (4), `sei punti critici` (7), `otto punti critici` (9) |
| Estremi inclusi (disequazioni non strette) | 4 | `due zeri semplici`, `zeri e poli`, `fattore comune ridotto`, `valori misti` |
| Punto escluso esplicito dalle condizioni | 1 | `punto escluso esplicito` |

Ulteriori casi presenti: `zeri e poli`, `radici e poli intercalati`, `disequazione sempre vera` (`tutto il dominio`), `disequazione impossibile` (`soluzione vuota`), punti critici molto vicini (`1/3` e `1/2`). L'apertura/chiusura di tutti gli estremi è stata verificata in tutti e 18 i casi; i segni della tabella e del diagramma sono stati confrontati con il segno calcolato in modo indipendente su un campione esatto di ogni intervallo. Nel caso `valori misti` il punto isolato `-7/3` è emesso come `[-7/3;-7/3]` e reso come `{-7/3}` nel formato testuale canonico. Dimensioni massime misurate: tabella 760×186 px, diagramma 760×172 px.

---

## E. Verifica grafica

### HTML — DOM reale nel browser (non solo presenza dei file)

| Documento | `<math>` | `<svg>` | `math` a dimensione zero | `svg` a dimensione zero | Overflow | Testo SVG < 9 px | Larghezza = client | Colore testo |
|---|---:|---:|---:|---:|---:|---:|---|---|
| `test_collaudo_v8_matematica.html` | 1581 | 60 | 0 | 0 | 0 | 0 | 985 = 985 | `rgb(0,0,0)` |
| `test_collaudo_v8_interi.html` | 3670 | 360 | 0 | 0 | 0 | 0 | 985 = 985 | `rgb(0,0,0)` |
| `test_collaudo_v8_frazioni.html` | 3661 | 360 | 0 | 0 | 0 | 0 | 985 = 985 | `rgb(0,0,0)` |

### PDF unito

- 1520 pagine, 10.349.670 byte, segnalibri a p. 1 (matematica, 315 pagine), p. 316 (interi, 604 pagine), p. 920 (frazioni, 601 pagine).
- Gate testuale: nomi interni 0, numerazioni duplicate 0, `*` 0, `×` 0, `·` 0, `⋅` 10441.
- Geometria: blocchi fuori pagina **0**; pagine con disegni vettoriali **1398**.
- Punto isolato `{−1}` presente a pag. 905; pattern di segni `+,-,+,-,+` presente in 81 pagine (prime: 301, 314, 771…).
- Font minimo misurato: 5,84 pt; dimensioni più frequenti: 9,6 pt (26784), 13,2 pt (19651), 7,9 pt (16689), 16,0 pt (11842), 17,2 pt (10733).

### Schermate prodotte

Cartella: `tests\risultati\verifica_grafica\`. Le pagine PDF sono state rasterizzate a 918×1188 px; la percentuale di inchiostro (pixel con luminanza < 160, campionamento 1 px ogni 4) misura la presenza effettiva di contenuto stampato:

| Schermata | Contenuto dimostrato | Inchiostro |
|---|---|---:|
| `pdf_01_inizio_matematica_p1.png` | struttura iniziale, esercizi senza svolgimenti | 2,61% |
| `pdf_02_tabella_segni_p234.png` | tabella dello studio del segno | 4,13% |
| `pdf_03_studio_secondogrado_p280.png` | forma normale e discriminante | 2,19% |
| `pdf_04_mcm_denominatori_p154.png` | scomposizione denominatori e MCM (pagg. 154–162, 140 occorrenze) | 3,01% |
| `pdf_05_punto_isolato_p905.png` | radice doppia con punto incluso | 1,02% |
| `pdf_06_inizio_frazioni_p922.png` | inizio libreria frazioni | 1,24% |
| `pdf_07_formula_quadratica_p195.png` | formula quadratica (pagg. 195–203, 200 occorrenze) | 2,89% |
| `pdf_08_frazione_lunga_p1106.png` | frazione lunga con parentesi annidate | 2,85% |

Sono presenti anche `html_matematica_inizio.png`, `html_interi_inizio.png`, `html_frazioni_inizio.png` (1200×900, browser headless).

Il giudizio grafico si basa su DOM misurato, geometria PDF, testo estratto e conteggio dell'inchiostro: **il modello corrente non può ispezionare visivamente le immagini**, quindi le schermate sono state prodotte e misurate ma non «guardate». Questo limite è dichiarato anche in G.

---

## F. File modificati

Copie di sicurezza: `Configurazione\Backup\revisione_istruzioni_20261129`. Confronto SHA-256 con il backup: 14 file di codice modificati; elenco curato sotto (il backup non conteneva tutti i file poi presenti, per cui un confronto integrale produrrebbe un elenco rumoroso).

| File | Motivo della modifica |
|---|---|
| `Motore\protocolli.py` | raggruppamento MathML di base/frazione/radice, parentesi su `b`, `a`, `c`, `4ac`, formula risolutiva; rimozione dello span `origine` dall'HTML visibile; serializzazione di `punti_soluzione` |
| `Motore\equazioni.py` | `_nega()` assorbe il segno nei numeri/prodotti invece di generare unari annidati |
| `Motore\trasformazioni.py` | soppressione dei passaggi identitari (`-4/7 = -4/7`) |
| `Frazioni\risolutori.py` | modello canonico `StudioSegno.punti_soluzione`/`soluzione`, ordinamento corretto di `-∞`, conservazione dei punti isolati |
| `Grafica\studio_segno.py` | segno effettivo nella tabella, diagramma cartesiano SVG, simbolo `⋅`, aumento delle dimensioni del testo |
| `metodi\metodi.py` | `prodotto_annotato` e `scr_sci` usano `⋅`; uniformazione dei nodi `<mo>` in `normalizza_matematica_html()` |
| `metodi\collaudo_v8_matematica.py` | soluzione testuale dal modello canonico, notazione `{p}`, rimozione prefissi numerici |
| `metodi\collaudo_v8_famiglie.py` | forma canonica famiglia 12, separazione enunciato/svolgimento, contatori diagnostic scarti |
| `motore_esercizi.py` | CSS `overflow-wrap:anywhere` sui risultati lunghi |
| `tests\verifica_regressioni_istruzioni.py` | **nuovo**: 7 casi obbligatori §13 e controlli generali §2/6/10/11 |
| `tests\unifica_pdf_v8.py` | **nuovo**: unione PDF, segnalibri e gate sul testo stampato |
| `tests\verifica_famiglie_v8.py`, `tests\verifica_indipendente_v8.py` | accettazione di `{p}` come intervallo degenere chiuso |
| `tests\verifica_mcm_v8.py` | nuovo test su denominatori sviluppati `6x-12`, `4x+12` e CE originarie |
| `tests\verifica_metodi_pubblici_v8.py`, `tests\verifica_studio_segni_v8.py` | adeguamento ai nuovi output `⋅` e al modello canonico |
| `tests\colaudo_generatore_v8.py` | contatori per limiti, livelli e profondità effettiva |
| `tests\risultati\verifica_generatore_v8.json` | ricalcolo con i nuovi contatori |
| `tests\risultati\verifica_scarti_v8.json` | **nuovo**: 1022 tentativi, 1000 accettati, 22 scartati |
| `tests\risultati\regressioni_istruzioni.json` | **nuovo**: 113 controlli, 0 errori |
| `tests\risultati\verifica_finale_sessione.log` | **nuovo**: log integrale delle suite eseguite |
| `tests\risultati\verifica_grafica\*.png` | **nuovi**: 8 pagine PDF + 3 anteprime HTML |
| `Output_unificato_v8.pdf` | **nuovo/regenerato**: 1517 pagine, PDF unificato finale |

Non sono stati modificati: V7, V6, le librerie di produzione fisiche, il generatore ricorsivo di `Motore\espressioni.py` (solo collaudato), né `Grafica\svg.py` in questa revisione. L'editor grafico parametrico resta integrato in `verifichissimo_v8\editor_grafico_parametrico`; la copia esterna è stata eliminata.

---

## G. Problemi residui

1. **Font PDF sotto 7 pt.** L'audit misura **8227 span** con dimensione < 7 pt (minimo 5,84 pt): 2170 a 6,31 pt, 2161 a 6,27 pt, 1840 a 6,88 pt, 1838 a 6,84 pt, 101 a 5,84 pt, 60 a 6,96 pt, 57 a 6,13 pt. Esempi estratti: etichette di punti critici frazionari (`3/5`, `-1/2`), la lettera `S`, e l'intestazione `Studio del segno — disequazione di primo grado`. Sono il risultato della scala di stampa applicata agli SVG: nel DOM HTML tutti i testi SVG sono ≥ 9 px, con zero overflow e zero sovrapposizioni rilevate, ma dopo la rasterizzazione PDF alcune etichette scendono sotto 7 pt. Non è un difetto matematico né di geometria (0 blocchi fuori pagina), ma resta una limitazione tipografica per la stampa in scala ridotta.
2. **Testo dei diagrammi non selezionabile nel PDF.** Gli SVG sono vettori: il testo estratto dai PDF non espone i caratteri dei diagrammi. Il controllo è stato quindi fatto sul DOM renderizzato dell'SVG nell'HTML corrispondente e sulla geometria del PDF, non sul testo selezionabile del diagramma nel PDF.
3. **Ispezione visiva delle immagini non disponibile.** Le 11 schermate sono state generate e misurate (dimensioni, inchiostro, geometria), ma non visionate dal modello: il giudizio si appoggia su misure strumentali e test automatici, non su una valutazione estetica umana.
4. **GUI in modalità offscreen.** La suite dell'anteprima usa Qt `offscreen`: verifica flag, attributi, geometria ed eventi in modo deterministico, ma non riproduce il gestore finestre di Windows. Il comportamento visivo sul desktop andrebbe confermato avviando `verifichissimo_v8.py`.
5. **Prodotti impossibili per costruzione.** 2425 delle 10.000 richieste di `genera_prodotto` non ammettono fattorizzazione entro il limite (`M=5/9/20`); vengono segnalate come impossibilità controllata e non sono errori, ma restano escluse dalla generazione.
6. **Verifica aggregata della profondità nel collaudo.** Il generatore controlla la profondità effettiva a ogni livello, ma il collaudo automatico verifica solo che, per ciascun livello richiesto, *esista almeno una* generazione che lo raggiunga o superi (`colaudo_generatore_v8.py`, controllo `any(k >= richiesta ...)`). La garanzia caso per caso deriva dal criterio interno `profondita_effettiva`, non da un controllo per-case del test.
7. **Radici non razionali.** `studia_segno()` gestisce radici razionali esatte; le radici non razionali vengono segnalate come `zeri_*_parziali` e non vengono inventate. Non sono state quindi validate con lo stesso rigore delle radici razionali.
8. **Confronto con il backup parziale.** La cartella `Configurazione\Backup\revisione_istruzioni_20261129` non contiene tutti i file presenti in V8: l'elenco F è stato quindi costruito in modo curato, non come differenza integrale automatica. Non esiste un repository git: le modifiche non sono committate.
9. **Nessun altro difetto matematico residuo** è stato rilevato nelle suite eseguite: 1160 esercizi verificati in modo indipendente, 18 casi di segno e 30.000 generazioni con 0 errori. Per la revisione successiva del nucleo polinomiale e del punto 8 vedere la sezione H e il rapporto dedicato `tests\risultati\rapporto_nucleo_polinomiale_v8.md`.

---

## H. Revisione successiva: nucleo polinomiale e affidabilità del punto 8

Data: 2026-11-29. Backup preventivo: `Configurazione\Backup\nucleo_polinomiale_20261129`. Rapporto tecnico completo, con input/atteso/ottenuto espliciti: `tests\risultati\rapporto_nucleo_polinomiale_v8.md`. Log aggiornato: `tests\risultati\verifica_finale_sessione.log`.

Difetti riprodotti prima della correzione: perdita del coefficiente in `scomponi(2x+3)` (ricostruzione `x+3/2` invece di `2x+3`); `MCM(2x+3,3x+2)` monico invece di `6x²+13x+6`; molteplicità dei fattori irriducibili ripetuta persa (`(x²+1)²` come fattore unico); sei casi con polinomio nullo e `parte_primitiva(0)` con `ZeroDivisionError`; radice intera floating point inaffidabile; punto 8 con risultato reale chiamato ma scartato. Dopo aver reso il test severo sono emersi due difetti reali in `somma_frazioni`: coefficiente scalare del denominatore comune dimenticato e segno «−» non applicato agli addendi.

Correzioni mirate: `Frazioni\polynomial.py` (coefficiente esterno, fattorizzazione irriducibile con molteplicità tramite decomposizione senza quadrati e Kronecker intera, gestione esplicita dello zero, `isqrt`); `metodi\metodi.py` (MCM dei coefficienti dei denominatori in `somma_frazioni`); `metodi\collaudo_v8_famiglie.py` (segni applicati, risultato del metodo verificato ed esposto, errore iniettato che fa fallire il test); nuovo `tests\verifica_nucleo_polinomiale_v8.py`. Non sono stati modificati risolutore, studio segni, grafica, GUI, paginatore, renderer o generatore ricorsivo.

Convenzione documentata: contenuto razionale positivo, fattori monici, coefficiente direttivo positivo; `MCD(0,p)=MCD(p,0)=p` nella normalizzazione del programma, `MCD(0,0)=0`, `MCM(0,p)=MCM(p,0)=MCM(0,0)=0`; `MCD·MCM ~ P·Q` a meno di unità razionale.

Risultati: nuovo test **OK (54 controlli, 0 errori)**; MCM 12 casi OK; regressioni 113 OK; correzioni, metodi pubblici 54, classificazione 83, studio segni 18/619, anteprima 71, famiglie 1000 e collaudo famiglie 1000/7331 blocchi/720 SVG OK; generatore 30.000/0 OK; collaudo completo OK; 14 `unittest` dell'editor OK; indipendente **1160 casi, 0 errori**; PDF unito rigenerato con **1520 pagine**. I tre HTML canonici e il PDF sono stati rigenerati dopo `colaudo_completo_v8.py`, che sovrascrive l'HTML matematico con quantità 10.

---

## I. Chiusura definitiva del nucleo polinomiale — sei sezioni obbligatorie

Data: 2026-11-29. Interprete: `C:\Users\ghiso\OneDrive\Documents\verifichissimo\verifichissimo_v8\.venv\Scripts\python.exe`. Directory di lavoro: `C:\Users\ghiso\OneDrive\Documents\verifichissimo\verifichissimo_v8`. Ambito: solo `verifichissimo_v8`; V7, V6 e altre versioni non toccate.

### I.1 Discrepanza nella somma delle quattro frazioni

Il valore realmente restituito da `somma_frazioni`, misurato eseguendo il metodo reale senza sostituirlo, è `(-150x⁴-737x³+937x²+8678x+152)/(9(x+4)²(x-4)(x-2))`, ossia numeratore `152+8678x+937x²-737x³-150x⁴` e denominatore `1152-288x-216x²+18x³+9x⁴`. Il vecchio rapporto dichiarava invece `(-150x⁴+109x³+829x²+4070x+152)/(9(x+4)²(x-4)(x-2))` e `334/45` in `x=1`: si trattava di una trascrizione errata, non di un errore dell'algoritmo. Non è stato quindi necessario modificare `somma_frazioni` in questo intervento.

Il confronto esatto usa il riferimento indipendente `-150x⁵-1337x⁴-2011x³+12426x²+34864x+608` su `9x⁵+54x⁴-144x³-1152x²+4608` e verifica l'identità per prodotto incrociato con coefficienti `Fraction` esatti: `n_metodo·d_rif = n_rif·d_metodo`. In `x=1` metodo e riferimento danno entrambi `592/45`; il valore `334/45` è respinto dal test. Il test `tests\verifica_somma_quattro_v8.py` copre inoltre i quattro addendi, il segno del terzo, il quarto numeratore negativo, il coefficiente `9`, le condizioni di esistenza `{-4,4,2}`, l'esposizione del risultato reale del metodo e l'errore iniettato: **OK, 20 controlli, 0 errori**.

### I.2 Indipendenza di MCD e MCM

`mcd` usa l'algoritmo di Euclide esatto su polinomi a coefficienti razionali (`_mcd_polinomico`) e moltiplica il divisore monico per il MCD dei coefficienti direttivi; `mcm` usa `MCD(P,Q)·(P/MCD)·(Q/MCD)` con divisioni polinomiali esatte e normalizzazione `.principale`. Né `mcd` né `mcm` chiamano `fattori()` o `scomponi()`. La normalizzazione storica resta: contenuto razionale positivo, fattori monici, coefficiente direttivo positivo, unità non comuni escluse; i sei valori obbligatori e le convenzioni sui polinomi nulli sono preservati.

L'indipendenza è dimostrata da `verifica_indipendenza_fattorizzazione()`, che rende `Polinomio.fattori()` incompatibile con qualsiasi chiamata (solleva `AssertionError`) e verifica MCD, MCM, divisibilità esatta e relazione `MCD·MCM ~ P·Q` su fattore quartico condiviso, quadratici irriducibili ripetuti, costanti, segno negativo e casi con zero. `verifica_limite_kronecker()` simula il superamento del limite: `scomponi().completa=False`, ricostruzione esatta, MCD/MCM corretti e `mcm_strutturato()` coerente con il MCM euclideo. Il residuo non viene più dichiarato irriducibile senza dimostrazione. Il test esteso del nucleo è **OK, 79 controlli, 0 errori**.

### I.3 File modificati

- `verifichissimo_v8\Frazioni\polynomial.py`: flag privato di incompletezza, `_coefficiente_direttivo`, MCD euclideo, MCM per divisioni esatte, campi `completa` con default `True`, coerenza di `mcm_strutturato`.
- `verifichissimo_v8\tests\verifica_nucleo_polinomiale_v8.py`: import del modulo polinomiale, due nuove funzioni di verifica e chiamate relative; 54 → 79 controlli.
- `verifichissimo_v8\tests\verifica_somma_quattro_v8.py`: **file aggiunto**, 20 controlli indipendenti sulla somma di quattro frazioni.
- `verifichissimo_v8\tests\risultati\rapporto_nucleo_polinomiale_v8.md`, `rapporto_finale_v8.md`, `verifica_finale_sessione.log`: documentazione e log aggiornati.

Artefatti rigenerati: `tests\risultati\verifica_nucleo_polinomiale_v8.json`, `tests\risultati\verifica_somma_quattro_v8.json`, tre HTML canonici seed `20261128`/quantità `20`, `tests\risultati\verifica_finale_indipendente.json`, `Output_unificato_v8.pdf`. In questo intervento non sono stati modificati `metodi\metodi.py`, `metodi\collaudo_v8_famiglie.py`, risolutore frazionario, studio segni, grafica, GUI, paginatore, renderer o generatore ricorsivo.

### I.4 Test eseguiti

Tutti i comandi sono stati eseguiti da `verifichissimo_v8` con `.venv\Scripts\python.exe -B`.

| Comando | Esito |
|---|---|
| `tests\verifica_somma_quattro_v8.py` | OK, 20 controlli, 0 errori |
| `tests\verifica_nucleo_polinomiale_v8.py` | OK, 79 controlli, 0 errori |
| `tests\verifica_mcm_v8.py` | OK, 12 casi |
| `tests\verifica_regressioni_istruzioni.py` | OK, 113 controlli |
| `tests\verifica_correzioni_v8.py` | OK |
| `tests\verifica_metodi_pubblici_v8.py` | OK, 54 richieste pubbliche |
| `tests\verifica_classificazione_v8.py` | OK, 83 casi |
| `tests\verifica_studio_segni_v8.py` | OK, 18 casi, 619 controlli |
| `tests\verifica_anteprima_v8.py` | OK, 71 controlli |
| `tests\verifica_famiglie_v8.py` | OK, 1000 esercizi |
| `tests\colaudo_famiglie_v8.py` | OK, 1000 casi, 7331 blocchi MathML, 720 SVG |
| `tests\colaudo_generatore_v8.py` | OK, 30000 generazioni, 0 errori, 10,0 s |
| `tests\colaudo_completo_v8.py` | OK, `NOTAZIONE_V8: OK` su 13 documenti |
| `-m unittest discover -s editor_grafico_parametrico\tests` | OK, 14 test, 0 fallimenti |
| `tests\esegui_testa_libreria_v8.py` × 3 | OK, seed `20261128`, quantità 20 |
| `tests\unifica_pdf_v8.py` | OK, 1520 pagine, 10.349.670 byte |
| `tests\verifica_indipendente_v8.py` | OK, 1160 casi, 0 errori, 0 problemi di documento |

Il primo `colaudo_completo_v8.py` era fallito per 13 asterischi visibili in un HTML di prova generato dal nuovo test; rimossa la generazione di quell'HTML, i dettagli restano nel JSON e la suite è passata. Non eseguiti: GUI con gestore finestre reale e ispezione visiva umana, per assenza di sessione grafica e fuori dal perimetro; test di V7/V6 esclusi dall'incarico.

### I.5 Problemi residui

- **Matematici:** nessuno nei due problemi richiesti; somma verificata per identità esatta e MCD/MCM corretti senza fattorizzazione.
- **Computazionali:** limite di 200.000 combinazioni di Kronecker ancora presente, ma segnalato esplicitamente e senza effetto su MCD/MCM.
- **Presentazione:** `mcm_strutturato()` può mostrare un unico residuo quando la fattorizzazione è incompleta; il valore del MCM resta corretto.
- **Grafici/tipografici:** etichette SVG sotto 7 pt e testo dei diagrammi non selezionabile nel PDF, preesistenti e fuori dal perimetro.
- **Processo:** assenza di repository git; modifiche uncommitted; backup limitato ai file effettivamente modificati.

### I.6 Backup

Copia preventiva creata prima delle modifiche del secondo intervento: `C:\Users\ghiso\OneDrive\Documents\verifichissimo\verifichissimo_v8\Configurazione\Backup\nucleo_polinomiale_20261129b`. Contiene `Frazioni\polynomial.py`, `tests\verifica_nucleo_polinomiale_v8.py`, `tests\risultati\rapporto_nucleo_polinomiale_v8.md`, `tests\risultati\rapporto_finale_v8.md`, `tests\risultati\verifica_finale_sessione.log`. Il backup del primo intervento resta in `Configurazione\Backup\nucleo_polinomiale_20261129`.
