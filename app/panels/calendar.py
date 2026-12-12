"""Upcoming events from iCloud (CalDAV with an app-specific password) and optional ICS links.
Settings come from the Calendar section of the web UI."""
from datetime import date, datetime, time, timedelta

import icalendar
import recurring_ical_events
import requests

from ..canvas import BLACK, WHITE, font
from .base import Panel, register


def _to_local(v, tz):
    """Returns (datetime_local, all_day)."""
    if isinstance(v, datetime):
        if v.tzinfo is None:
            v = v.replace(tzinfo=tz)
        return v.astimezone(tz), False
    return datetime.combine(v, time.min, tzinfo=tz), True


@register
class Calendar(Panel):
    name = "calendar"
    label = "Calendar"
    default_ttl = 600

    def _caldav_events(self, src, start, end):
        import caldav
        client = caldav.DAVClient(url=src.get("url", "https://caldav.icloud.com"),
                                  username=src["username"], password=src["password"])
        wanted = {n.lower() for n in src.get("calendars", [])}
        out = []
        for cal in client.principal().calendars():
            if wanted and (cal.name or "").lower() not in wanted:
                continue
            for res in cal.search(start=start, end=end, event=True, expand=False):
                out.append(res.icalendar_instance)
        return out

    def _ics_events(self, src):
        url = src["url"].replace("webcal://", "https://", 1)
        r = requests.get(url, timeout=20)
        r.raise_for_status()
        return [icalendar.Calendar.from_ical(r.content)]

    def fetch(self):
        tz = self.ctx.tz
        today = datetime.now(tz).replace(hour=0, minute=0, second=0, microsecond=0)
        end = today + timedelta(days=int(self.s["calendar"].get("days", 7)))
        events = []
        c = self.s["calendar"]
        cals = []
        if c.get("username") and c.get("password"):
            cals += self._caldav_events(c, today, end)
        for u in c.get("ics_urls", []):
            if u.strip():
                cals += self._ics_events({"url": u.strip()})
        for cal in cals:
            for ev in recurring_ical_events.of(cal).between(today, end):
                s, all_day = _to_local(ev.get("DTSTART").dt, tz)
                e_raw = ev.get("DTEND")
                e = _to_local(e_raw.dt, tz)[0] if e_raw else s
                if not all_day and e <= datetime.now(tz) :
                    continue
                events.append({
                    "title": str(ev.get("SUMMARY", "(no title)")),
                    "start": s, "end": e, "all_day": all_day,
                    "location": str(ev.get("LOCATION", "") or ""),
                })
        # de-duplicate (same event in two calendars) and expand multi-day all-day events
        seen, rows = set(), []
        for ev in events:
            days = [ev["start"].date()]
            if ev["all_day"]:
                d = ev["start"].date() + timedelta(days=1)
                while d < ev["end"].date():
                    days.append(d)
                    d += timedelta(days=1)
            for d in days:
                if d < today.date() or d >= end.date():
                    continue
                key = (ev["title"], d, ev["all_day"], ev["start"].time())
                if key in seen:
                    continue
                seen.add(key)
                rows.append({**ev, "day": d})
        rows.sort(key=lambda r: (r["day"], not r["all_day"], r["start"]))
        return rows

    def draw(self, cv, box, rows):
        x, y, w, h = box
        y2 = cv.title(box, 'Calendar')
        h -= y2 - y
        y = y2
        bottom = y + h
        today = datetime.now(self.ctx.tz).date()
        f_day = font(16, "bold")
        f_time = font(15, "semibold")
        f_ev = font(17)
        lh = cv.line_height(f_ev) + 3
        time_col = cv.text_width("12:00 PM", f_time) + 12

        c = self.s["calendar"]
        if not (c.get("username") and c.get("password")) and not c.get("ics_urls"):
            for i, line in enumerate(cv.wrap("Add your iCloud login in the web settings to show the calendar.", font(16), w, 3)):
                cv.text((x, y + 4 + i * 20), line, font(16))
            return
        if not rows:
            cv.text((x, y + 4), "Nothing scheduled", font(18))
            return
        # wide boxes (e.g. full screen) flow into two columns
        cols = 2 if w >= 500 else 1
        gap = 24
        col_w = (w - gap * (cols - 1)) / cols
        col, cx = 0, x
        cur_day, cy = None, y
        hidden = 0
        for i, r in enumerate(rows):
            need = lh + (26 if r["day"] != cur_day else 0)
            last_col = col == cols - 1
            if cy + need > bottom - (18 if (i < len(rows) - 1 and last_col) else 0):
                if last_col:
                    hidden = len(rows) - i
                    break
                col += 1
                cx = x + col * (col_w + gap)
                cy, cur_day = y, None  # repeat the day heading at the top of the new column
                cv.draw.line((cx - gap / 2, y, cx - gap / 2, bottom), fill=BLACK, width=1)
            if r["day"] != cur_day:
                cur_day = r["day"]
                if r["day"] == today:
                    label = "Today"
                elif r["day"] == today + timedelta(days=1):
                    label = "Tomorrow"
                else:
                    label = r["day"].strftime("%A, %b %-d")
                if r["day"] == today:
                    tw = cv.text_width(label, f_day)
                    cv.draw.rounded_rectangle((cx, cy, cx + tw + 14, cy + 21), radius=4, fill=BLACK)
                    cv.text((cx + 7, cy + 2), label, f_day, fill=WHITE)
                else:
                    cv.text((cx, cy + 2), label, f_day)
                cy += 26
            t = "All day" if r["all_day"] else r["start"].strftime("%-I:%M %p")
            cv.text((cx + 4, cy + 1), t, f_time)
            cv.text((cx + 4 + time_col, cy), cv.fit(r["title"], f_ev, col_w - time_col - 4), f_ev)
            cy += lh
        if hidden:
            cx = x + (cols - 1) * (col_w + gap)
            cv.text((cx + 4, bottom - 16), f"+{hidden} more", font(14, "semibold"))
