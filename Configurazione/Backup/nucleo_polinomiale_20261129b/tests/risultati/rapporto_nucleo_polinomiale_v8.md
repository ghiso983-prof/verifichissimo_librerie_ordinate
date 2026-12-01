# Rapporto tecnico — nucleo polinomiale V8 e affidabilità del collaudo famiglia 8

Data: 2026-11-29  
Incarico: applicare `C:\Users\ghiso\OneDrive\Documents\verifichissimo\istruzioni.txt` **solo a `verifichissimo_v8`**.  
Interprete: `verifichissimo_v8\.venv\Scripts\python.exe`; directory di lavoro: `verifichissimo_v8`.  
Backup preventivo: `Configurazione\Backup\nucleo_polinomiale_20261129` (`polynomial.py`, `collaudo_v8_famiglie.py`, `verifica_mcm_v8.py`).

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
- riferimento indipendente: numeratore `-150x^5-1337x^4-2011x^3+12426x²+34864x+608`, denominatore `9x^5+54x^4-144x^3-1152x²+4608`;
- ottenuto prima: numeratore `-6/9x^4+79461/6561x^3+...`, denominatore `x^4+2x^3-24x²-32x+128`;
- ottenuto dopo: numeratore `-150x^4+109x^3+829x²+4070x+152` su denominatori `9`, `x+4`, `x+4`, `x-4`, `x-2`, equivalente al riferimento (verificato per x = 0, 1, 5, 10).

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
| `Frazioni\polynomial.py` | `mcd`, `mcm_strutturato`, `mcm` | gestione esplicita degli zeri; coefficienti presi da `scomponi().coefficiente`, non dal solo contenuto; molteplicità massime/minime sui fattori irriducibili |
| `metodi\metodi.py` | `_mcm_frazione`, `somma_frazioni` | il denominatore comune include il MCM dei coefficienti scalari dei denominatori; ogni numeratore è moltiplicato per `MCM_coeff/coeff_den`; fattori e condizioni di esistenza restano invariati |
| `metodi\collaudo_v8_famiglie.py` | `_somma_attesa`, `_risultato_da_metodo`, `_verifica_somma_reale`, `_costruisci_frazioni` | il riferimento indipendente non costruisce più il risultato esposto; i segni dell'espressione sono applicati agli addendi reali; il risultato mostrato è quello restituito da `somma_frazioni`; un risultato errato solleva `AssertionError` |
| `tests\verifica_nucleo_polinomiale_v8.py` | **nuovo** | 54 controlli indipendenti su coefficienti, MCD/MCM, molteplicità, irriducibili, zeri, costanti, segni, divisori esatti, MCM strutturato, denominatori non monici in `somma_frazioni` e affidabilità del punto 8 |

Artefatti rigenerati: `tests\risultati\verifica_nucleo_polinomiale_v8.{json,html}`, `Output\test_nucleo_polinomiale_v8.html`, tre HTML canonici con seed `20261128`/quantità `20`, `tests\risultati\verifica_finale_indipendente.json`, `tests\risultati\verifica_finale_sessione.log`, `Output_unificato_v8.pdf`.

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

Per ogni caso polinomiale il test verifica inoltre:

- `MCD | P` e `MCD | Q`;
- `P | MCM` e `Q | MCM`;
- `MCD·MCM` proporzionale a `P·Q`;
- ricostruzione esatta di `P` da `scomponi(P)`.

---

## 6. Test eseguiti e risultati reali

| Comando / suite | Risultato |
|---|---|
| `tests\verifica_nucleo_polinomiale_v8.py` | **OK**, 54 controlli, 0 errori |
| `tests\verifica_mcm_v8.py` | **OK**, 12 casi, HTML e PDF generati |
| `tests\verifica_regressioni_istruzioni.py` | **OK**, 113 controlli |
| `tests\verifica_correzioni_v8.py` | **OK** |
| `tests\verifica_metodi_pubblici_v8.py` | **OK**, 54 richieste pubbliche |
| `tests\verifica_classificazione_v8.py` | **OK**, 83 casi |
| `tests\verifica_studio_segni_v8.py` | **OK**, 18 casi, 619 controlli |
| `tests\verifica_anteprima_v8.py` | **OK**, 71 controlli |
| `tests\verifica_famiglie_v8.py` | **OK**, 1000 esercizi, 0 errori |
| `tests\colaudo_famiglie_v8.py` | **OK**, 1000 casi reali, 7331 blocchi MathML, 720 SVG |
| `tests\colaudo_generatore_v8.py` | **OK**, 30000 generazioni, 0 errori (8,02 s) |
| `tests\colaudo_completo_v8.py` | **OK**, librerie separate, `NOTAZIONE_V8: OK` su 13 documenti |
| `python -m unittest discover -s editor_grafico_parametrico\tests` | **OK**, 14 test, 0 fallimenti |
| `tests\esegui_testa_libreria_v8.py` × 3 | **OK**, seed `20261128`, quantità 20 |
| `tests\verifica_indipendente_v8.py` | **OK**, 1160 casi, 0 errori, 0 problemi di documento |
| `tests\unifica_pdf_v8.py` | **OK**, 1520 pagine, 3 segnalibri, 10.349.670 byte |

Non eseguiti in questa sessione: avvio della GUI con gestore finestre reale (la suite anteprima usa Qt `offscreen`) e ispezione visiva umana delle schermate PDF/HTML.

---

## 7. Problemi residui / aperture

1. **Fattorizzazione Kronecker con limite.** `_fattori_irriducibili_senza_radici` interrompe la ricerca oltre 200.000 combinazioni e lascia il polinomio come fattore unico. La scomposizione resta corretta come prodotto, ma può non essere completa in casi molto grandi; non esiste specializzazione per `x²+1`.
2. **Convenzione delle unità.** `MCD`/`MCM` non conservano le unità moltiplicative non comuni: è la normalizzazione storica del programma, documentata nel codice e verificata come equivalenza a meno di unità.
3. **Tipografia PDF.** Restano etichette SVG sotto 7 pt dopo la stampa e testo dei diagrammi non selezionabile nel PDF; non sono difetti del nucleo polinomiale.
4. **HTML canonico sovrascritto da `colaudo_completo_v8.py`.** Questa suite rigenera l'HTML matematico con quantità 10; i tre HTML canonici e il PDF unito sono stati perciò rigenerati dopo la suite, nell'ordine corretto.
5. **Nessun repository git.** Tutte le modifiche sono uncommitted; il backup preventivo è parziale e non contiene tutti i file del progetto.

---

## 8. Conclusione

I difetti richiesti dal nuovo `istruzioni.txt` sono stati riprodotti, corretti con interventi mirati e coperti da un test indipendente permanente. Il collaudo della famiglia 8 ora verifica il valore restituito da `somma_frazioni`: un risultato deliberatamente errato viene rilevato come fallimento. Tutte le suite V8 eseguite dopo le modifiche sono passate; il verificatore indipendente conferma 1160 esercizi senza errori.
