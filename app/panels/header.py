"""Top strip: today's date, and optionally battery / Wi-Fi / last-updated time."""
from datetime import datetime

from ..canvas import BLACK, WHITE, font
from .base import Panel, register


@register
class Header(Panel):
    name = "header"
    label = "Date header"
    needs_fetch = False

    def draw(self, cv, box, data):
        x, y, w, h = box
        now = datetime.now(self.ctx.tz)
        cv.draw.rectangle((x, y, x + w, y + h), fill=BLACK)
        f = font(int(h * 0.55), "bold")
        cv.text((x + 14, y + h / 2), now.strftime("%A, %B %-d"), f, fill=WHITE, anchor="lm")

        right = x + w - 14
        small = font(16, "medium")
        n = getattr(self.ctx, "page_count", 1)
        if n > 1:
            # page indicator: one dot per page, filled for the current one
            r, gap = 5, 16
            cur = getattr(self.ctx, "page_index", 0)
            for i in range(n - 1, -1, -1):
                cx = right - r
                cy = y + h / 2
                if i == cur:
                    cv.draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=WHITE)
                else:
                    cv.draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=WHITE, width=2)
                right -= gap
            right -= 10
        dev = self.ctx.device or {}
        if self.s["display"].get("show_battery", True) and dev.get("battery_pct") is not None:
            pct = dev["battery_pct"]
            bw, bh = 34, 16
            bx, by = right - bw, y + (h - bh) / 2
            cv.draw.rectangle((bx, by, bx + bw - 4, by + bh), outline=WHITE, width=2)
            cv.draw.rectangle((bx + bw - 4, by + 4, bx + bw, by + bh - 4), fill=WHITE)
            fill_w = max(0, int((bw - 10) * pct / 100))
            cv.draw.rectangle((bx + 3, by + 3, bx + 3 + fill_w, by + bh - 3), fill=WHITE)
            right = bx - 8
            label = f"{pct}%"
            cv.text((right, y + h / 2), label, small, fill=WHITE, anchor="rm")
            right -= cv.text_width(label, small) + 16
        if self.s["display"].get("show_updated", False):
            label = "Updated " + now.strftime("%-I:%M %p")
            cv.text((right, y + h / 2), label, small, fill=WHITE, anchor="rm")
