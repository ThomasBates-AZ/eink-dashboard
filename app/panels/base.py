"""Panel base class and registry.

A panel has two halves:
  fetch()  -> gets data from the network. Runs in the background, cached for `ttl` seconds.
  draw()   -> draws the cached data into its box. Must not touch the network.

To add a panel, create a module in this folder, subclass Panel, set `name`,
and decorate it with @register. It then appears in the web UI's panel picker.
"""
import logging
import threading
import time

log = logging.getLogger(__name__)

REGISTRY: dict[str, type["Panel"]] = {}


def register(cls):
    REGISTRY[cls.name] = cls
    return cls


def friendly_error(e):
    import requests
    if isinstance(e, requests.HTTPError) and e.response is not None:
        return f"HTTP {e.response.status_code} from {e.response.url.split('/')[2]}"
    if isinstance(e, requests.ConnectionError):
        host = getattr(getattr(e, "request", None), "url", "") or ""
        return "Couldn't reach " + (host.split("/")[2] if host.count("/") >= 2 else "the server")
    if isinstance(e, requests.Timeout):
        return "Timed out"
    msg = str(e) or type(e).__name__
    return msg if len(msg) < 160 else msg[:157] + "..."


class Panel:
    name = ""
    default_ttl = 900  # seconds between fetches
    needs_fetch = True

    label = ""        # shown in the web UI's panel picker
    layout_only = False  # True: draws a whole-screen layout, not offered in the panel picker
    uses = ()            # other panels whose data this one draws (they are fetched too)

    def __init__(self, ctx):
        self.ctx = ctx  # shared context: settings, tz, device state
        self.s = ctx.settings
        self.ttl = self.default_ttl
        self.data = None
        self.error = None
        self.fetched_at = 0.0
        self._lock = threading.Lock()

    # ---- override these ----
    def fetch(self):
        return None

    def draw(self, cv, box, data):
        raise NotImplementedError

    def peer(self, name):
        """Data fetched by another panel named in `uses`, or None."""
        p = getattr(self.ctx, "panels", {}).get(name)
        return p.data if p is not None else None

    # ---- framework ----
    def refresh(self, force=False):
        if not self.needs_fetch:
            return
        if not force and self.data is not None and time.time() - self.fetched_at < self.ttl:
            return
        if not self._lock.acquire(blocking=False):
            return
        try:
            self.data = self.fetch()
            self.error = None
            self.fetched_at = time.time()
        except Exception as e:  # keep showing stale data if we have it
            log.warning("panel %s fetch failed: %s", self.name, e)
            self.error = friendly_error(e)
            # retry sooner than the normal ttl
            self.fetched_at = time.time() - self.ttl + 120
        finally:
            self._lock.release()

    def render(self, cv, box):
        from ..canvas import font
        if self.needs_fetch and self.data is None:
            x, y, w, h = box
            msg = (self.label or self.name) + (": couldn't load" if self.error else ": loading…")
            cv.text((x, y), cv.fit(msg, font(16), w), font(16))
            if self.error:
                for i, line in enumerate(cv.wrap(self.error, font(12), w, 3)):
                    cv.text((x, y + 22 + i * 15), line, font(12))
            return
        self.draw(cv, box, self.data)
