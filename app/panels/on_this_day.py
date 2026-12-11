"""One "on this day in history" event from Wikipedia, chosen fresh each day."""
import random
from datetime import datetime

import requests

from ..canvas import font
from .base import Panel, register


@register
class OnThisDay(Panel):
    name = "on_this_day"
    label = "On this day in history"
    default_ttl = 6 * 3600

    def fetch(self):
        now = datetime.now(self.ctx.tz)
        r = requests.get(
            f"https://api.wikimedia.org/feed/v1/wikipedia/en/onthisday/selected/{now:%m}/{now:%d}",
            timeout=15, headers={"User-Agent": "eink-dashboard/1.0"})
        r.raise_for_status()
        events = r.json().get("selected", [])
        rnd = random.Random(now.strftime("%Y%m%d"))
        ev = rnd.choice(events) if events else None
        return {"year": ev["year"], "text": ev["text"]} if ev else None

    def draw(self, cv, box, d):
        x, y, w, h = box
        y2 = cv.title(box, 'On this day')
        h -= y2 - y
        y = y2
        if not d:
            return
        f = font(15)
        lines = cv.wrap(f"{d['year']}: {d['text']}", f, w, max(1, int(h // 19)))
        for i, line in enumerate(lines):
            cv.text((x, y + i * 19), line, f)
