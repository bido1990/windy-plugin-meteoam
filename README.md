# windy-plugin-meteoam

Plugin per [Windy](https://www.windy.com) che mostra, direttamente nel pannello di Windy, le immagini satellitari pubblicate dall'**Aeronautica Militare** su [meteoam.it](https://www.meteoam.it): Nefoanalisi per località e Top delle nubi sull'Italia, con le ultime 3 ore animate.

> Progetto personale, non affiliato all'Aeronautica Militare né a Windy. Le immagini restano di proprietà dei rispettivi titolari e sono mostrate così come pubblicate su meteoam.it.

## Funzionalità

- Prodotti: Nefoanalisi di Pisa, Roma, Milano, Udine, Cagliari, Brindisi, Trapani e Top delle nubi Italia.
- Ultime 12 immagini (una ogni 15 minuti), con slider e animazione.
- Orario in ora locale con l'orario UTC tra parentesi.
- Aggiornamento automatico ogni 10 minuti.

## Installazione

Il plugin si installa **solo dal browser** (windy.com, anche da smartphone), **non dall'app Windy**.

1. Accedi a [windy.com](https://www.windy.com) con un account Windy (va bene quello gratuito).
2. Menù → **Installa plugin Windy** → **Carica il plugin direttamente da URL**.
3. Incolla il link e conferma con **Installa plugin non attendibile**:

```
https://windy-plugins.com/1458778/windy-plugin-meteoam/0.1.2/plugin.min.js
```

4. Il plugin compare nel Menù (su smartphone in **Espandi Windy**) come **MeteoAM Satellite**.

## Architettura

```
Windy (browser)  ──HTTPS──►  meteoam-proxy  ──HTTPS──►  cm.meteoam.it
 plugin Svelte               FastAPI, cache RAM          API e immagini MeteoAM
```

Il plugin non chiama direttamente MeteoAM perché l'API di meteoam.it non consente chiamate da altri siti (CORS) e gli indirizzi delle immagini cambiano a ogni aggiornamento. Il proxy:

- interroga l'API di MeteoAM solo per i prodotti previsti (non è un proxy aperto);
- espone indirizzi stabili (`/sat/{prodotto}/frames`, `/sat/{prodotto}/latest`);
- tiene elenchi e immagini in una cache in memoria, senza scrivere su disco;
- funziona in sola lettura: nessun login, nessun dato degli utenti ricevuto o salvato.

Istanza in uso dal plugin pubblicato: `https://meteo.gmaestripieri.com`.

## Struttura del repository

| Percorso | Contenuto |
|---|---|
| `src/plugin.svelte` | interfaccia del plugin |
| `src/pluginConfig.ts` | nome, versione e impostazioni del plugin |
| `proxy/` | codice del proxy (`app.py`), `Dockerfile`, esempio di deploy |
| `.github/workflows/` | pubblicazione del plugin su Windy |

## Proxy

Dettagli, endpoint e variabili in [`proxy/README.md`](proxy/README.md).

Immagine Docker pubblica: [`gmaestripieri/meteoam-proxy`](https://hub.docker.com/r/gmaestripieri/meteoam-proxy).

```bash
docker run -d --name meteoam-proxy -p 8090:8000 gmaestripieri/meteoam-proxy:latest
curl http://localhost:8090/sat/nefo-pisa/frames
```

Per usarlo con il plugin va esposto in **HTTPS** (windy.com è in HTTPS e il browser blocca le chiamate verso indirizzi HTTP); poi si cambia la costante `PROXY` in `src/plugin.svelte`.

## Sviluppo del plugin

```bash
npm install
npm start        # serve il plugin su https://localhost:9999/plugin.js
npm run build    # crea dist/
```

Per provarlo: windy.com → Developer mode → carica `https://localhost:9999/plugin.js`.

## Pubblicazione

1. Aumentare `version` in `src/pluginConfig.ts` e in `package.json`.
2. Commit e push su `main`.
3. GitHub Actions → `publish-plugin` → **Run workflow** (non "Re-run": riparte dal commit vecchio).

Richiede il secret di repository `WINDY_API_KEY`.

## Aggiungere un prodotto

1. Aggiungere la chiave e il relativo `channelToken` in `PRODUCTS` di `proxy/app.py`.
2. Aggiungere la stessa chiave in `PRODUCTS` di `src/plugin.svelte`.
3. Nuova build dell'immagine del proxy e nuova versione del plugin.

## Fonte dei dati

Immagini satellitari: Aeronautica Militare, [meteoam.it](https://www.meteoam.it). Se le immagini non si caricano o compare "Proxy non raggiungibile", il problema riguarda il proxy e non MeteoAM o Windy.

## Contatti

Guido Maestripieri, tramite le [issue](https://github.com/bido1990/windy-plugin-meteoam/issues) di questo repository.
