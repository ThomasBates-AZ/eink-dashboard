"""Web server. Speaks the TRMNL BYOS device API, and serves a small web UI.

Device API (called by the reTerminal running TRMNL firmware):
  GET  /api/setup     first boot: hand out an API key
  GET  /api/display   every wake: returns the image URL and how long to sleep
  POST /api/log       device error logs
Web UI:
  /             live preview, device status and every setting
"""
import base64
import logging
import os
import secrets
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from fastapi.security import HTTPBasic, HTTPBasicCredentials

from . import VERSION, store
from .settings import DATA_DIR, PRESETS, defaults
from .canvas import FAMILIES
from .dashboard import Dashboard

logging.basicConfig(level=os.environ.get("LOG_LEVEL", "INFO"),
                    format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("eink")

IMAGES = Path(DATA_DIR) / "images"
IMAGES.mkdir(parents=True, exist_ok=True)
WEB = Path(__file__).parent / "web"

dash = Dashboard()
threading.Thread(target=dash.background_loop, daemon=True).start()
app = FastAPI(title="E-ink dashboard", version=VERSION, docs_url=None, redoc_url=None)

# ---------- optional password on the web UI (not on the device API) ----------
_basic = HTTPBasic(auto_error=False)
UI_PASSWORD = os.environ.get("UI_PASSWORD", "")


def ui_auth(creds: HTTPBasicCredentials | None = Depends(_basic)):
    if not UI_PASSWORD:
        return
    if creds is None or not secrets.compare_digest(creds.password, UI_PASSWORD):
        raise HTTPException(401, headers={"WWW-Authenticate": "Basic"})


# ---------- helpers ----------
def battery_pct(voltage):
    try:
        v = float(voltage)
    except (TypeError, ValueError):
        return None
    return max(0, min(100, round((v - 3.3) / (4.15 - 3.3) * 100)))


def sleep_seconds():
    """Normal refresh interval, or sleep straight through quiet hours."""
    d = dash.settings["display"]
    normal = int(float(d.get("refresh_minutes", 15)) * 60)
    q = d.get("quiet_hours") or {}
    if not q.get("enabled"):
        return normal
    now = datetime.now(dash.ctx.tz)
    sh, sm = map(int, str(q["start"]).split(":"))
    eh, em = map(int, str(q["end"]).split(":"))
    start = now.replace(hour=sh, minute=sm, second=0, microsecond=0)
    end = now.replace(hour=eh, minute=em, second=0, microsecond=0)
    if start <= end:
        inside = start <= now < end
    else:  # crosses midnight
        inside = now >= start or now < end
        if now >= start:
            end += timedelta(days=1)
    if inside:
        return max(60, int((end - now).total_seconds()))
    # don't oversleep into quiet hours by more than the interval anyway
    return normal


def current_image(request: Request):
    data, digest = dash.render_png()
    name = f"dash-{digest}"
    path = IMAGES / f"{name}.png"
    if not path.exists():
        path.write_bytes(data)
        # keep the newest 20 images
        for old in sorted(IMAGES.glob("dash-*.png"), key=lambda p: p.stat().st_mtime)[:-20]:
            old.unlink(missing_ok=True)
    base = os.environ.get("PUBLIC_URL") or str(request.base_url).rstrip("/")
    return f"{base}/images/{name}.png", name


def device_for(mac: str):
    devs = store.devices.read()
    if mac not in devs:
        devs[mac] = {"api_key": secrets.token_urlsafe(16),
                     "friendly_id": secrets.token_hex(3).upper(),
                     "created": datetime.now().isoformat(timespec="seconds")}
        store.devices.write(devs)
        log.info("registered new device %s", mac)
    return devs, devs[mac]


# ---------- device API ----------
@app.get("/api/setup")
@app.get("/api/setup/")
def setup(request: Request):
    mac = request.headers.get("ID")
    if not mac:
        return JSONResponse({"status": 404, "message": "missing ID header"}, status_code=404)
    _, dev = device_for(mac)
    url, _ = current_image(request)
    return {"status": 200, "api_key": dev["api_key"], "friendly_id": dev["friendly_id"],
            "image_url": url, "message": f"Registered {dev['friendly_id']}"}


@app.get("/api/display")
@app.get("/api/display/")
def display(request: Request):
    h = request.headers
    mac = h.get("ID", "unknown")
    devs, dev = device_for(mac)
    token = h.get("Access-Token")
    if token and token != dev["api_key"]:
        # device was set up against an older data volume: adopt its token
        log.warning("device %s sent an unknown token; adopting it", mac)
        dev["api_key"] = token
    dev.update({
        "last_seen": datetime.now(dash.ctx.tz).isoformat(timespec="seconds"),
        "battery_voltage": h.get("Battery-Voltage"),
        "battery_pct": battery_pct(h.get("Battery-Voltage")),
        "rssi": h.get("RSSI"),
        "firmware": h.get("FW-Version"),
        "model": h.get("Model"),
        "width": h.get("Width"), "height": h.get("Height"),
    })
    store.devices.write(devs)
    dash.ctx.device = dev
    url, name = current_image(request)
    return {"status": 0, "image_url": url, "filename": name, "refresh_rate": sleep_seconds(),
            "reset_firmware": False, "update_firmware": False, "firmware_url": None,
            "special_function": "identify"}


@app.post("/api/log")
@app.post("/api/log/")
async def device_log(request: Request):
    body = await request.body()
    log.info("device %s log: %s", request.headers.get("ID"), body[:2000].decode(errors="replace"))
    return {"status": 200}


@app.get("/images/{name}")
def image(name: str):
    path = IMAGES / Path(name).name
    if not path.exists():
        raise HTTPException(404)
    return FileResponse(path, media_type="image/png")


# ---------- web UI ----------
@app.get("/", response_class=HTMLResponse, dependencies=[Depends(ui_auth)])
def home():
    html = (WEB / "index.html").read_text().replace("{{VERSION}}", VERSION)
    return HTMLResponse(html, headers={"Cache-Control": "no-store"})


@app.get("/preview.png", dependencies=[Depends(ui_auth)])
def preview():
    data, _ = dash.render_png()
    return Response(data, media_type="image/png", headers={"Cache-Control": "no-store"})


@app.get("/api/status", dependencies=[Depends(ui_auth)])
def status():
    panels = [{"panel": p.name, "error": p.error,
               "updated": datetime.fromtimestamp(p.fetched_at).isoformat(timespec="seconds") if p.fetched_at else None}
              for p, _, _ in dash.items]
    devs = {mac: {k: v for k, v in d.items() if k != "api_key"} for mac, d in store.devices.read().items()}
    return {"version": VERSION, "panels": panels, "devices": devs, "next_sleep_seconds": sleep_seconds()}


@app.post("/api/refresh", dependencies=[Depends(ui_auth)])
def refresh():
    threading.Thread(target=dash.refresh_all, kwargs={"force": True}, daemon=True).start()
    return {"ok": True}


@app.get("/healthz")
def health():
    return {"ok": True, "version": VERSION, "time": time.time()}


# ---------- settings ----------
SECRET_MASK = "********"


@app.get("/api/settings", dependencies=[Depends(ui_auth)])
def get_settings():
    from .panels import REGISTRY
    s = store.load_settings()
    s["calendar"]["password"] = SECRET_MASK if s["calendar"].get("password") else ""
    s["home_assistant"]["token"] = SECRET_MASK if s["home_assistant"].get("token") else ""
    return {
        "settings": s,
        "presets": {k: {"label": v["label"], "slots": list(v["slots"])} for k, v in PRESETS.items()},
        "panels": {k: c.label or k for k, c in sorted(REGISTRY.items()) if k != "header"},
        "fonts": {k: v["label"] for k, v in FAMILIES.items()},
    }


@app.put("/api/settings", dependencies=[Depends(ui_auth)])
async def put_settings(request: Request):
    from zoneinfo import ZoneInfo
    new = await request.json()
    old = store.load_settings()
    if new.get("calendar", {}).get("password") == SECRET_MASK:
        new["calendar"]["password"] = old["calendar"].get("password", "")
    if new.get("home_assistant", {}).get("token") == SECRET_MASK:
        new["home_assistant"]["token"] = old["home_assistant"].get("token", "")
    try:
        ZoneInfo(new.get("timezone", ""))
    except Exception:
        raise HTTPException(400, "Unknown time zone")
    for c in new.get("cities", []):
        if not c.get("name") or c.get("latitude") is None or c.get("longitude") is None:
            raise HTTPException(400, "Each city needs a name, latitude and longitude")
    if new.get("layout", {}).get("preset") not in PRESETS:
        raise HTTPException(400, "Unknown layout")
    from .settings import merge
    s = merge(defaults(), new)
    store.save_settings(s)
    dash.apply(s)
    return {"ok": True}


@app.post("/api/settings/reset", dependencies=[Depends(ui_auth)])
def reset_settings():
    s = defaults()
    store.save_settings(s)
    dash.apply(s)
    return {"ok": True}


@app.get("/api/geocode", dependencies=[Depends(ui_auth)])
def geocode(q: str):
    import requests
    r = requests.get("https://geocoding-api.open-meteo.com/v1/search",
                     params={"name": q, "count": 8, "language": "en", "format": "json"}, timeout=15)
    r.raise_for_status()
    out = []
    for g in r.json().get("results", []):
        label = ", ".join(p for p in [g.get("name"), g.get("admin1"), g.get("country_code")] if p)
        out.append({"name": label, "latitude": g["latitude"], "longitude": g["longitude"], "timezone": g.get("timezone")})
    return out


@app.post("/api/calendar/test", dependencies=[Depends(ui_auth)])
async def calendar_test(request: Request):
    """Log in to CalDAV with the given (or saved) credentials and list calendar names."""
    import caldav
    body = await request.json()
    saved = store.load_settings()["calendar"]
    pw = body.get("password")
    if not pw or pw == SECRET_MASK:
        pw = saved.get("password", "")
    try:
        client = caldav.DAVClient(url=body.get("url") or saved["url"], username=body.get("username") or saved["username"], password=pw)
        names = [c.name for c in client.principal().calendars()]
        return {"ok": True, "calendars": names}
    except Exception as e:
        return {"ok": False, "error": str(e)[:300]}


@app.post("/api/home_assistant/test", dependencies=[Depends(ui_auth)])
async def ha_test(request: Request):
    """Connect to Home Assistant with the given (or saved) URL and token and list its to-do lists."""
    from .panels.todo import list_todo_entities
    from .panels.base import friendly_error
    body = await request.json()
    saved = store.load_settings()
    token = body.get("token")
    if not token or token == SECRET_MASK:
        token = saved["home_assistant"].get("token", "")
    s = {"home_assistant": {"url": body.get("url") or saved["home_assistant"].get("url", ""), "token": token}}
    try:
        return {"ok": True, "lists": list_todo_entities(s)}
    except Exception as e:
        return {"ok": False, "error": friendly_error(e)}
