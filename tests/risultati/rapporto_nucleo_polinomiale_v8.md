# Rapporto tecnico — nucleo polinomiale V8 e affidabilità del collaudo famiglia 8

Data: 2026-11-29  
Incarico: applicare `C:\Users\ghiso\OneDrive\Documents\verifichissimo\istruzioni.txt` **solo a `verifichissimo_v8`**.  
Interprete: `verifichissimo_v8\.venv\Scripts\python.exe`; directory di lavoro: `verifichissimo_v8`.  
Backup preventivo del primo intervento: `Configurazione\Backup\nucleo_polinomiale_20261129` (`polynomial.py`, `collaudo_v8_famiglie.py`, `verifica_mcm_v8.py`).  
Backup preventivo del secondo intervento conclusivo: `Configurazione\Backup\nucleo_polinomiale_20261129b` (`Frazioni\polynomial.py`, `tests\verifica_nucleo_polinomiale_v8.py`, `tests\risultati\rapporto_nucleo_polinomiale_v8.md`, `tests\risultati\rapporto_finale_v8.md`, `tests\risultati\verifica_finale_sessione.log`). Il test `tests\verifica_somma_quattro_v8.py` non aveva una versione precedente.

Non sono state modificate V7, V6 o altre versioni. Non sono stati riscritti il risolutore delle equazioni frazionarie, lo studio dei segni, la rappresentazione grafica, la GUI, il paginatore o il generatore di esercizi. L'unico intervento fuori dal nucleo polinomiale è il minimo necessario a far funzionare davvero il collaudo della famiglia 8: `somma_frazioni` e la costruzione degli addendi in `collaudo_v8_famiglie.py`.

---

## 1. Convenzione matematica adottata e documentata

Il programma usa una forma normalizzata, non una forma unica a meno di unità:

- contenuto razionale positivo;
- fattori polinomiali monici;
- coefficiente direttivo positivo;
- le unità moltiplicative non comuni restano fuori da MCD e MCM.

Esempio documentato nel codice: `mcd(2x+3, 3x+2) = 1`, benché i fattori monici siano `x+3/2` e `x+2/3`; i coefficienti esterni `2` e `3` non generano un fattore comune. L'identità `MCD(P,Q)·MCM(P,Q) ~ P·Q` è quindi verificata **a meno di un'unità razionale**, non coefficiente per coefficiente.

Convenzione esplicita per il polinomio nullo:

| Espressione | Valore |
|---|---|
| `MCD(0,p)` | `p`, nella normalizzazione del programma |
| `MCD(p,0)` | `p`, nella normalizzazione del programma |
| `MCD(0,0)` | `0` |
| `MCM(0,p)` | `0` |
| `MCM(p,0)` | `0` |
| `MCM(0,0)` | `0` |

---

## 2. Difetti riprodotti prima della correzione

Fonte: script diagnostico `C:\Users\ghiso\AppData\Local\Temp\opencode\diagnostico_nucleo_v8.py`, eseguito prima di qualsiasi modifica.

