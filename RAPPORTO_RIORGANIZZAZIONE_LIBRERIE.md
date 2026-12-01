# Riorganizzazione delle librerie di Verifichissimo

Rapporto di analisi (Fase 1) e progetto architetturale (Fase 2).

Cartella di lavoro: `verifichissimo_librerie_ordinate`
Cartella di riferimento intoccata: `verifichissimo_riordinato`

---

## 1. Analisi dell'architettura attuale (Fase 1)

### 1.1 Struttura delle cartelle

La copia di lavoro contiene 25 elementi di primo livello, tra cui:

- `verifichissimo.py` — entry point;
- `Configurazione/` — modelli, caricamento librerie, compositore;
- `Dati/Librerie/<Materia>/<Tipo>/<Nome>.json` — librerie;
- `services/` — orchestrazione (scansione, generazione, esportazione);
- `motore_esercizi.py` — generazione HTML di raccolte di esercizi;
- `metodi/` — package di metodi condivisi (`metodi.py`, `metodi_visualizzazione.py`);
- `Motore/`, `Frazioni/`, `Grafica/`, `Impaginazione/`, `ui/`, `layout/`;
- `tests/` — collaudi storici.

La copia di lavoro differisce dall'originale per **un solo file non presente nell'originale**:
`Dati/Librerie/Matematica/Numeri casuali/somme_prodotti_interi.json`.
Il file `somme_prodotti_interi_modello_estendibile.json`, indicato dall'utente come
unica libreria di riferimento, è presente in entrambe le cartelle ed è identico
byte per byte. Tutti gli altri 210 file coincidono per hash SHA-256.

### 1.2 Catena di caricamento effettiva

```
verifichissimo.py
  -> services.services.V2Services
       -> Configurazione.gestore_librerie.GestoreLibrerie
       -> services.services.ricarica_librerie()
            per ogni Materia in Dati/Librerie:
              GestoreLibrerie._percorsi_libreria()      # scoperta file
              GestoreLibrerie._carica_singola_libreria() # dispatch .json / .py
                -> Configurazione.librerie_json.carica_libreria()
                     -> carica_dati()          # json.loads
                     -> valida_libreria()      # schema, campi, compilazione
                     -> ESECUTORE.funzione()   # compile+exec in memoria
       -> Configurazione.compositore.CompositoreVerifiche
            -> InfoEsercizio.funzione()        # chiamata senza argomenti
```

Punti di integrazione da modificare per il nuovo formato:

| Punto | File | Ruolo |
|---|---|---|
| Scoperta dei file | `Configurazione/gestore_librerie.py::_percorsi_libreria` | oggi cerca `*.json` e `*.py` |
| Dispatch | `Configurazione/gestore_librerie.py::_carica_singola_libreria` | oggi distingue `.json` da `.py` |
| Costruzione `InfoLibreria` | `Configurazione/librerie_json.py::carica_libreria` | modello da replicare per il nuovo formato |
| Esecuzione codice | `Configurazione/librerie_json.py::EsecutoreGeneratori` | namespace isolato, builtins/import limitati |
| Contesto tecnico UI | `Configurazione/librerie_json.py::genera_contesto_v10` | descrive lo schema vigente |

Il contratto a valle è stabile: ogni `InfoEsercizio.funzione` è un callable
**senza argomenti** che restituisce `[testo, soluzione, risultato]`.
Se il nuovo caricatore produce gli stessi `InfoEsercizio`, compositore, HTML e
PDF non richiedono modifiche.

### 1.3 La libreria «Somme e prodotti di interi»

File di riferimento:
`Dati/Librerie/Matematica/Numeri casuali/somme_prodotti_interi_modello_estendibile.json`

- schema `1.0`, nessuna sezione `methods`;
- 6 esercizi, tutti con lo **stesso identico** `generator.code` (415 righe);
- l'unica differenza tra gli esercizi è la coppia di argomenti passata a
  `crea_esercizio(annidata, modalita)`:

