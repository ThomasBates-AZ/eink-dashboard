"""Active National Weather Service alerts for the first city (heat, monsoon, dust, flood...)."""
from datetime import datetime

import requests

from ..canvas import BLACK, WHITE, font
from .base import Panel, register

SEVERITY = {"Extreme": 4, "Severe": 3, "Moderate": 2, "Minor": 1, "Unknown": 0}


@register
class Alerts(Panel):
    name = "alerts"
    label = "Weather alerts (National Weather Service)"
    default_ttl = 300

    def fetch(self):
        c = self.ctx.city
        r = requests.get("https://api.weather.gov/alerts/active", timeout=15,
                         params={"point": f"{c['latitude']:.4f},{c['longitude']:.4f}"},
                         headers={"User-Agent": "eink-dashboard (self-hosted)", "Accept": "application/geo+json"})
        r.raise_for_status()
        minimum = SEVERITY.get(self.s["alerts"].get("min_severity", "Minor"), 1)
        out, seen = [], set()
        for f in r.json().get("features", []):
            p = f.get("properties", {})
            if SEVERITY.get(p.get("severity"), 0) < minimum or p.get("event") in seen:
                continue
            seen.add(p.get("event"))
            out.append({"event": p.get("event", "Alert"), "severity": p.get("severity", "Unknown"),
                        "ends": p.get("ends") or p.get("expires"), "headline": p.get("headline") or "",
                        "description": (p.get("description") or "").replace("\n", " ")})
        out.sort(key=lambda a: -SEVERITY.get(a["severity"], 0))
        return out

    def draw(self, cv, box, alerts):
        x, y, w, h = box
        y2 = cv.title(box, "Weather alerts")
        h -= y2 - y
        y = y2
        if not alerts:
            cv.text((x, y + 2), "No active alerts", font(16))
            return
        bottom = y + h
        for a in alerts:
            if y + 26 > bottom:
                break
            ef = font(17, "bold")
            label = a["event"]
            if a.get("ends"):
                try:
                    end = datetime.fromisoformat(a["ends"]).astimezone(self.ctx.tz)
                    label += end.strftime(" until %a %-I %p")
                except ValueError:
                    pass
            # severe and extreme alerts get a black banner
            if SEVERITY.get(a["severity"], 0) >= 3:
                cv.draw.rounded_rectangle((x, y, x + w, y + 24), radius=4, fill=BLACK)
                cv.text((x + 8, y + 12), cv.fit("! " + label, ef, w - 16), ef, fill=WHITE, anchor="lm")
            else:
                cv.draw.rounded_rectangle((x, y, x + w, y + 24), radius=4, outline=BLACK, width=2)
                cv.text((x + 8, y + 12), cv.fit(label, ef, w - 16), ef, anchor="lm")
            y += 30
            room = int((bottom - y) // 18)
            if room > 0 and self.s["alerts"].get("show_details", True):
                lines = cv.wrap(a["description"] or a["headline"], font(14), w, min(room, 3 if len(alerts) > 1 else 6))
                for line in lines:
                    cv.text((x, y), line, font(14))
                    y += 18
                y += 6