| # | Stato iniziale | Input | Ottenuto prima | Atteso | Esito |
|---|---|---|---|---|---|
| 1 | **Presente** | `scomponi(2x+3)` | coefficiente `1`, fattori `[(x+3/2,1)]`, ricostruzione `x+3/2` | coefficiente `2`, stessa scomposizione, ricostruzione `2x+3` | riprodotto |
| 2 | **Già corretto** | `MCD(2x+3,3x+2)` | `1` | `1` | nessuna modifica necessaria |
| 3 | **Presente** | `MCM(2x+3,3x+2)` | `x²+13/6x+1` | `6x²+13x+6` | riprodotto; era comunque un multiplo comune, ma non il MCM nella convenzione |
| 4 | **Presente** | `fattori((x²+1)²)` | `[(x^4+2x²+1,1)]` | `[(x²+1,2)]` | riprodotto |
| 5 | **Conseguente** | `MCD((x²+1)²,x²+1)` | `1` | `x²+1` | riprodotto |
| 6 | **Conseguente** | `MCM((x²+1)²,x²+1)` | grado `6` | grado `4`, `(x²+1)²` | riprodotto |
| 7 | **Presente** | `mcd(0,p)`, `mcd(p,0)`, `mcd(0,0)`, `mcm(0,p)`, `mcm(p,0)`, `mcm(0,0)`, `parte_primitiva(0)` | `ZeroDivisionError Fraction(1,0)` in tutti i casi | valori della tabella §1 | riprodotto |
| 8 | **Presente ma latente** | radice di `10000000000000000200000000000000001` | `int(n**0.5)=100000000000000000` | `isqrt(n)=100000000000000001` | riprodotto; il caso `10**18+2` non bastava a far emergere l'errore |
| 9 | **Parzialmente presente** | famiglia 8 con `somma_frazioni` patchata | metodo reale chiamato una volta, ma risultato esposto costruito indipendentemente | il test deve esporre e verificare il risultato reale | riprodotto |
| 10 | **Emerso dopo la correzione del punto 9** | somma di 4 frazioni con denominatori `9x+36`, `(x+4)²`, `x-4`, `x-2` e segni `+,+,-,+` | il metodo divideva per il coefficiente di ogni denominatore senza moltiplicare per il MCM dei coefficienti, e il segno `-` non era applicato agli addendi | risultato equivalente al riferimento esatto | riprodotto e corretto |

Il punto 10 è stato catturato con parametri esatti:

- addendi: `(3x-2)/(9x+36)`, `(4x-9)/((x+4)(x+4))`, `-(8x-1)/(x-4)`, `(-9x-2)/(x-2)`;
- riferimento indipendente: numeratore `-150x^5-1337x^4-2011x^3+12426x²+34864x+608`, denominatore `9x^5+54x^4-144x^3-1152x²+4608`, equivalente a `(-150x^4-737x^3+937x²+8678x+152)/(9(x+4)²(x-4)(x-2))`;
- valore realmente restituito da `somma_frazioni` prima del secondo intervento: numeratore `152+8678x+937x²-737x³-150x⁴`, denominatore `1152-288x-216x²+18x³+9x⁴ = 9(x+4)²(x-4)(x-2)`;
- valore erroneamente attribuito al metodo nel rapporto precedente: `(-150x^4+109x^3+829x²+4070x+152)/(9(x+4)²(x-4)(x-2))`, che in `x=1` dà `334/45`; non è l'output reale del metodo;
- prodotto incrociato esatto tra valore reale e riferimento: uguale; in `x=1` metodo e riferimento danno entrambi `592/45`;
- nel secondo intervento il metodo `somma_frazioni` non è stato modificato: la discrepanza era una trascrizione errata nel rapporto, non un errore dell'algoritmo. È stata aggiunta una verifica permanente indipendente.

## 3. Problemi già corretti o non modificati

| Elemento | Stato | Motivo |
|---|---|---|
| `MCD(2x+3,3x+2)=1` | già corretto | il contenuto razionale e i fattori monici diversi non producevano fattore comune; il test lo conserva |
| `mcm_strutturato` su `6x-12` e `4x+12` | già corretto | coefficiente `12`, radici `2` e `-3`; suite `verifica_mcm_v8.py` ancora OK |
| divisibilità e molteplicità nei casi lineari semplici | già corretti | verificati prima e dopo; ora coperti anche dal nuovo test |
| `metodi._divisori_interi` | già corretto | usa già `math.isqrt`; non modificato |
| risolutore frazionario, studio segni, grafica, GUI, paginatore, renderer, generatore ricorsivo | non modificati | nessun difetto attinente a questo incarico |
| ispezione visiva delle immagini | non verificabile nel modello | le schermate restano misurate strumentalmente, non «guardate» |

---

## 4. File modificati e metodi corretti

