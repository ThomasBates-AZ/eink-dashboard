"""Sunrise, sunset and moon phase. Sun times from Open-Meteo; moon phase is computed locally."""
from datetime import datetime, timezone

import requests

from ..canvas import font
from ..icons import moon_phase_icon
from .base import Panel, register

_NAMES = ["New moon", "Waxing crescent", "First quarter", "Waxing gibbous",
          "Full moon", "Waning gibbous", "Last quarter", "Waning crescent"]
_SYNODIC = 29.530588853
_REF_NEW = datetime(2000, 1, 6, 18, 14, tzinfo=timezone.utc)


def moon_phase(now):
    days = (now.astimezone(timezone.utc) - _REF_NEW).total_seconds() / 86400
    return (days % _SYNODIC) / _SYNODIC


@register
class SunMoon(Panel):
    name = "sun_moon"
    label = "Sunrise, sunset, moon"
    default_ttl = 6 * 3600

    def fetch(self):
        loc = self.ctx.city
        r = requests.get("https://api.open-meteo.com/v1/forecast", timeout=15, params={
            "latitude": loc["latitude"], "longitude": loc["longitude"], "timezone": self.ctx.tzname,
            "daily": "sunrise,sunset,daylight_duration", "forecast_days": 1})
        r.raise_for_status()
        d = r.json()["daily"]
        return {"sunrise": d["sunrise"][0], "sunset": d["sunset"][0], "daylight": d["daylight_duration"][0]}

    def draw(self, cv, box, d):
        x, y, w, h = box
        y2 = cv.title(box, 'Sun & moon')
        h -= y2 - y
        y = y2
        now = datetime.now(self.ctx.tz)
        phase = moon_phase(now)
        s = min(h - 4, 52)
        moon_phase_icon(cv.draw, phase, (x + w - s, y, s, s))
        f = font(16)
        fmt = lambda t: datetime.fromisoformat(t).strftime("%-I:%M %p")
        hrs = d["daylight"] / 3600
        lines = [f"Sunrise {fmt(d['sunrise'])}", f"Sunset {fmt(d['sunset'])}",
                 _NAMES[int((phase * 8) + 0.5) % 8]]
        for i, line in enumerate(lines):
            cv.text((x, y + i * 20), cv.fit(line, f, w - s - 8), f)
