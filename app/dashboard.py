"""Builds panels from the saved settings and renders the dashboard image."""
import hashlib
import io
import logging
import threading
import time
from zoneinfo import ZoneInfo

from PIL import Image

from . import store
from .canvas import BLACK, Canvas, font, set_family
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
            layout = settings["layout"]
            preset = PRESETS.get(layout.get("preset"), PRESETS["classic"])
            self.items = [(REGISTRY["header"](self.ctx), HEADER_BOX, {})]
            for slot, spec in preset["slots"].items():
                name = layout.get("slots", {}).get(slot, "blank")
                cls = REGISTRY.get(name, REGISTRY["blank"])
                self.items.append((cls(self.ctx), spec["box"], spec))
        threading.Thread(target=self.refresh_all, daemon=True).start()

    def refresh_all(self, force=False):
        for panel, _, _ in list(self.items):
            panel.refresh(force=force)

    def background_loop(self):
        while True:
            try:
                self.refresh_all()
            except Exception:
                log.exception("background refresh failed")
            time.sleep(30)

    def render(self) -> Image.Image:
        d = self.settings["display"]
        img = Image.new("L", (d.get("width", 800), d.get("height", 480)), 255)
        gray = bool(d.get("grayscale"))
        cv = Canvas(img, crisp=not gray)
        with self._lock:
            for panel, (x, y, w, h), spec in self.items:
                for side in spec.get("border", []):
                    gap = 6
                    line = {"top": (x, y - gap, x + w, y - gap),
                            "left": (x - 14, y, x - 14, y + h)}[side]
                    cv.draw.line(line, fill=BLACK, width=2)
                try:
                    panel.render(cv, (x, y, w, h))
                except Exception as e:
                    log.exception("panel %s failed to draw", panel.name)
                    cv.text((x, y), cv.fit(f"{panel.name}: draw error ({e})", font(14), w), font(14))
        if gray:
            # 4 shades (0, 85, 170, 255): anti-aliased text, sent as a 2-bit grayscale PNG
            return img.point(lambda v: min(3, (v + 42) // 85) * 85)
        # plain black and white
        return img.point(lambda v: 255 if v >= 128 else 0).convert("1", dither=Image.Dither.NONE)

    def render_png(self):
        img = self.render()
        if img.mode == "L":
            data = encode_gray2(img)
        else:
            buf = io.BytesIO()
            img.save(buf, "PNG", optimize=True)
            data = buf.getvalue()
        return data, hashlib.sha1(data).hexdigest()[:10]
