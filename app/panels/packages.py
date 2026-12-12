"""Packages on the way, from the Parcel app (parcelapp.net, Premium: API key at web.parcelapp.net).

Parcel tracks hundreds of carriers including Amazon, UPS, FedEx and USPS, and can add
packages automatically from forwarded shipping emails.
"""
from datetime import datetime

import requests

from ..canvas import BLACK, WHITE, font
from .base import Panel, register

STATUS = {0: "Delivered", 1: "No updates", 2: "In transit", 3: "Ready for pickup", 4: "Out for delivery",
          5: "Not found", 6: "Delivery attempt failed", 7: "Needs attention", 8: "Label created"}


@register
class Packages(Panel):
    name = "packages"
    label = "Package tracking (Parcel app)"
    default_ttl = 900  # the API allows 20 requests an hour

    def fetch(self):
        key = self.s["packages"].get("parcel_api_key")
        if not key:
            raise RuntimeError("Add your Parcel API key in the web settings")
        r = requests.get("https://api.parcel.app/external/deliveries/", params={"filter_mode": "recent"},
                         headers={"api-key": key}, timeout=20)
        r.raise_for_status()
        j = r.json()
        if not j.get("success", True):
            raise RuntimeError(j.get("error_message", "Parcel API error"))
        keep_days = int(self.s["packages"].get("show_delivered_days", 1))
        out = []
        for d in j.get("deliveries", []):
            code = d.get("status_code")
            ev = (d.get("events") or [{}])[0]
            if code == 0:
                # show recently delivered ones for a day or so
                try:
                    when = datetime.fromisoformat(ev.get("date", "")[:19])
                    if (datetime.now() - when).days >= keep_days:
                        continue
                except ValueError:
                    continue
            out.append({"name": d.get("description") or d.get("tracking_number", "Package"),
                        "code": code, "expected": d.get("date_expected"), "event": ev.get("event", "")})
        order = {4: 0, 6: 1, 7: 1, 3: 2, 2: 3, 8: 4, 1: 5, 5: 6, 0: 7}
        out.sort(key=lambda p: (order.get(p["code"], 9), p.get("expected") or "9"))
        return out

    def draw(self, cv, box, pkgs):
        x, y, w, h = box
        y2 = cv.title(box, "Packages")
        h -= y2 - y
        y = y2
        if not pkgs:
            cv.text((x, y + 2), "Nothing on the way", font(16))
            return
        nf, sf = font(16, "semibold"), font(14)
        rh = 40
        today = datetime.now(self.ctx.tz).date()
        for i, p in enumerate(pkgs):
            ry = y + i * rh
            if ry + 36 > y + h:
                cv.text((x, ry), f"+{len(pkgs) - i} more", font(14, "semibold"))
                break
            status = STATUS.get(p["code"], "")
            if p["code"] not in (0, 4) and p.get("expected"):
                try:
                    d = datetime.fromisoformat(p["expected"][:19]).date()
                    status = "Arrives " + ("today" if d == today else "tomorrow" if (d - today).days == 1 else d.strftime("%a %b %-d"))
                except ValueError:
                    pass
            urgent = p["code"] in (4, 6, 7)
            sw = cv.text_width(status, font(13, "bold")) + 12
            cv.text((x, ry), cv.fit(p["name"], nf, w - sw - 8), nf)
            cv.draw.rounded_rectangle((x + w - sw, ry + 1, x + w, ry + 19), radius=3,
                                      fill=BLACK if urgent else None, outline=BLACK, width=1)
            cv.text((x + w - sw / 2, ry + 10), status, font(13, "bold"), fill=WHITE if urgent else BLACK, anchor="mm")
            if p.get("event"):
                cv.text((x, ry + 20), cv.fit(p["event"], sf, w), sf)