| Esercizio | Nome | Livello | `annidata` | `modalita` |
|---|---|---|---|---|
| es1 | Calcolo immediato | livellobase | `False` | `totale` |
| es2 | Priorità delle operazioni | livellobase | `False` | `livelli` |
| es3 | Calcolo passo passo | livellobase | `False` | `passo` |
| es4 | Calcolo con parentesi | livellobase | `True` | `totale` |
| es5 | Parentesi e priorità | livellobase | `True` | `livelli` |
| es6 | Parentesi passo passo | livellobase | `True` | `passo` |

Il codice contiene 35 funzioni di primo livello e la classe `livellobase`
(6 `staticmethod`), che è solo un contenitore di entry point.

### 1.4 Algoritmi individuati e dipendenze

| Famiglia | Funzioni | Dipendenze |
|---|---|---|
| Modello matematico | `numero`, `razionale`, `monomio`, `polinomio`, `prodotto`, `gruppo`, `_copia_elemento` | `fractions.Fraction` |
| Algebra canonica | `_p_somma`, `_p_prodotto`, `_polinomio_elemento`, `_polinomio_vettore`, `calcolo_algebrico` | modello, `Fraction` |
| Valutazione intera | `_valore_intero_elemento`, `valore_elemento`, `calcolo_totale` | modello, `Fraction` |
| Rappresentazione MathML | `_mostra_razionale`, `_mostra_monomio`, `_mostra_polinomio`, `_mostra_elemento`, `_mostra_somma`, `mostra_espressione` | modello, algebra, **metodi esterni** `mn`, `mo`, `mat`, `riga`, `parentesi` |
| Generazione | `genera_intero`, `genera_prodotto_interi`, `genera_espressione`, `genera_annidata` | `random`, modello, valutazione |
| Svolgimento | `_nega_elemento`, `_contiene_gruppo_negativo`, `_distribuisci_negazioni`, `_contiene_prodotto`, `_prodotti_svolti`, `svolgimento_passo_passo`, `svolgimento_stesso_livello`, `_completo`, `_soluzione_passaggi`, `crea_esercizio` | modello, valutazione, rappresentazione |
| Entry point | classe `livellobase` (es1–es6) | `crea_esercizio` |

Dipendenze esterne reali già usate dal codice:

```python
import random
from fractions import Fraction
from metodi.metodi_visualizzazione import mn, mo, mat, riga, parentesi
```

Algoritmi condivisi: **l'intero blocco di funzioni è condiviso dai 6 esercizi**;
gli esercizi non hanno codice proprio oltre alla chiamata a `crea_esercizio`.
Non esistono funzioni duplicate all'interno del file: la duplicazione attuale è
la ripetizione del medesimo codice in ciascuno dei 6 `generator.code`.

### 1.5 Estrazioni possibili

1. **Metodi interni alla libreria** — tutte le 35 funzioni, ciascuna definita una
   sola volta, richiamabili dagli esercizi.
2. **Metodi esterni** — le 5 primitive di visualizzazione già fornite da
   `metodi.metodi_visualizzazione` (`mn`, `mo`, `mat`, `riga`, `parentesi`).
   Sono l'unica dipendenza condivisa reale oggi presente: non si creano moduli
   nuovi privi di utilizzatori.
3. **Codice specifico degli esercizi** — solo la chiamata
   `crea_esercizio(annidata, modalita)`, con i due valori nella sezione `DATI`.

Il modello algebrico (`numero`, `razionale`, `monomio`, `polinomio`,
`calcolo_algebrico`) è un candidato futuro all'estrazione in un modulo condiviso,
ma oggi non è usato da altre librerie: estrarlo subito creerebbe un modulo senza
utilizzatori, quindi resta nei metodi interni. La progettazione del formato
consente di spostarlo in `METODI ESTERNI` senza modificare gli esercizi.

### 1.6 Modifiche necessarie a Verifichissimo

- scoprire l'estensione `.vlib`;
- instradare i file `.vlib` al nuovo parser;
- mantenere invariati `InfoLibreria`, `InfoEsercizio`, compositore, HTML e PDF;
- mantenere il supporto JSON per le altre 15 librerie non ancora convertite;
- aggiornare il contesto tecnico mostrato dall'interfaccia e il README.

---

## 2. Progetto del nuovo formato (Fase 2)

