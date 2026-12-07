"""
meteoam-proxy: espone URL stabili per le ultime immagini satellitari MeteoAM.

Endpoint:
  GET /health
  GET /sat/products                     -> elenco prodotti disponibili
  GET /sat/{product}/frames?n=12        -> JSON con gli ultimi n fotogrammi
  GET /sat/{product}/latest             -> ultima immagine (binario)
  GET /sat/{product}/img/{asset_id}     -> fotogramma specifico (solo se presente nell'elenco)
  GET /debug/{product}                  -> primo item grezzo dell'API (solo se DEBUG=1)

Non e' un proxy aperto: accetta solo i prodotti in PRODUCTS e solo asset gia' elencati.
"""

import os
import re
import time
from contextlib import asynccontextmanager
from urllib.parse import quote

import httpx
from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware

BASE = "https://cm.meteoam.it/content/published/api/v1.1"

# channelToken letti dalla pagina https://www.meteoam.it/it/meteosat (3 dic 2026)
PRODUCTS: dict[str, tuple[str, str]] = {
    # chiave: (channelToken, descrizione)
    "nefo-pisa":       ("ec50b9a9a44941c49e887e22fd6bc76d", "Nefoanalisi Pisa"),
    "nefo-milano":     ("03a5a4e86edb4513b2a594dac71ba2fe", "Nefoanalisi Milano"),
    "nefo-udine":      ("475d2ebf885d4eaa93e25de7822f6b34", "Nefoanalisi Udine"),
    "nefo-roma":       ("a60970f7237a4ddd9c9f32b69dbc2a27", "Nefoanalisi Roma"),
    "nefo-cagliari":   ("53eb41e5ab384486af3988d0569a20e9", "Nefoanalisi Cagliari"),
    "nefo-brindisi":   ("773f6f5c84fa4eb099ca232e4b7d115c", "Nefoanalisi Brindisi"),
    "nefo-trapani":    ("0d134f714ceb4c70852ad200dc78e84d", "Nefoanalisi Trapani"),
    "top-nubi":        ("ad8befbc5b6243eb9dd5bb589dff8cba", "Top delle Nubi Italia"),
    "cloud-type":      ("d7a2f8fa870d458ea2f2557cf35f2eff", "Tipo di nubi Italia"),
    "europa-ir-enh":   ("8953bc366fce42c4ab0452b7fa19c164", "Europa IR Enhanced"),
    "italia-vis-ir":   ("30725952abad4556967bfd51c68df2ac", "Italia giorno/notte"),
    "italia-truecol":  ("432fdc6873734a2b9a5886655e9a2eec", "Italia True Color (MTG)"),
    "nefodina-med":    ("96e32370ca294621b2037738d3d1639a", "Nefodina Mediterraneo"),
    "nefodina-ita":    ("fec9cc38633e4afea3689b19fe7ef08a", "Nefodina Italia"),
    "fulmini-europa":  ("012581fe9f864a968a3d1309b7d5dcbc", "Attivita' elettrica Europa (MTG)"),
    "radar-sat":       ("265296ba8be0410caa87a18186bcbb43", "Radar + satellite"),
}

LIST_TTL = int(os.getenv("LIST_TTL", "300"))        # secondi di cache dell'elenco
IMG_CACHE_MAX = int(os.getenv("IMG_CACHE_MAX", "300"))
# tetto in byte della cache immagini: un'immagine piu' grande viene servita ma non salvata
IMG_CACHE_MAX_BYTES = int(os.getenv("IMG_CACHE_MAX_BYTES", str(64 * 1024 * 1024)))
RENDITION = os.getenv("RENDITION", "native")         # "native" oppure "Medium" (quella usata dal sito)
ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "https://www.windy.com").split(",")
DEBUG = os.getenv("DEBUG", "0") == "1"

IMG_EXT = (".JPG", ".JPEG", ".PNG", ".GIF")
# MeteoAM risponde con Content-Type doppio ("application/octet-stream,image/gif"):
# il tipo si ricava dall'estensione del file
MIME = {".JPG": "image/jpeg", ".JPEG": "image/jpeg", ".PNG": "image/png", ".GIF": "image/gif"}
TS_RE = re.compile(r"_(\d{12})_")  # es. CNMC_MET_202612031100_...

@asynccontextmanager
async def lifespan(_app: FastAPI):
    yield
    await client.aclose()  # chiude le connessioni verso MeteoAM allo shutdown


app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=ALLOWED_ORIGINS, allow_methods=["GET"])

client = httpx.AsyncClient(
    timeout=20,
    headers={"User-Agent": "meteoam-proxy (uso personale, dashboard meteo)"},
    follow_redirects=True,
)

_list_cache: dict[str, tuple[float, list[dict]]] = {}
_img_cache: dict[str, tuple[bytes, str]] = {}
_img_cache_bytes = 0


def _token(product: str) -> str:
    if product not in PRODUCTS:
        raise HTTPException(404, "prodotto sconosciuto")
    return PRODUCTS[product][0]