| File | Metodo / sezione | Correzione e motivo |
|---|---|---|
| `Frazioni\polynomial.py` | import | `isqrt` al posto di `n ** 0.5`; `itertools.product` per la fattorizzazione generica |
| `Frazioni\polynomial.py` | `parte_primitiva` | il polinomio nullo resta nullo invece di dividere per contenuto `0` |
| `Frazioni\polynomial.py` | `Polinomio.fattori`, nuove funzioni `_fattori_monici`, `_decomposizione_senza_quadrati`, `_fattori_irriducibili_senza_radici`, `_interpola`, `_intero_primitivo` | scomposizione esatta in fattori monici irriducibili con molteplicità.La decomposizione senza quadrati usa derivata e MCD polinomiale; i fattori senza radici razionali sono separati con metodo di Kronecker intero, senza specializzazioni su `x²+1` |
| `Frazioni\polynomial.py` | `_divisori` | limitatezza esatta con `isqrt`, conservando la convenzione `_divisori(0)=[1]` |
| `Frazioni\polynomial.py` | `scomponi` | coefficiente esterno = `contenuto · coefficiente direttivo della parte primitiva`; la ricostruzione ora è sempre il polinomio originario |
| `Frazioni\polynomial.py` | `mcd`, `mcm`, `mcm_strutturato` | Primo intervento: gestione esplicita degli zeri e coefficiente esterno preso da `scomponi().coefficiente`. Secondo intervento: `mcd` usa l'algoritmo di Euclide su razionali esatti e il MCD dei coefficienti direttivi; `mcm` usa `MCD·(P/MCD)·(Q/MCD)` con divisioni esatte; `mcm_strutturato` resta solo presentazione e non determina più il valore |
| `Frazioni\polynomial.py` | `Polinomio.fattori`, `scomponi`, `_fattori_irriducibili_senza_radici`, `Scomposizione.completa`, `McmStrutturato.completa` | Stato privato `_FATTORIZZAZIONE_INCOMPLETA`; il residuo oltre il limite di Kronecker non viene più dichiarato irriducibile senza dimostrazione; campi `completa` con valore predefinito `True` per non rompere le interfacce |
| `metodi\metodi.py` | `_mcm_frazione`, `somma_frazioni` | il denominatore comune include il MCM dei coefficienti scalari dei denominatori; ogni numeratore è moltiplicato per `MCM_coeff/coeff_den`; fattori e condizioni di esistenza restano invariati |
| `metodi\collaudo_v8_famiglie.py` | `_somma_attesa`, `_risultato_da_metodo`, `_verifica_somma_reale`, `_costruisci_frazioni` | il riferimento indipendente non costruisce più il risultato esposto; i segni dell'espressione sono applicati agli addendi reali; il risultato mostrato è quello restituito da `somma_frazioni`; un risultato errato solleva `AssertionError` |
| `tests\verifica_nucleo_polinomiale_v8.py` | **nuovo nel primo intervento, esteso nel secondo** | Ora 79 controlli indipendenti: i 54 storici più 18 su MCD/MCM con `Polinomio.fattori()` reso indisponibile e 7 sulla simulazione del limite di Kronecker, inclusi divisibilità, identità `MCD·MCM ~ P·Q`, costanti, segni e polinomi nulli |
| `tests\verifica_somma_quattro_v8.py` | **nuovo nel secondo intervento** | 20 controlli con riferimento costruito solo con `Fraction` locali: identità esatta per prodotto incrociato, quattro addendi, segno del terzo, quarto numeratore negativo, coefficiente `9`, condizioni di esistenza, risultato reale esposto dal collaudo e errore iniettato rilevato |

Artefatti rigenerati: `tests\risultati\verifica_nucleo_polinomiale_v8.{json,html}`, `tests\risultati\verifica_somma_quattro_v8.json`, `Output\test_nucleo_polinomiale_v8.html`, tre HTML canonici con seed `20261128`/quantità `20`, `tests\risultati\verifica_finale_indipendente.json`, `tests\risultati\verifica_finale_sessione.log`, `Output_unificato_v8.pdf`.

---

## 5. Casi obbligatori di regressione — input, atteso, ottenuto

I valori seguenti sono quelli registrati in `tests\risultati\verifica_nucleo_polinomiale_v8.json`; i coefficienti sono in ordine crescente di grado.