### 2.1 Nome e caratteristiche

Formato **VLB** (Verifichissimo Library), estensione `.vlib`.

Proprietà:

- testo UTF-8, riga per riga, leggibile e modificabile a mano;
- struttura a sezioni con parole chiave esplicite, non basata sull'indentazione;
- blocchi di codice Python delimitati e copiati **verbatim**;
- valori scalari e strutture annidate tramite literal Python (`true`/`false`
  accettati come sinonimi di `True`/`False`);
- nessun ID ridondante negli esercizi: il nome è l'identificativo leggibile,
  la numerazione `esN` è derivata dal parser per compatibilità interna.

### 2.2 Sintassi

```text
LIBRERIA <identificativo>
  NOME <nome visualizzato>
  DESCRIZIONE <descrizione>
  VERSIONE <intero>                       # opzionale, default 1

  DIPENDENZE
    IMPORTA <modulo>
    DA <modulo> IMPORTA <nome>[, <nome>...]
  FINE DIPENDENZE

  METODI INTERNI
    METODO <nome_funzione>
      CODICE
<codice Python verbatim, a partire da colonna 0>
FINE CODICE
    FINE METODO
  FINE METODI INTERNI

  METODI ESTERNI
    METODO <nome> DA <modulo>
  FINE METODI ESTERNI

  ESERCIZIO <nome>
    DESCRIZIONE <descrizione>
    LIVELLO <livello>
    DATI
      <chiave> = <valore>
    FINE DATI
    CODICE
def genera(dati):
    ...
FINE CODICE
  FINE ESERCIZIO

FINE LIBRERIA
```

Regole lessicali:

- fuori dai blocchi di codice, le righe vuote e quelle che iniziano con `#`
  sono ignorate;
- le parole chiave sono sensibili alle maiuscole e vengono riconosciute dopo
  aver rimosso gli spazi iniziali e finali;
- l'indentazione delle righe strutturali è libera e non significativa;
- nessun commento in linea: `#` è commento solo se è il primo carattere utile;
- i valori testuali occupano il resto della riga e possono essere racchiusi tra
  virgolette doppie quando contengono spazi iniziali/finali o caratteri speciali;
- `CODICE` apre un blocco; `FINE CODICE` lo chiude e deve trovarsi **a colonna 0**
  (nessuno spazio iniziale). Questa condizione non può verificarsi in codice
  Python valido del progetto e rende il delimitatore non ambiguo;
- il contenuto del blocco è conservato esattamente, riga per riga, inclusi
  spazi, tabulazioni e righe vuote.

`DATI`: una riga per parametro, `chiave = valore`. Le chiavi sono identificatori
Python. I valori sono literal Python (`12`, `-3`, `0.5`, `"testo"`, `True`,
`False`, `None`, liste e dizionari anche annidati); `true` e `false` minuscoli
sono convertiti in `True`/`False`. Un valore non interpretabile come literal
viene conservato come stringa.

### 2.3 Semantica delle sezioni

- **DIPENDENZE**: import eseguiti una sola volta nel namespace della libreria.
  I moduli sono validati contro la stessa allowlist del caricatore JSON.
- **METODI INTERNI**: ogni `METODO` definisce una funzione nel namespace comune
  della libreria. I metodi possono richiamarsi tra loro. I nomi devono essere
  identificatori unici; i nomi con `_` iniziale sono privati per convenzione.
- **METODI ESTERNI**: elenco dichiarativo `nome -> modulo`. Il parser importa il
  modulo, verifica che l'attributo esista e sia callable e lo inietta nel
  namespace. Nessuna copia del codice esterno.
- **ESERCIZIO**: metadati (`nome`, `descrizione`, `livello`), dati e codice.
  Il codice deve definire `genera(dati)`. Il parser espone all'applicazione un
  callable senza argomenti che invoca `genera` con il dizionario `DATI`.

### 2.4 Numerazione e livelli

Gli esercizi sono raggruppati per `LIVELLO`, nell'ordine di apparizione nel file.
All'interno di ogni livello il parser assegna `es1`, `es2`, ... in base
all'ordine nel file, così da produrre gli stessi `InfoEsercizio` del formato JSON
(`id_esercizio`, `numero`, `etichetta_livello`) senza introdurre ID nel formato.
Il livello deve rispettare `^livello(?:_?base|\d+)$`, come nel caricatore JSON.