def _find_asset(obj) -> tuple[str, str] | None:
    """Cerca ricorsivamente un dict con id + name che sia un file immagine."""
    if isinstance(obj, dict):
        name, oid = obj.get("name"), obj.get("id")
        if isinstance(name, str) and isinstance(oid, str) and name.upper().endswith(IMG_EXT):
            return oid, name
        for v in obj.values():
            hit = _find_asset(v)
            if hit:
                return hit
    elif isinstance(obj, list):
        for v in obj:
            hit = _find_asset(v)
            if hit:
                return hit
    return None


def _ts(name: str) -> str | None:
    m = TS_RE.search(name)
    if not m:
        return None
    s = m.group(1)
    return f"{s[0:4]}-{s[4:6]}-{s[6:8]}T{s[8:10]}:{s[10:12]}Z"


async def _upstream_items(token: str, limit: int = 24) -> list:
    params = {
        "channelToken": token,
        "fields": "all",
        "q": 'type eq "Integration-Image"',
        "limit": str(limit),
        "orderBy": "fields.date:desc",
    }
    r = await client.get(f"{BASE}/items", params=params)
    r.raise_for_status()
    data = r.json()  # JSON non valido -> ValueError, gestito dal chiamante
    if not isinstance(data, dict) or not isinstance(data.get("items"), list):
        raise ValueError("risposta MeteoAM senza lista 'items'")
    return data["items"]


async def _frames(product: str) -> list[dict]:
    token = _token(product)
    now = time.time()
    cached = _list_cache.get(product)
    if cached and now - cached[0] < LIST_TTL:
        return cached[1]

    try:
        items = await _upstream_items(token)
    except (httpx.HTTPError, ValueError) as e:
        if cached:  # meglio un elenco vecchio che niente
            return cached[1]
        raise HTTPException(502, f"MeteoAM non raggiungibile: {e}") from e

    frames = []
    for it in items:
        hit = _find_asset(it)
        if not hit:
            continue
        aid, name = hit
        frames.append({
            "id": aid,
            "name": name,
            "time": _ts(name),
            "src": f"{BASE}/assets/{aid}/{RENDITION}/{quote(name)}?channelToken={token}",
        })
    frames.sort(key=lambda f: f["time"] or "", reverse=True)
    _list_cache[product] = (now, frames)
    return frames


async def _image(src: str, aid: str, name: str) -> tuple[bytes, str]:
    global _img_cache_bytes
    if aid in _img_cache:
        return _img_cache[aid]
    try:
        r = await client.get(src)
    except httpx.HTTPError as e:  # timeout, connessione interrotta, DNS
        raise HTTPException(502, f"immagine non raggiungibile: {e}") from e
    if r.status_code != 200:
        raise HTTPException(502, f"immagine non disponibile ({r.status_code})")
    ctype = MIME.get(os.path.splitext(name)[1].upper(), "application/octet-stream")
    data = (r.content, ctype)
    size = len(r.content)
    if size > IMG_CACHE_MAX_BYTES:
        return data  # troppo grande per la cache: servita senza salvarla
    # elimina le piu' vecchie finche' c'e' posto (per numero e per byte)
    while _img_cache and (
        len(_img_cache) >= IMG_CACHE_MAX or _img_cache_bytes + size > IMG_CACHE_MAX_BYTES
    ):
        old_body, _ = _img_cache.pop(next(iter(_img_cache)))
        _img_cache_bytes -= len(old_body)
    _img_cache[aid] = data
    _img_cache_bytes += size
    return data


@app.get("/health")
async def health():
    return {"ok": True}


@app.get("/sat/products")
async def products():
    return [{"key": k, "label": v[1]} for k, v in PRODUCTS.items()]


@app.get("/sat/{product}/frames")
async def frames(product: str, n: int = Query(12, ge=1, le=24)):
    fr = await _frames(product)
    return [
        {"time": f["time"], "url": f"/sat/{product}/img/{f['id']}"}
        for f in fr[:n]
    ]


@app.get("/sat/{product}/latest")
async def latest(product: str):
    fr = await _frames(product)
    if not fr:
        raise HTTPException(404, "nessuna immagine")
    body, ctype = await _image(fr[0]["src"], fr[0]["id"], fr[0]["name"])
    return Response(body, media_type=ctype, headers={
        "Cache-Control": f"public, max-age={LIST_TTL}",
        "X-Frame-Time": fr[0]["time"] or "",
    })


@app.get("/sat/{product}/img/{asset_id}")
async def image(product: str, asset_id: str):
    fr = await _frames(product)
    match = next((f for f in fr if f["id"] == asset_id), None)
    if not match:
        raise HTTPException(404, "fotogramma non in elenco")
    body, ctype = await _image(match["src"], asset_id, match["name"])
    return Response(body, media_type=ctype, headers={"Cache-Control": "public, max-age=86400, immutable"})


@app.get("/debug/{product}")
async def debug(product: str):
    if not DEBUG:
        raise HTTPException(404)
    items = await _upstream_items(_token(product), limit=1)
    return items[0] if items else {}