| Caso | Input | Atteso | Ottenuto | Esito |
|---|---|---|---|---|
| Fattori lineari non monici | `P=2x+3`, `Q=3x+2` | `MCD=1`, `MCM=6x²+13x+6` | `MCD=1`, `MCM=6x²+13x+6` | OK |
| Coefficienti interi differenti | `P=2x+3`, `Q=4x+6` | `MCD=2x+3`, `MCM=4x+6` | uguale | OK |
| Quadratico irriducibile ripetuto | `P=(x²+2)²`, `Q=x²+2` | `fattori(P)=[(x²+2,2)]`, `MCD=x²+2`, `MCM=(x²+2)²` | uguale | OK |
| Più irriducibili, molteplicità diverse | `P=(x²+2)²(x²+3)`, `Q=(x²+2)(x²+3)²` | `MCD=x^4+5x²+6`, `MCM=x^8+10x^6+37x^4+60x²+36` | uguale | OK |
| Irriducibile di grado 4 | `P=x^4+1`, `Q=x²+2` | `MCD=1`, `MCM=(x^4+1)(x²+2)=x^6+2x^4+x²+2` | `MCD=1`, `MCM=x^6+2x^4+x²+2` | OK |
| Fattori comuni e non comuni | `P=6(x+2)(x-1)=6x²+6x-12`, `Q=4(x-3)(x-1)=4x²-16x+12` | `MCD=2x-2`, `MCM=12x³-24x²-60x+72` | uguale | OK |
| Polinomi costanti | `P=6`, `Q=9` | `MCD=3`, `MCM=18` | uguale | OK |
| Segno negativo | `P=-(2x+3)`, `Q=2x+3` | `MCD=2x+3`, `MCM=2x+3` | uguale | OK |
| `mcd(0,p)` | `0`, `3x+2` | `3x+2` | `3x+2` | OK |
| `mcd(p,0)` | `3x+2`, `0` | `3x+2` | `3x+2` | OK |
| `mcd(0,0)` | `0`, `0` | `0` | `0` | OK |
| `mcm(0,p)` | `0`, `3x+2` | `0` | `0` | OK |
| `mcm(p,0)` | `3x+2`, `0` | `0` | `0` | OK |
| `mcm(0,0)` | `0`, `0` | `0` | `0` | OK |
| Divisori di zero e uno | `0`, `1` | `[1]`, `[1]` | uguale | OK |
| Quadrato perfetto e vicini | `36`, `35`, `37` | `[1,2,3,4,6,9,12,18,36]`, `[1,5,7,35]`, `[1,37]` | uguale | OK |
| Primo grande | `1000003` | `[1,1000003]` | uguale | OK |
| Quadrato oltre precisione float | `10000000000000000200000000000000001` | `isqrt=100000000000000001`; float dà `100000000000000000` | uguale | OK |
| MCM strutturato | `6x-12`, `4x+12` | coefficiente `12`, fattori `(x-2,1)`, `(x+3,1)` | uguale | OK |
| Ricostruzione con `moltiplicatore_per(6x-12)` | fattore mancante `x+3`, coefficiente `2` | MCM `12(x-2)(x+3)=12x²+12x-72` | uguale | OK |
| Punto 8, errore iniettato | `somma_frazioni` sostituita da valore nullo | `AssertionError` sollevata da `_costruisci_frazioni` | sollevata | OK |
| Punto 8, risultato reale | due frazioni lineari | testo esposto uguale a `_risultato_da_metodo(risultato_reale)` | uguale | OK |
| `somma_frazioni`, coefficienti non unitari | `(3x-2)/(9x+36) + (4x-9)/(x-2)` | numeratore `39x²+55x-320`, denominatore `9x²+18x-72` | numeratore `(-320,55,39)`, denominatore `(-72,18,9)` | OK |
| Somma di quattro frazioni — identità esatta | quattro addendi della famiglia 8 | prodotto incrociato `n_metodo·d_rif = n_rif·d_metodo` | `True` | OK |
| Somma di quattro frazioni — forma ridotta | riferimento diviso per `(x+4)` | numeratore `152+8678x+937x²-737x³-150x⁴`; denominatore `1152-288x-216x²+18x³+9x⁴` | uguale al metodo reale | OK |
| Somma di quattro frazioni — `x=1` | metodo e riferimento | `592/45` | `592/45`; il vecchio valore `334/45` è respinto | OK |
| MCD/MCM senza fattorizzazione | `Polinomio.fattori()` solleva `AssertionError`; `P=3(x⁴+1)(x+1)(x+2)`, `Q=2(x⁴+1)(x+1)(x+3)` | MCD `(x⁴+1)(x+1)`, MCM `6(x⁴+1)(x+1)(x+2)(x+3)` | uguali; divisibilità e identità a meno di unità `True` | OK |
| Limite di Kronecker simulato | `_fattori_irriducibili_senza_radici` segnala incompletezza | `scomponi().completa=False`, `mcm_strutturato().completa=False`, MCD/MCM euclidei corretti | uguali | OK |

