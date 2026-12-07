# meteoam-proxy

Piccolo servizio FastAPI che espone URL stabili per le immagini satellitari pubblicate da MeteoAM (cm.meteoam.it), con cache in memoria e CORS aperto. È il backend del plugin Windy di questo repo.

## Endpoint

| Endpoint | Risposta |
|---|---|
| `GET /health` | `{"ok": true}` |
| `GET /sat/products` | elenco prodotti disponibili |
| `GET /sat/{product}/frames?n=12` | ultimi n fotogrammi (orario e URL) |
| `GET /sat/{product}/latest` | ultima immagine |
| `GET /sat/{product}/img/{asset_id}` | fotogramma specifico (solo se presente nell'elenco) |

Accetta solo i prodotti elencati in `PRODUCTS` in `app.py`: non è un proxy aperto.

## Avvio

```bash
docker compose -f compose.example.yaml up -d
curl http://localhost:8090/sat/nefo-pisa/frames
```

Immagine pubblica: `gmaestripieri/meteoam-proxy` su Docker Hub.

## Variabili

| Variabile | Default | Uso |
|---|---|---|
| `LIST_TTL` | `300` | secondi di cache dell'elenco |
| `IMG_CACHE_MAX` | `300` | numero massimo di immagini in cache |
| `IMG_CACHE_MAX_BYTES` | `67108864` | tetto in byte della cache immagini |
| `RENDITION` | `native` | versione immagine richiesta a MeteoAM |
| `ALLOWED_ORIGINS` | `https://www.windy.com` | origini CORS (separate da virgola, `*` per tutte) |
| `DEBUG` | `0` | `1` abilita `/debug/{product}` |

Le immagini sono dell'Aeronautica Militare (meteoam.it).
