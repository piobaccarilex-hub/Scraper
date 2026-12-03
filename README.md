# Scraper per Immobiliare.it

Estrae da un annuncio pubblico di affitto la tipologia dell’immobile, l’indirizzo pubblicato, il canone mensile, le spese condominiali mensili, il totale, il nome del referente, l’agenzia e l’eventuale cellulare italiano.

Richiede Python 3.9 o successivo. Usa la libreria standard.

```bash
python3 scraper.py "https://www.immobiliare.it/annunci/133272978/"
python3 scraper.py "https://www.immobiliare.it/annunci/133272978/" --csv annuncio.csv
```

Sostituisci l’URL con quello dell’annuncio. Il primo comando stampa JSON nel terminale. Gli importi sono stringhe decimali in euro, con il punto come separatore decimale. Il secondo crea un CSV UTF-8 separato da punto e virgola. Se il file esiste, il comando restituisce un errore per preservarne il contenuto.

- Il totale somma il canone e le spese condominiali mensili. Cauzione, provvigioni e costi separati come il riscaldamento restano fuori dal calcolo.
- Se canone o spese mensili sono assenti o ambigui, il totale è `null` nel JSON e vuoto nel CSV. Le spese esplicitamente nulle o incluse valgono zero.
- Il cellulare viene cercato nei recapiti pubblicati nei dati della pagina, dando precedenza al referente e poi all’agenzia. Viene normalizzato con prefisso `+39`. Se sono pubblicati solo numeri fissi, il campo resta vuoto.
- L’indirizzo usa via, civico e comune quando sono pubblicati. Il livello di dettaglio dipende dall’annuncio.

## Interfaccia web

Avvia il server dalla directory della repository.

```bash
python3 server.py
```

Apri <http://127.0.0.1:3000>, incolla l’URL di un annuncio di affitto e seleziona **Estrai dati**. La pagina usa lo stesso scraper della riga di comando e mostra canone, spese e totale in campi distinti.