Per ogni caso polinomiale il test verifica inoltre:

- `MCD | P` e `MCD | Q`;
- `P | MCM` e `Q | MCM`;
- `MCD·MCM` proporzionale a `P·Q`;
- ricostruzione esatta di `P` da `scomponi(P)`.

---

## 6. Test eseguiti e risultati reali

| Comando / suite | Risultato |
|---|---|
| `tests\verifica_somma_quattro_v8.py` | **OK**, 20 controlli, 0 errori |
| `tests\verifica_nucleo_polinomiale_v8.py` | **OK**, 79 controlli, 0 errori |
| `tests\verifica_mcm_v8.py` | **OK**, 12 casi, HTML e PDF generati |
| `tests\verifica_regressioni_istruzioni.py` | **OK**, 113 controlli |
| `tests\verifica_correzioni_v8.py` | **OK** |
| `tests\verifica_metodi_pubblici_v8.py` | **OK**, 54 richieste pubbliche |
| `tests\verifica_classificazione_v8.py` | **OK**, 83 casi |
| `tests\verifica_studio_segni_v8.py` | **OK**, 18 casi, 619 controlli |
| `tests\verifica_anteprima_v8.py` | **OK**, 71 controlli |
| `tests\verifica_famiglie_v8.py` | **OK**, 1000 esercizi, 0 errori |
| `tests\colaudo_famiglie_v8.py` | **OK**, 1000 casi reali, 7331 blocchi MathML, 720 SVG |
| `tests\colaudo_generatore_v8.py` | **OK**, 30000 generazioni, 0 errori (10,0 s) |
| `tests\colaudo_completo_v8.py` | **OK**, librerie separate, `NOTAZIONE_V8: OK` su 13 documenti. Prima esecuzione del secondo intervento fallita solo per 13 asterischi nel nuovo HTML di prova: rimossa la generazione di quell'HTML (il JSON conserva i dettagli), rieseguita con esito OK |
| `python -m unittest discover -s editor_grafico_parametrico\tests` | **OK**, 14 test, 0 fallimenti |
| `tests\esegui_testa_libreria_v8.py` × 3 | **OK**, seed `20261128`, quantità 20 |
| `tests\verifica_indipendente_v8.py` | **OK**, 1160 casi, 0 errori, 0 problemi di documento |
| `tests\unifica_pdf_v8.py` | **OK**, 1520 pagine, 3 segnalibri, 10.349.670 byte |

Non eseguiti in questa sessione: avvio della GUI con gestore finestre reale (la suite anteprima usa Qt `offscreen`) e ispezione visiva umana delle schermate PDF/HTML.

---

## 7. Problemi residui / aperture

