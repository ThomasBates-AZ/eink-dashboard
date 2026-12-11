"""Days until upcoming dates, edited in the web settings."""
from datetime import date, datetime

from ..canvas import BLACK, WHITE, font
from .base import Panel, register


def next_occurrence(item, today):
    d = date.fromisoformat(item["date"])
    if item.get("annual"):
        try:
            d = d.replace(year=today.year)
        except ValueError:  # Feb 29
            d = d.replace(year=today.year, day=28)
        if d < today:
            d = d.replace(year=today.year + 1)
    return d


def upcoming(today, items):
    out = []
    for it in items:
        if not it.get("enabled", True):
            continue
        try:
            d = next_occurrence(it, today)
        except (KeyError, ValueError):
            continue
        if d < today:
            continue
        out.append({**it, "when": d, "days": (d - today).days})
    out.sort(key=lambda i: i["days"])
    return out


@register
class Countdown(Panel):
    name = "countdown"
    label = "Countdowns"
    needs_fetch = False

    def draw(self, cv, box, _):
        x, y, w, h = box
        y2 = cv.title(box, 'Countdown')
        h -= y2 - y
        y = y2
        today = datetime.now(self.ctx.tz).date()
        items = upcoming(today, self.s.get("countdowns", []))[: int(self.s["countdown"].get("max_items", 3))]
        if not items:
            cv.text((x, y + 4), "Add dates in the web settings", font(16))
            return
        row_h = min(56, h / len(items))
        compact = row_h < 40
        num_f = font(int(row_h * (0.8 if compact else 0.62)), "bold")
        num_w = cv.text_width("888", num_f) + 10
        label_f = font(int(min(17, row_h * 0.62)), "semibold")
        for i, it in enumerate(items):
            ry = y + i * row_h
            mid = ry + row_h / 2
            if it["days"] == 0:
                cv.draw.rounded_rectangle((x, ry + 1, x + w, ry + row_h - 2), radius=5, fill=BLACK)
                f = font(int(min(20, row_h * 0.6)), "bold")
                cv.text((x + w / 2, mid), cv.fit(f"Today: {it['label']}", f, w - 12), f, fill=WHITE, anchor="mm")
                continue
            cv.text((x + num_w - 10, mid), str(it["days"]), num_f, anchor="rm")
            if compact:
                unit = "day" if it["days"] == 1 else "days"
                uf = font(12)
                cv.text((x + num_w, mid), unit, uf, anchor="lm")
                lx = x + num_w + cv.text_width("days", uf) + 8
                cv.text((lx, mid), cv.fit(it["label"], label_f, x + w - lx), label_f, anchor="lm")
            else:
                unit = "day until" if it["days"] == 1 else "days until"
                cv.text((x + num_w, mid - 2), unit, font(13), anchor="ld")
                cv.text((x + num_w, mid), cv.fit(it["label"], label_f, w - num_w), label_f, anchor="la")