### 2.5 Parser ed esecuzione

Nuovo modulo `Configurazione/librerie_vlib.py`:

1. `analizza_file(percorso) -> LibreriaVlb` — lettura, tokenizzazione, sintassi.
2. `valida_libreria(libreria) -> None` — nomi, livelli, unicità, compilazione.
3. `EsecutoreLibrerieVlb` — namespace isolato per libreria:
   dipendenze → metodi esterni → metodi interni → codice esercizio.
   Cache per contenuto, come `EsecutoreGeneratori`.
4. `carica_libreria_vlib(materia, percorso, gestore, radici) -> InfoLibreria`
   — stesso contratto di `carica_libreria`.

Regole di sicurezza comuni (allowlist moduli, builtins limitati, controllo dei
percorsi) vengono estratte in `Configurazione/sicurezza_librerie.py` e riusate
sia dal caricatore JSON sia dal nuovo parser, evitando duplicazioni.

### 2.6 Struttura dei moduli condivisi

La struttura esistente è già coerente con le famiglie richieste:

- `metodi/metodi_visualizzazione.py` — visualizzazione (metodi esterni);
- `metodi/metodi.py` — calcolo e modelli matematici condivisi;
- `Motore/`, `Frazioni/` — calcolo specialistico.

Non si creano nuovi package: le famiglie «calcoli / svolgimento / visualizzazione
/ generazione» sono rappresentate dai metodi interni della libreria e dai moduli
condivisi già esistenti. Eventuali estrazioni future (modello algebrico) potranno
essere dichiarate in `METODI ESTERNI` senza toccare gli esercizi.

### 2.7 File prodotti dalla Fase 3

- `Dati/Librerie/Matematica/Numeri casuali/somme_prodotti_interi_modello_estendibile.vlib`
- `Configurazione/librerie_vlib.py`
- `Configurazione/sicurezza_librerie.py`
- modifiche a `Configurazione/gestore_librerie.py`, `Configurazione/librerie_json.py`,
  `README.md`, `genera_contesto_v10`.

### 2.8 Piano di collaudo (Fase 4)

Per ogni esercizio e per un insieme di semi casuali fissi:

1. caricare la libreria originale JSON con il caricatore esistente;
2. caricare la nuova libreria VLB con il nuovo caricatore;
3. invocare i due generatori con lo stesso seed e confrontare in modo esatto
   `[testo, soluzione, risultato]`;
4. verificare che i metadati (nome, descrizione, livello, numero) coincidano;
5. confrontare l'HTML prodotto da `motore_esercizi.genera_esercizi` con gli
   stessi seed: deve essere identico byte per byte;
6. verificare i casi d'errore del parser (sezioni mancanti, metodi duplicati,
   riferimenti esterni inesistenti, codice non compilabile);
7. solo dopo il superamento: spostare i JSON sostituiti in `tests/riferimenti/`
   per conservare la verificabilità, e rimuoverli dalle librerie caricate.

### 2.9 Rischi e mitigazioni

| Rischio | Mitigazione |
|---|---|
| Alterazione del codice durante l'estrazione | estrazione automatica dall'AST del JSON, confronto AST e collaudo comportamentale |
| Delimitatore `FINE CODICE` dentro il codice | terminatore a colonna 0, condizione impossibile nel codice reale; test dedicato |
| Doppia libreria (`.vlib` + `.json`) | stesso `stem`, deduplica per `(cartella, stem)` con `.vlib` prioritario |
| Regressioni sul caricatore JSON | refactoring minimo, helper condivisi, collaudo delle librerie JSON esistenti |
| Perdita del riferimento di confronto | copia dei JSON sostituiti in `tests/riferimenti/` prima della pulizia |

---

## 3. Implementazione (Fase 3)

### 3.1 File creati