1. **Fattorizzazione Kronecker con limite (computazionale, non matematico).** `_fattori_irriducibili_senza_radici` interrompe la ricerca oltre 200.000 combinazioni e conserva il residuo come prodotto esatto, ma ora segnala `_FATTORIZZAZIONE_INCOMPLETA`; `scomponi().completa` e `mcm_strutturato().completa` valgono `False` e il residuo non viene più presentato come irriducibile dimostrato. MCD e MCM restano corretti perché non usano la fattorizzazione.
2. **Convenzione delle unità.** `MCD`/`MCM` non conservano le unità moltiplicative non comuni: è la normalizzazione storica del programma, documentata nel codice e verificata come equivalenza a meno di unità.
3. **Tipografia PDF.** Restano etichette SVG sotto 7 pt dopo la stampa e testo dei diagrammi non selezionabile nel PDF; non sono difetti del nucleo polinomiale.
4. **HTML canonico sovrascritto da `colaudo_completo_v8.py`.** Questa suite rigenera l'HTML matematico con quantità 10; i tre HTML canonici e il PDF unito sono stati perciò rigenerati dopo la suite, nell'ordine corretto.
5. **Nessun repository git.** Tutte le modifiche sono uncommitted. Il backup preventivo del secondo intervento contiene esattamente i cinque file preesistenti modificati; `tests\verifica_somma_quattro_v8.py` è un file nuovo e non aveva una versione da copiare.
6. **Presentazione del MCM incompleto.** Quando la fattorizzazione è incompleta e la struttura dei fattori non coincide con il MCM euclideo, `mcm_strutturato()` conserva il polinomio corretto come unico residuo e segnala `completa=False`: la presentazione è meno scomposta, ma il valore restituito resta giusto.

---

## 8. Conclusione

I difetti richiesti dal nuovo `istruzioni.txt` sono stati riprodotti, corretti con interventi mirati e coperti da test indipendenti permanenti. Nel secondo intervento la discrepanza della somma di quattro frazioni è stata risolta come errore di trascrizione del vecchio rapporto: il metodo reale era già corretto ed è ora verificato da identità polinomiale esatta. MCD e MCM non dipendono più dalla fattorizzazione completa: Euclide esatto per il MCD, divisioni esatte per il MCM, incompletezza segnalata esplicitamente. Il collaudo della famiglia 8 verifica il valore restituito da `somma_frazioni`: un risultato deliberatamente errato viene rilevato come fallimento. Tutte le suite V8 eseguite dopo le modifiche sono passate; il verificatore indipendente conferma 1160 esercizi senza errori.

---

## 9. Rapporto conclusivo del secondo intervento — sei sezioni obbligatorie

Interprete: `C:\Users\ghiso\OneDrive\Documents\verifichissimo\verifichissimo_v8\.venv\Scripts\python.exe`.  
Directory di lavoro: `C:\Users\ghiso\OneDrive\Documents\verifichissimo\verifichissimo_v8`.

### 9.1 Discrepanza nella somma delle quattro frazioni

- **Valore realmente restituito prima dell'eventuale correzione.** Eseguendo il metodo reale senza sostituzioni, `somma_frazioni` ha restituito, in forma ridotta, numeratore `152+8678x+937x²-737x³-150x⁴` e denominatore `1152-288x-216x²+18x³+9x⁴ = 9(x+4)²(x-4)(x-2)`. Il vecchio rapporto attribuiva al metodo `(-150x⁴+109x³+829x²+4070x+152)/(9(x+4)²(x-4)(x-2))`.
- **Causa effettiva.** Trascrizione errata dei coefficienti nel rapporto precedente, non difetto dell'algoritmo: il riferimento storico e l'output reale sono equivalenti, mentre il valore trascritto non lo è.
- **Valore restituito dopo la correzione.** Nessuna correzione al codice di `somma_frazioni` è stata necessaria in questo intervento; il valore resta quello sopra riportato. La correzione ha riguardato la documentazione e l'aggiunta di un test permanente.
- **Confronto esatto.** Riferimento indipendente: numeratore `-150x⁵-1337x⁴-2011x³+12426x²+34864x+608`, denominatore `9x⁵+54x⁴-144x³-1152x²+4608`. Il prodotto incrociato `n_metodo·d_rif` è uguale a `n_rif·d_metodo` con coefficienti `Fraction` esatti.
- **Risultato in `x=1`.** Metodo `592/45`, riferimento `592/45`; il vecchio valore `334/45` è esplicitamente respinto dal test.
- **Copertura aggiuntiva.** Quattro addendi tutti utilizzati, terzo addendo negativo applicato, quarto numeratore negativo, coefficiente `9` conservato, condizioni di esistenza `{-4, 4, 2}`, risultato esposto dal collaudo uguale a quello restituito dal metodo, errore iniettato rilevato. Test: `OK (20 controlli, 0 errori)`.

