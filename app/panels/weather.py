"""Current conditions and a short daily forecast from Open-Meteo (free, no API key)."""
from datetime import date

import requests

from ..canvas import BLACK, WHITE, font
from ..icons import weather_icon, describe
from .base import Panel, register

URL = "https://api.open-meteo.com/v1/forecast"


@register
class Weather(Panel):
    name = "weather"
    label = "Weather (first city)"
    default_ttl = 1800

    def fetch(self):
        loc = self.ctx.city
        units = self.s.get("units", "fahrenheit")
        r = requests.get(URL, timeout=15, params={
            "latitude": loc["latitude"], "longitude": loc["longitude"],
            "timezone": self.ctx.tzname,
            "temperature_unit": units,
            "wind_speed_unit": "mph" if units == "fahrenheit" else "kmh",
            "current": "temperature_2m,apparent_temperature,relative_humidity_2m,weather_code,is_day,wind_speed_10m",
            "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,sunrise,sunset,uv_index_max",
            "hourly": "temperature_2m,weather_code",
            "forecast_days": 6,
        })
        r.raise_for_status()
        return r.json()

    def draw(self, cv, box, d):
        x, y, w, h = box
        y2 = cv.title(box, self.ctx.city.get("name", "Weather"))
        h -= y2 - y
        y = y2
        cur, daily = d["current"], d["daily"]
        deg = "°"
        icon = min(96, int(h * 0.45))
        weather_icon(cv.draw, cur["weather_code"], (x, y, icon, icon), night=not cur["is_day"])
        tx = x + icon + 12
        big = font(int(icon * 0.62), "bold")
        cv.text((tx, y - 4), f"{round(cur['temperature_2m'])}{deg}", big)
        f = font(16)
        cv.text((tx, y + icon * 0.66), cv.fit(describe(cur["weather_code"]), font(16, "semibold"), w - icon - 12), font(16, "semibold"))
        line = f"H {round(daily['temperature_2m_max'][0])}{deg}  L {round(daily['temperature_2m_min'][0])}{deg}"
        if daily.get("precipitation_probability_max", [None])[0]:
            line += f"  Rain {daily['precipitation_probability_max'][0]}%"
        cy = y + icon + 8
        cv.text((x, cy), cv.fit(line, f, w), f)
        cy += 21
        cv.text((x, cy), cv.fit(f"Feels {round(cur['apparent_temperature'])}{deg} · Wind {round(cur['wind_speed_10m'])} · Hum {cur['relative_humidity_2m']}%", font(14), w), font(14))
        cy += 26

        days = int(self.s["weather"].get("forecast_days", 4))
        remaining = y + h - cy
        if days <= 0 or remaining < 60:
            return
        col = w / days
        ic = int(min(col * 0.55, remaining - 44))
        for i in range(days):
            idx = i + 1
            if idx >= len(daily["time"]):
                break
            cx = x + col * i + col / 2
            day = date.fromisoformat(daily["time"][idx]).strftime("%a")
            cv.text((cx, cy), day, font(14, "semibold"), anchor="mt")
            weather_icon(cv.draw, daily["weather_code"][idx], (cx - ic / 2, cy + 18, ic, ic))
            hl = f"{round(daily['temperature_2m_max'][idx])}/{round(daily['temperature_2m_min'][idx])}"
            cv.text((cx, cy + 22 + ic), hl, font(14), anchor="mt")