| File | Contenuto |
|---|---|
| `Configurazione/sicurezza_librerie.py` | allowlist moduli, builtins consentiti, `import_limitato`, `percorso_consentito`, `modulo_consentito` |
| `Configurazione/livelli_libreria.py` | `chiave_livello` / `etichetta_livello`, prima duplicati |
| `Configurazione/librerie_vlib.py` | parser, validatore, esecutore e `carica_libreria_vlib` |
| `Dati/Librerie/Matematica/Numeri casuali/somme_prodotti_interi_modello_estendibile.vlib` | libreria convertita (583 righe, 19 188 byte) |
| `tests/genera_vlib_somme_prodotti.py` | rigenera il `.vlib` dal JSON di riferimento |
| `tests/collaudo_vlib_somme_prodotti.py` | collaudo di equivalenza completo |
| `tests/riferimenti/LEGGIMI.md` | documentazione dei JSON di riferimento |

### 3.2 File modificati

| File | Modifica |
|---|---|
| `Configurazione/librerie_json.py` | rimosse le copie locali di allowlist/builtins/livelli, ora importate dai moduli condivisi; `genera_contesto_v10` descrive anche il formato VLB |
| `Configurazione/gestore_librerie.py` | scoperta `*.vlib`, deduplica per `(cartella, stem)` con `.vlib` prioritario, dispatch a `carica_libreria_vlib` |
| `ui/main_window.py` | la scheda «Modifica generale» elenca anche i `.vlib` e li valida con il parser VLB (i `.py` restano non validati come prima) |
| `ui/forms/ModifyTab.ui` | etichetta del pulsante da «Valida JSON» a «Valida» |
| `README.md` | documentata la sintassi VLB mantenendo la nota sul formato JSON |

Nessuna modifica a `InfoLibreria`, `InfoEsercizio`, compositore, `motore_esercizi`,
`Impaginazione/` o alla logica di generazione: il contratto a valle è rimasto
identico. Le uniche modifiche all'interfaccia sono quelle di supporto elencate
sopra (elenco e validazione dei file `.vlib`).

### 3.3 Conversione della libreria

Il `.vlib` è prodotto da `tests/genera_vlib_somme_prodotti.py` in modo meccanico:

- gli import del codice originale diventano `DIPENDENZE` (moduli standard) e
  `METODI ESTERNI` (moduli di progetto) leggendo l'AST, non un elenco scritto a mano;
- ognuna delle 35 funzioni di primo livello diventa un `METODO` con il sorgente
  estratto con `ast.get_source_segment`, quindi verbatim;
- i sei `staticmethod` di `livellobase` forniscono gli argomenti di
  `crea_esercizio`; la firma della funzione determina le chiavi di `DATI`
  (`annidata`, `modalita`) e il codice dell'esercizio si limita a inoltrarli;
- la numerazione `esN` non è scritta nel file: il parser la deriva dall'ordine
  degli esercizi nello stesso livello.

Lo script rifiuta il codice se la classe contiene qualcosa che non sia un
semplice `return crea_esercizio(...)`, così nessuna logica può essere persa
silenziosamente.

---

## 4. Collaudo (Fase 4)

Comando:

```powershell
python tests/genera_vlib_somme_prodotti.py
python tests/collaudo_vlib_somme_prodotti.py --semi 300
```

Esito: **SUPERATO**, 10 sezioni.

| Sezione | Copertura | Esito |
|---|---|---|
| 1. Metadati | id, numero, livello, etichetta, materia, libreria, descrizione, nome dei 6 esercizi | identici |
| 2. Codice dei metodi | 35 metodi su 35, confronto AST **e testo verbatim** | identici |
| 3. Generatori | 6 esercizi × 300 semi = 1 800 confronti esatti di `[testo, soluzione, risultato]` | 0 differenze |
| 4. HTML | `motore_esercizi.genera_esercizi` con 4 semi, 3 esercizi per tipo | identico byte per byte |
| 5. Errori del parser | `FINE LIBRERIA` mancante, metodo duplicato, livello non valido, `genera` assente, metodo esterno inesistente | tutti rilevati |
| 6. Scoperta file | presenza unica del `.vlib`, precedenza sul `.json` omonimo, riferimenti conservati | corretto |
| 7. Pipeline reale | `CompositoreVerifiche` → `VerificaGenerata` → HTML per PDF, seed 2026 | identica |
| 8. PDF reportlab | testo estratto dal PDF generato dal fallback | identico |
| 8b. PDF browser | PDF stampato da Edge, testo normalizzato per path temporaneo e data | identico |
| 9. Servizi | `V2Services.ricarica_librerie` | libreria caricata una volta, 6 esercizi |
| 10. Rigenerazione | `.vlib` ricostruito dal JSON | identico carattere per carattere |

