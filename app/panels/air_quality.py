"""US AQI and UV index from the Open-Meteo air quality API."""
import requests

from ..canvas import font
from .base import Panel, register


def aqi_label(v):
    for limit, name in [(50, "Good"), (100, "Moderate"), (150, "Unhealthy (sensitive)"),
                        (200, "Unhealthy"), (300, "Very unhealthy")]:
        if v <= limit:
            return name
    return "Hazardous"


def uv_label(v):
    for limit, name in [(2, "Low"), (5, "Moderate"), (7, "High"), (10, "Very high")]:
        if v < limit + 1:
            return name
    return "Extreme"


@register
class AirQuality(Panel):
    name = "air_quality"
    label = "Air quality and UV"
    default_ttl = 3600

    def fetch(self):
        loc = self.ctx.city
        r = requests.get("https://air-quality-api.open-meteo.com/v1/air-quality", timeout=15, params={
            "latitude": loc["latitude"], "longitude": loc["longitude"], "timezone": self.ctx.tzname,
            "current": "us_aqi,uv_index", "hourly": "uv_index", "forecast_days": 1})
        r.raise_for_status()
        j = r.json()
        return {"aqi": j["current"]["us_aqi"], "uv_now": j["current"]["uv_index"],
                "uv_max": max(v for v in j["hourly"]["uv_index"] if v is not None)}

    def draw(self, cv, box, d):
        x, y, w, h = box
        y2 = cv.title(box, 'Air & UV')
        h -= y2 - y
        y = y2
        half = w / 2
        for i, (label, val, desc) in enumerate([
            ("AQI", round(d["aqi"]), aqi_label(d["aqi"])),
            ("UV max", round(d["uv_max"]), uv_label(d["uv_max"])),
        ]):
            cx = x + i * half
            cv.text((cx, y), label, font(13, "semibold"))
            cv.text((cx, y + 16), str(val), font(28, "bold"))
            cv.text((cx, y + 50), cv.fit(desc, font(13), half - 6), font(13))
