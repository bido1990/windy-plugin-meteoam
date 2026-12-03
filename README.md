# windy-plugin-meteoam

Plugin Windy privato che mostra le immagini satellitari MeteoAM (Nefoanalisi per località, Top delle nubi Italia) con slider e animazione delle ultime 12 immagini.

Le immagini arrivano da `meteoam-proxy` (stack `stacks/vm-tools/meteoam-proxy` del repo `bido1990/homelab`), esposto su `https://meteo.gmaestripieri.com`. Fonte dati: Aeronautica Militare, meteoam.it.

## Sviluppo

```bash
npm install
npm start        # serve il plugin su https://localhost:9999/plugin.js per il test su windy.com
npm run build    # crea dist/
```

## Pubblicazione

Workflow GitHub `publish-plugin` (avvio manuale), richiede il secret di repository `WINDY_API_KEY`.

## Aggiungere un prodotto

1. Aggiungere la chiave in `PRODUCTS` di `app.py` (meteoam-proxy) con il relativo `channelToken`.
2. Aggiungere la stessa chiave in `PRODUCTS` di `src/plugin.svelte`.