### 4.1 Verifica sull'intero catalogo

Confronto fra `verifichissimo_riordinato` e la copia di lavoro, caricando tutte
le librerie con `V2Services`:

- **18 librerie in entrambe**, stessi nomi, materie, livelli e numero di esercizi;
- **45 esercizi deterministici** confrontati su 5 semi: **0 differenze**;
- **13 esercizi non deterministici** in entrambi i progetti: sono gli stessi 13
  in originale e in copia, e cambiano anche fra due esecuzioni dello stesso
  progetto (usano un generatore casuale proprio, insensibile a `random.seed`).
  Non è una regressione introdotta dalla riorganizzazione: è documentato qui
  perché il confronto a semi fissi non può coprirli.
- `python verifichissimo.py --check` → 18 librerie, 0 avvisi.

---

## 5. Pulizia (Fase 5)

| Azione | Motivo |
|---|---|
| `somme_prodotti_interi.json` spostato in `tests/riferimenti/` | file assente nel progetto originale, variante storica non estensibile: creava una seconda libreria con lo stesso nome visibile |
| `somme_prodotti_interi_modello_estendibile.json` spostato in `tests/riferimenti/` | sostituito dal `.vlib` con lo stesso `stem`; conservato come riferimento di collaudo |

Dopo la pulizia il catalogo caricato coincide esattamente con quello originale:
18 librerie, nessuna in più, nessuna in meno. Nessun altro file è stato
rimosso: i test e la documentazione esistenti restano.

---

## 6. Ambiguità, limiti noti e scelte dichiarate

1. **`FINE CODICE` a colonna 0.** Il delimitatore è riconosciuto solo se la riga
   inizia esattamente con `FINE CODICE`. Nel codice Python delle librerie questa
   riga non può comparire (non sarebbe indentata correttamente), quindi il
   formato è non ambiguo per il codice reale; una stringa multilinea che
   contenesse quella riga a colonna 0 richiederebbe di indentarla.
2. **Commenti.** Fuori dai blocchi di codice solo le righe che iniziano con `#`
   sono commenti: non esistono commenti a fine riga, per non dover interpretare
   `#` dentro descrizioni o valori.
3. **Valori di `DATI`.** Sono literal Python; `true`/`false` minuscoli sono
   accettati. Un valore non interpretabile resta una stringa, scelta esplicita
   per non rifiutare testi come `totale` non quotati.
4. **Identità degli esercizi.** Nel file non c'è un ID: il nome è l'identità
   leggibile e `esN` è derivato. Se in futuro servisse un ID stabile basterebbe
   una nuova parola chiave, senza rompere i file esistenti.
5. **Metodi interni privati.** I nomi con `_` iniziale restano interni per
   convenzione: il parser non impedisce di richiamarli, perché il codice
   originale li usa ampiamente fra loro.
6. **Estensione futura.** Spostare un metodo interno in un modulo condiviso
   significa cancellarne il blocco e aggiungere una riga in `METODI ESTERNI`:
   nessun esercizio cambia.
7. **Librerie JSON.** Restano supportate e non sono state toccate nei contenuti;
   solo il caricatore è stato rifattorizzato per condividere le regole di
   sicurezza, con il collaudo dell'intero catalogo a dimostrarlo.

---

## 7. Come rifare la verifica

```powershell
# 1. il .vlib corrisponde al JSON di riferimento
python tests/genera_vlib_somme_prodotti.py

# 2. equivalenza completa (metadati, codice, 300 semi, HTML, PDF, servizi)
python tests/collaudo_vlib_somme_prodotti.py --semi 300

# 3. avvio applicazione
python verifichissimo.py --check
python verifichissimo.py
```

