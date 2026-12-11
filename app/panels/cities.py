"""Compact current weather for every city in settings (handy for family in other places)."""
import requests

from ..canvas import font
from ..icons import weather_icon
from .base import Panel, register


@register
class Cities(Panel):
    name = "cities"
    label = "Weather in all cities"
    default_ttl = 1800

    def fetch(self):
        cities = self.s.get("cities", [])
        if not cities:
            return []
        r = requests.get("https://api.open-meteo.com/v1/forecast", timeout=15, params={
            "latitude": ",".join(str(c["latitude"]) for c in cities),
            "longitude": ",".join(str(c["longitude"]) for c in cities),
            "timezone": "auto", "temperature_unit": self.s.get("units", "fahrenheit"),
            "current": "temperature_2m,weather_code,is_day",
            "daily": "temperature_2m_max,temperature_2m_min", "forecast_days": 1})
        r.raise_for_status()
        j = r.json()
        if isinstance(j, dict):
            j = [j]
        return [{"name": c["name"], **d} for c, d in zip(cities, j)]

    def draw(self, cv, box, rows):
        x, y, w, h = box
        y2 = cv.title(box, "Cities")
        h -= y2 - y
        y = y2
        if not rows:
            cv.text((x, y), "Add cities in the web settings", font(15))
            return
        rh = max(26, min(40, h / len(rows)))
        f, fb = font(16), font(18, "bold")
        for i, r in enumerate(rows):
            ry = y + i * rh
            if ry + rh > y + h + 2:
                break
            ic = int(rh - 6)
            weather_icon(cv.draw, r["current"]["weather_code"], (x, ry, ic, ic), night=not r["current"]["is_day"])
            temp = f"{round(r['current']['temperature_2m'])}°"
            hl = f"{round(r['daily']['temperature_2m_max'][0])}/{round(r['daily']['temperature_2m_min'][0])}"
            right = x + w
            cv.text((right, ry + ic / 2), hl, font(14), anchor="rm")
            right -= cv.text_width(hl, font(14)) + 10
            cv.text((right, ry + ic / 2), temp, fb, anchor="rm")
            right -= cv.text_width(temp, fb) + 10
            name = r["name"].split(",")[0]
            cv.text((x + ic + 8, ry + ic / 2), cv.fit(name, f, right - x - ic - 8), f, anchor="lm")
