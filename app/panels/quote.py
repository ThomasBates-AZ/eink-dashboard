"""A line of text that changes daily, from a list in config.yaml."""
from datetime import datetime

from ..canvas import font
from .base import Panel, register


@register
class Quote(Panel):
    name = "quote"
    label = "Quote of the day"
    needs_fetch = False

    def draw(self, cv, box, _):
        x, y, w, h = box
        quotes = self.s.get("quotes") or ["Make today count."]
        day = datetime.now(self.ctx.tz).toordinal()
        q = quotes[day % len(quotes)]
        f = font(18, "medium")
        lh = cv.line_height(f)
        lines = cv.wrap(q, f, w, max(1, int(h // lh)))
        top = y + (h - lh * len(lines)) / 2
        for i, line in enumerate(lines):
            cv.text((x + w / 2, top + i * lh), line, f, anchor="ma")
