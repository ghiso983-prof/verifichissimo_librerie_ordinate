# Verifichissimo Riordinato

## Funzionamento delle librerie

Le librerie possono essere scritte nel formato VLB (`.vlib`) oppure nel formato
JSON storico (`.json`). Il caricatore riconosce entrambi: a parità di nome file,
il formato VLB ha la precedenza.

Le librerie JSON possono usare la sezione opzionale `methods` nello schema 1.1.
`methods.code` viene eseguito una sola volta per libreria e fornisce funzioni
e classi condivise agli esercizi. Il formato schema 1.0 resta compatibile.

### Formato VLB

Il formato VLB organizza metadati, dati e codice Python in sezioni esplicite:

```text
LIBRERIA somme_prodotti_interi
  NOME "Somme e prodotti di interi"
  DESCRIZIONE "Espressioni numeriche con somme e prodotti."
  VERSIONE 1

  DIPENDENZE
    IMPORTA random
    DA fractions IMPORTA Fraction
  FINE DIPENDENZE

  METODI INTERNI
    METODO crea_esercizio
      CODICE
def crea_esercizio(...):
    ...
FINE CODICE
    FINE METODO
  FINE METODI INTERNI

  METODI ESTERNI
    METODO mn DA metodi.metodi_visualizzazione
  FINE METODI ESTERNI

  ESERCIZIO Calcolo immediato
    DESCRIZIONE "Calcola un'espressione."
    LIVELLO livellobase
    DATI
      annidata = false
      modalita = "totale"
    FINE DATI
    CODICE
def genera(dati):
    return crea_esercizio(dati["annidata"], dati["modalita"])
FINE CODICE
  FINE ESERCIZIO
FINE LIBRERIA
```

Regole principali:

- i blocchi `CODICE` sono copiati verbatim; `FINE CODICE` deve stare a colonna 0;
- fuori dai blocchi di codice, righe vuote e righe che iniziano con `#` sono ignorate;
- i metodi interni sono definiti una sola volta e condivisi dagli esercizi;
- i metodi esterni sono risolti da moduli condivisi, senza copiarne il codice;
- il codice di ogni esercizio definisce `genera(dati)`.

## Entry point

```powershell
python verifichissimo.py --check
python verifichissimo.py
```
