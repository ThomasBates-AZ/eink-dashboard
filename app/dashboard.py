"""Builds panels from the saved settings and renders the dashboard image."""
import hashlib
import io
import logging
import threading
import time
from zoneinfo import ZoneInfo

from PIL import Image

from . import store
from .canvas import BLACK, Canvas, font, scaled, set_family
from .png2 import encode_gray2
from .panels import REGISTRY
from .settings import HEADER_BOX, PRESETS

log = logging.getLogger(__name__)


class Context:
    def __init__(self, settings):
        self.settings = settings
        self.tzname = settings["timezone"]
        self.tz = ZoneInfo(self.tzname)
        cities = settings.get("cities") or [{"name": "Phoenix, AZ", "latitude": 33.4484, "longitude": -112.074}]
        self.city = cities[0]
        self.device = {}


class Dashboard:
    def __init__(self):
        self._lock = threading.RLock()
        self.apply(store.load_settings())

    def apply(self, settings):
        """(Re)build panels. Called at start and whenever settings are saved."""
        with self._lock:
            old_device = getattr(getattr(self, "ctx", None), "device", {})
            self.settings = settings
            set_family(settings["display"].get("font"), settings["display"].get("bolder", True))
            self.ctx = Context(settings)
            self.ctx.device = old_device
            # one instance per panel type, shared by every page that uses it
            self.panels = {"header": REGISTRY["header"](self.ctx)}
            self.ctx.panels = self.panels
            self.pages = []
            for page in settings.get("pages") or [{"name": "Home", "preset": "four_panel", "slots": {}}]:
                preset = PRESETS.get(page.get("preset"), PRESETS["four_panel"])
                items = [(self.panels["header"], HEADER_BOX, {})]
                for slot, spec in preset["slots"].items():
                    name = preset.get("fixed", {}).get(slot) or page.get("slots", {}).get(slot, "blank")
                    if name not in REGISTRY:
                        name = "blank"
                    for n in (name, *REGISTRY[name].uses):
                        if n not in self.panels:
                            self.panels[n] = REGISTRY[n](self.ctx)
                    items.append((self.panels[name], spec["box"], spec))
                self.pages.append({"name": page.get("name", ""), "items": items})
            self.ctx.page_count = len(self.pages)
            self.ctx.page_index = 0
        threading.Thread(target=self.refresh_all, daemon=True).start()

    @property
    def items(self):
        """(panel, box, spec) for every panel in use, for status reporting."""
        return [(p, None, None) for p in self.panels.values()]

    def refresh_all(self, force=False):
        for panel in list(self.panels.values()):
            panel.refresh(force=force)

    def background_loop(self):
        while True:
            try:
                self.refresh_all()
            except Exception:
                log.exception("background refresh failed")
            time.sleep(30)

    def render(self, page=0) -> Image.Image:
        d = self.settings["display"]
        img = Image.new("L", (d.get("width", 800), d.get("height", 480)), 255)
        gray = bool(d.get("grayscale"))
        cv = Canvas(img, crisp=not gray)
        with self._lock:
            page = page % len(self.pages)
            self.ctx.page_index = page
            for panel, (x, y, w, h), spec in self.pages[page]["items"]:
                for side in spec.get("border", []):
                    gap = 6
                    line = {"top": (x, y - gap, x + w, y - gap),
                            "left": (x - 14, y, x - 14, y + h)}[side]
                    cv.draw.line(line, fill=BLACK, width=2)
                try:
                    k = float(spec.get("scale", 1))
                    with scaled(cv, k):
                        panel.render(cv, (x / k, y / k, w / k, h / k))
                except Exception as e:
                    log.exception("panel %s failed to draw", panel.name)
                    cv.text((x, y), cv.fit(f"{panel.name}: draw error ({e})", font(14), w), font(14))
        if gray:
            # 4 shades (0, 85, 170, 255): anti-aliased text, sent as a 2-bit grayscale PNG
            return img.point(lambda v: min(3, (v + 42) // 85) * 85)
        # plain black and white
        return img.point(lambda v: 255 if v >= 128 else 0).convert("1", dither=Image.Dither.NONE)

    def render_png(self, page=0):
        img = self.render(page)
        if img.mode == "L":
            data = encode_gray2(img)
        else:
            buf = io.BytesIO()
            img.save(buf, "PNG", optimize=True)
            data = buf.getvalue()
        return data, hashlib.sha1(data).hexdigest()[:10]