### 9.2 Indipendenza di MCD e MCM

- **Algoritmo utilizzato.** `mcd(a,b)` gestisce gli zeri, calcola `g = MCD(ca,cb)` sui coefficienti direttivi razionali esatti, ottiene il divisore monico con `_mcd_polinomico(a,b)` (Euclide esatto) e restituisce `g·divisore_monico.principale`. `mcm` itera su `_mcm_due(a,b) = d·(a/d)·(b/d)` con `d = mcd(a,b)` e divisioni polinomiali esatte; non chiama `fattori()` né `scomponi()`.
- **Normalizzazione mantenuta.** Contenuto razionale positivo, fattori monici, coefficiente direttivo positivo, unità non comuni escluse. Il MCD dei coefficienti direttivi conserva casi come `MCD(2x+3,4x+6)=2x+3`; non tutti i MCD diventano monici.
- **Valori preservati.** `MCD(2x+3,3x+2)=1`; `MCM(2x+3,3x+2)=6x²+13x+6`; `MCD(2x+3,4x+6)=2x+3`; `MCM(2x+3,4x+6)=4x+6`; `MCD(6(x+2)(x-1),4(x-3)(x-1))=2x-2`; `MCM(...)=12x³-24x²-60x+72`; convenzioni sui polinomi nulli invariate.
- **Test senza fattorizzazione.** `verifica_indipendenza_fattorizzazione()` sostituisce `Polinomio.fattori` con una funzione che solleva `AssertionError`, poi verifica MCD, MCM, divisibilità esatta e `MCD·MCM ~ P·Q` per: fattore comune `x⁴+1`, irriducibili quadratici ripetuti, costanti, segno negativo e tutti i casi con zero. Nessuna chiamata alla fattorizzazione è possibile durante questi controlli.
- **Limite di Kronecker.** `verifica_limite_kronecker()` simula il superamento del limite: `scomponi().completa=False`, ricostruzione esatta del prodotto, MCD/MCM euclidei corretti, `mcm_strutturato().completa=False` e `a_polinomio()` coerente con il MCM esatto. Il flag privato viene azzerato dopo il test controllato.

### 9.3 File modificati

| Percorso | Modifica |
|---|---|
| `verifichissimo_v8\Frazioni\polynomial.py` | Flag privato di incompletezza, `_coefficiente_direttivo`, MCD euclideo, MCM per divisioni esatte, campi `completa`, coerenza di `mcm_strutturato` |
| `verifichissimo_v8\tests\verifica_nucleo_polinomiale_v8.py` | Import del modulo `Frazioni.polynomial`, due nuove funzioni di verifica e relative chiamate: 54 → 79 controlli |
| `verifichissimo_v8\tests\verifica_somma_quattro_v8.py` | **File aggiunto**: 20 controlli indipendenti sulla somma di quattro frazioni |
| `verifichissimo_v8\tests\risultati\rapporto_nucleo_polinomiale_v8.md` | Correzione della trascrizione storica e documentazione del secondo intervento |
| `verifichissimo_v8\tests\risultati\rapporto_finale_v8.md` | Aggiunta della sezione conclusiva con le sei sezioni obbligatorie |
| `verifichissimo_v8\tests\risultati\verifica_finale_sessione.log` | Aggiunta del resoconto del secondo intervento |

