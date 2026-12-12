"""Drive time with live traffic, from TomTom (free key: 20,000 routes a month, no credit card)."""
from datetime import datetime

import requests

from ..canvas import BLACK, WHITE, font
from .base import Panel, register

API = "https://api.tomtom.com"


@register
class Commute(Panel):
    name = "commute"
    label = "Commute / traffic time (TomTom)"
    default_ttl = 600

    _geo_cache: dict = {}

    def _geocode(self, key, query):
        if query in self._geo_cache:
            return self._geo_cache[query]
        r = requests.get(f"{API}/search/2/geocode/{requests.utils.quote(query)}.json", timeout=15,
                         params={"key": key, "limit": 1, "countrySet": "US"})
        r.raise_for_status()
        res = r.json().get("results") or []
        if not res:
            raise RuntimeError(f"Couldn't find {query!r}")
        pos = res[0]["position"]
        self._geo_cache[query] = (pos["lat"], pos["lon"])
        return self._geo_cache[query]

    def _active(self, route):
        """Routes can be limited to certain hours, e.g. the morning commute."""
        hours = (route.get("hours") or "").strip()
        if not hours:
            return True
        now = datetime.now(self.ctx.tz).strftime("%H:%M")
        try:
            start, end = [h.strip() for h in hours.split("-")]
        except ValueError:
            return True
        return start <= now < end if start <= end else (now >= start or now < end)

    def fetch(self):
        c = self.s["commute"]
        key = c.get("tomtom_api_key")
        if not key:
            raise RuntimeError("Add a TomTom API key in the web settings")
        out = []
        for route in c.get("routes", []):
            if not route.get("from") or not route.get("to"):
                continue
            if not self._active(route):
                continue
            a = self._geocode(key, route["from"])
            b = self._geocode(key, route["to"])
            r = requests.get(f"{API}/routing/1/calculateRoute/{a[0]},{a[1]}:{b[0]},{b[1]}/json", timeout=20,
                             params={"key": key, "traffic": "true", "travelMode": "car",
                                     "computeTravelTimeFor": "all", "routeType": "fastest"})
            r.raise_for_status()
            s = r.json()["routes"][0]["summary"]
            out.append({"label": route.get("label") or route["to"],
                        "minutes": round(s["travelTimeInSeconds"] / 60),
                        "delay": round(s.get("trafficDelayInSeconds", 0) / 60),
                        "typical": round(s.get("historicTrafficTravelTimeInSeconds", s["travelTimeInSeconds"]) / 60),
                        "miles": s.get("lengthInMeters", 0) / 1609.34})
        return out

    def draw(self, cv, box, routes):
        x, y, w, h = box
        y2 = cv.title(box, "Drive times")
        h -= y2 - y
        y = y2
        if not routes:
            cv.text((x, y + 2), "No routes right now", font(16))
            return
        rh = max(34, min(52, h / len(routes)))
        big = font(int(min(28, rh * 0.6)), "bold")
        for i, r in enumerate(routes):
            ry = y + i * rh
            if ry + 30 > y + h + 2:
                break
            mins = f"{r['minutes']} min"
            mw = cv.text_width(mins, big)
            cv.text((x + w, ry), mins, big, anchor="ra")
            cv.text((x, ry), cv.fit(r["label"], font(16, "semibold"), w - mw - 10), font(16, "semibold"))
            if r["delay"] >= 3:
                note = f"+{r['delay']} min traffic"
                nw = cv.text_width(note, font(13, "bold")) + 10
                cv.draw.rounded_rectangle((x, ry + 21, x + nw, ry + 38), radius=3, fill=BLACK)
                cv.text((x + nw / 2, ry + 29), note, font(13, "bold"), fill=WHITE, anchor="mm")
            else:
                cv.text((x, ry + 21), f"{r['miles']:.0f} mi, traffic normal", font(13))
