"""Simple vector weather and moon icons drawn with Pillow, so no icon font is needed."""
import math

BLACK, WHITE = 0, 255

_WMO = {
    0: "Clear", 1: "Mostly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Fog", 48: "Freezing fog",
    51: "Light drizzle", 53: "Drizzle", 55: "Heavy drizzle", 56: "Freezing drizzle", 57: "Freezing drizzle",
    61: "Light rain", 63: "Rain", 65: "Heavy rain", 66: "Freezing rain", 67: "Freezing rain",
    71: "Light snow", 73: "Snow", 75: "Heavy snow", 77: "Snow grains",
    80: "Light showers", 81: "Showers", 82: "Heavy showers", 85: "Snow showers", 86: "Snow showers",
    95: "Thunderstorm", 96: "Thunderstorm, hail", 99: "Thunderstorm, hail",
}


def describe(code):
    return _WMO.get(int(code), "—")


def _sun(d, cx, cy, r):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=BLACK, width=max(2, int(r / 5)))
    for i in range(8):
        a = math.pi / 4 * i
        r1, r2 = r * 1.4, r * 1.9
        d.line((cx + r1 * math.cos(a), cy + r1 * math.sin(a), cx + r2 * math.cos(a), cy + r2 * math.sin(a)),
               fill=BLACK, width=max(2, int(r / 5)))


def _moon(d, cx, cy, r):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=BLACK)
    o = r * 0.55
    d.ellipse((cx - r + o, cy - r - o * 0.4, cx + r + o, cy + r - o * 0.4), fill=WHITE)


def _cloud(d, x, y, w, h, fill=WHITE):
    lw = max(2, int(w / 22))
    parts = [
        (x + w * 0.05, y + h * 0.45, x + w * 0.45, y + h * 0.95),
        (x + w * 0.25, y + h * 0.1, x + w * 0.70, y + h * 0.80),
        (x + w * 0.55, y + h * 0.35, x + w * 0.95, y + h * 0.95),
    ]
    for p in parts:
        d.ellipse(p, fill=BLACK)
    d.rectangle((x + w * 0.25, y + h * 0.6, x + w * 0.75, y + h * 0.95), fill=BLACK)
    for (a, b, c, e) in parts:
        d.ellipse((a + lw, b + lw, c - lw, e - lw), fill=fill)
    d.rectangle((x + w * 0.25, y + h * 0.6 + lw, x + w * 0.75, y + h * 0.95 - lw), fill=fill)


def weather_icon(d, code, box, night=False):
    x, y, w, h = box
    code = int(code)
    s = min(w, h)
    x, y = x + (w - s) / 2, y + (h - s) / 2
    lw = max(2, int(s / 20))
    if code in (0, 1):
        (_moon if night else _sun)(d, x + s / 2, y + s / 2, s * 0.24)
        return
    if code == 2:
        (_moon if night else _sun)(d, x + s * 0.62, y + s * 0.32, s * 0.15)
        _cloud(d, x, y + s * 0.25, s * 0.8, s * 0.55)
        return
    if code in (45, 48):
        _cloud(d, x + s * 0.1, y, s * 0.8, s * 0.5)
        for i in range(3):
            yy = y + s * (0.62 + i * 0.13)
            d.line((x + s * 0.1, yy, x + s * 0.9, yy), fill=BLACK, width=lw)
        return
    _cloud(d, x + s * 0.05, y + s * 0.05, s * 0.9, s * 0.6)
    if code == 3:
        return
    base = y + s * 0.7
    if code in (71, 73, 75, 77, 85, 86):
        for i in range(3):
            cx, cy, r = x + s * (0.28 + i * 0.22), base + s * (0.08 if i % 2 else 0.14), s * 0.06
            for a in range(3):
                ang = math.pi / 3 * a
                d.line((cx - r * math.cos(ang), cy - r * math.sin(ang), cx + r * math.cos(ang), cy + r * math.sin(ang)),
                       fill=BLACK, width=max(1, lw // 2 + 1))
        return
    if code >= 95:
        pts = [(x + s * 0.55, base - s * 0.02), (x + s * 0.40, base + s * 0.16), (x + s * 0.52, base + s * 0.16),
               (x + s * 0.42, base + s * 0.30), (x + s * 0.64, base + s * 0.10), (x + s * 0.52, base + s * 0.10)]
        d.polygon(pts, fill=BLACK)
        return
    drops = 2 if code in (51, 53, 56, 61, 80) else 3
    for i in range(drops):
        dx = x + s * (0.30 + i * 0.2)
        d.line((dx, base, dx - s * 0.06, base + s * 0.2), fill=BLACK, width=lw)


def moon_phase_icon(d, phase, box):
    """phase: 0=new, 0.5=full, 1=new. Draws a lit portion on a white disc."""
    x, y, w, h = box
    s = min(w, h)
    r = s / 2
    cx, cy = x + w / 2, y + h / 2
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=BLACK)
    # draw the illuminated part row by row
    k = math.cos(phase * 2 * math.pi)  # 1 new, -1 full
    for row in range(int(-r), int(r) + 1):
        half = math.sqrt(max(0, r * r - row * row))
        term = half * k
        if phase < 0.5:   # waxing: right side lit
            x0, x1 = cx + term, cx + half
        else:             # waning: left side lit
            x0, x1 = cx - half, cx - term
        if x1 > x0:
            d.line((x0, cy + row, x1, cy + row), fill=WHITE)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=BLACK, width=2)