Artefatti rigenerati: `tests\risultati\verifica_nucleo_polinomiale_v8.json`, `tests\risultati\verifica_somma_quattro_v8.json`, tre HTML canonici seed `20261128`/quantità `20`, `tests\risultati\verifica_finale_indipendente.json`, `Output_unificato_v8.pdf`. Non sono stati modificati `metodi\metodi.py`, `metodi\collaudo_v8_famiglie.py`, risolutore, studio segni, grafica, GUI, paginatore, renderer o generatore ricorsivo in questo secondo intervento.

### 9.4 Test eseguiti

Tutti i comandi sono stati eseguiti da `verifichissimo_v8` con `.venv\Scripts\python.exe -B`.

| Comando | Esito |
|---|---|
| `tests\verifica_somma_quattro_v8.py` | OK, 20 controlli, 0 errori |
| `tests\verifica_nucleo_polinomiale_v8.py` | OK, 79 controlli, 0 errori |
| `tests\verifica_mcm_v8.py` | OK, 12 casi, HTML e PDF |
| `tests\verifica_regressioni_istruzioni.py` | OK, 113 controlli |
| `tests\verifica_correzioni_v8.py` | OK |
| `tests\verifica_metodi_pubblici_v8.py` | OK, 54 richieste pubbliche |
| `tests\verifica_classificazione_v8.py` | OK, 83 casi |
| `tests\verifica_studio_segni_v8.py` | OK, 18 casi, 619 controlli |
| `tests\verifica_anteprima_v8.py` | OK, 71 controlli |
| `tests\verifica_famiglie_v8.py` | OK, 1000 esercizi |
| `tests\colaudo_famiglie_v8.py` | OK, 1000 casi, 7331 blocchi MathML, 720 SVG |
| `tests\colaudo_generatore_v8.py` | OK, 30000 generazioni, 0 errori, 10,0 s |
| `tests\colaudo_completo_v8.py` | OK, librerie separate, `NOTAZIONE_V8: OK` su 13 documenti |
| `-m unittest discover -s editor_grafico_parametrico\tests` | OK, 14 test, 0 fallimenti |
| `tests\esegui_testa_libreria_v8.py` × 3 | OK, seed `20261128`, quantità 20 |
| `tests\unifica_pdf_v8.py` | OK, 1520 pagine, 3 segnalibri, 10.349.670 byte |
| `tests\verifica_indipendente_v8.py` | OK, 1160 casi, 0 errori, 0 problemi di documento |

Il primo `colaudo_completo_v8.py` del secondo intervento era fallito per 13 asterischi visibili nel nuovo HTML di prova generato dal test della somma: rimossa la produzione di quell'HTML (i dettagli restano nel JSON), la suite è stata rieseguita con esito OK. Non eseguiti: avvio della GUI con gestore finestre reale e ispezione visiva umana dei PDF/HTML, per assenza di sessione grafica e perché fuori dal perimetro; nessun test di V7/V6, escluso dall'incarico.

### 9.5 Problemi residui

- **Matematici:** nessuno rilevato nei due problemi richiesti; identità esatta della somma e correttezza MCD/MCM senza fattorizzazione sono verificate.
- **Computazionale:** il limite di 200.000 combinazioni di Kronecker resta, ma ora è segnalato e non compromette MCD/MCM.
- **Presentazione:** con fattorizzazione incompleta `mcm_strutturato()` può mostrare un unico residuo invece dei fattori; il valore del MCM resta corretto.
- **Grafico/tipografico:** etichette SVG sotto 7 pt e testo dei diagrammi non selezionabile nel PDF, preesistenti e fuori dal perimetro.
- **Processo:** nessun repository git; modifiche uncommitted; backup limitato ai file effettivamente modificati.

### 9.6 Backup

Percorso esatto della copia preventiva creata prima delle modifiche del secondo intervento:

`C:\Users\ghiso\OneDrive\Documents\verifichissimo\verifichissimo_v8\Configurazione\Backup\nucleo_polinomiale_20261129b`

Contenuto: `Frazioni\polynomial.py`; `tests\verifica_nucleo_polinomiale_v8.py`; `tests\risultati\rapporto_nucleo_polinomiale_v8.md`; `tests\risultati\rapporto_finale_v8.md`; `tests\risultati\verifica_finale_sessione.log`.
