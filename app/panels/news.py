"""Headlines from RSS/Atom feeds."""
import feedparser
import requests

from ..canvas import font
from .base import Panel, friendly_error, register



@register
class News(Panel):
    name = "news"
    label = "News headlines"
    default_ttl = 1800

    def fetch(self):
        per = int(self.s["news"].get("per_feed", 3))
        items, errors = [], []
        feeds = [f for f in self.s["news"].get("feeds", []) if f.get("enabled", True) and f.get("url")]
        lists = []
        for f in feeds:
            try:
                r = requests.get(f["url"], timeout=15, headers={"User-Agent": "Mozilla/5.0 eink-dashboard"})
                r.raise_for_status()
                parsed = feedparser.parse(r.content)
                titles = [e.get("title", "").strip() for e in parsed.entries[:per] if e.get("title")]
                if "news.google.com" in f["url"]:  # Google News appends " - Source"
                    titles = [t.rsplit(" - ", 1)[0] for t in titles]
                lists.append([(f.get("name", ""), t) for t in titles])
            except Exception as e:
                errors.append(f"{f.get('name')}: {friendly_error(e)}")
        # interleave so every source gets a turn near the top
        for i in range(per):
            for lst in lists:
                if i < len(lst):
                    items.append(lst[i])
        if not items and errors:
            raise RuntimeError("; ".join(errors))
        return items

    def draw(self, cv, box, items):
        x, y, w, h = box
        y2 = cv.title(box, 'Headlines')
        h -= y2 - y
        y = y2
        f = font(16)
        src_f = font(12, "bold")
        lh = cv.line_height(f) + 1
        cy, bottom = y, y + h
        tag_w = max([cv.text_width(s, src_f) for s, _ in items] or [0]) + 10
        for src, title in items:
            lines = cv.wrap(title, f, w - tag_w, int(self.s["news"].get("max_lines", 2)))
            need = lh * len(lines) + 6
            if cy + need > bottom:
                break
            cv.draw.rounded_rectangle((x, cy + 2, x + tag_w - 6, cy + 17), radius=3, outline=0, width=1)
            cv.text((x + (tag_w - 6) / 2, cy + 10), src, src_f, anchor="mm")
            for i, line in enumerate(lines):
                cv.text((x + tag_w, cy + i * lh), line, f)
            cy += need
