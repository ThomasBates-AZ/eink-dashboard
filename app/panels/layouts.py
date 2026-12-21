"""Whole-screen layouts. Each one draws data that other panels fetch (see `uses`),
so pick them as a page's arrangement rather than as a panel in a spot."""
from datetime import date, datetime, timedelta

from ..canvas import BLACK, WHITE, font
from ..icons import describe, weather_icon
from .base import Panel, register
from .countdown import upcoming

DEG = "°"


def _t(dt):
    return dt.strftime("%-I:%M %p")


def _events_on(rows, day):
    return [r for r in (rows or []) if r["day"] == day]


@register
class TodayLayout(Panel):
    name = "layout_today"
    label = "Today timeline"
    layout_only = True
    needs_fetch = False
    uses = ("weather", "calendar")

    def draw(self, cv, box, _):
        x, y, w, h = box
        now = datetime.now(self.ctx.tz)
        left_w = 300
        cv.draw.line((x + left_w, y, x + left_w, y + h), fill=BLACK, width=2)
        self._weather(cv, (x + 14, y + 10, left_w - 28, h - 22), now)
        self._timeline(cv, (x + left_w + 16, y + 10, w - left_w - 30, h - 22), now)

    def _weather(self, cv, box, now):
        x, y, w, h = box
        top = cv.title(box, self.ctx.city.get("name", "Weather"), 17)
        d = self.peer("weather")
        if not d:
            cv.text((x, top), "Weather is loading…", font(16))
            return
        cur, daily = d["current"], d["daily"]
        icon = 74
        weather_icon(cv.draw, cur["weather_code"], (x, top + 6, icon, icon), night=not cur["is_day"])
        cv.text((x + icon + 10, top - 6), f"{round(cur['temperature_2m'])}{DEG}", font(92, "bold"))
        cy = top + 104
        cv.text((x, cy), cv.fit(describe(cur["weather_code"]), font(20, "semibold"), w), font(20, "semibold"))
        line = f"High {round(daily['temperature_2m_max'][0])}{DEG} · Low {round(daily['temperature_2m_min'][0])}{DEG}"
        rain = (daily.get("precipitation_probability_max") or [None])[0]
        if rain:
            line += f" · Rain {rain}%"
        cv.text((x, cy + 30), cv.fit(line, font(16), w), font(16))
        # the next few hours along the bottom
        hourly = d.get("hourly") or {}
        times = hourly.get("time") or []
        temps = hourly.get("temperature_2m") or []
        start = now.replace(minute=0, second=0, microsecond=0, tzinfo=None) + timedelta(hours=1)
        picks = []
        for i, t in enumerate(times):
            ts = datetime.fromisoformat(t)
            if ts >= start and (ts - start).seconds // 3600 % 2 == 0 and i < len(temps):
                picks.append((ts, temps[i]))
            if len(picks) == 5:
                break
        if picks:
            by = y + h - 46
            cv.draw.line((x, by, x + w, by), fill=BLACK, width=2)
            col = w / len(picks)
            for i, (ts, temp) in enumerate(picks):
                cx = x + col * i + col / 2
                cv.text((cx, by + 6), ts.strftime("%-I %p"), font(14, "semibold"), anchor="mt")
                cv.text((cx, by + 24), f"{round(temp)}{DEG}", font(18, "bold"), anchor="mt")

    def _timeline(self, cv, box, now):
        x, y, w, h = box
        top = cv.title(box, "Today", 17)
        rows = self.peer("calendar")
        today = now.date()
        c = self.s["calendar"]
        if not (c.get("username") and c.get("password")) and not c.get("ics_urls"):
            cv.text((x, top + 4), "Add your iCloud login in the web settings.", font(16))
            return
        events = _events_on(rows, today)
        foot_y = y + h - 26
        time_w = 84
        f_time, f_ev, f_sub = font(15, "bold"), font(20, "medium"), font(14)
        cy = top + 4
        drew_now = False
        shown = 0
        for r in events:
            if not drew_now and not r["all_day"]:
                cy = self._now_line(cv, x, cy, w, now)
                drew_now = True
            sub = r.get("location") or ""
            need = 30 + (18 if sub else 0) + 8
            if cy + need > foot_y - 10:
                more = len(events) - shown
                cv.text((x + time_w + 12, cy), f"+{more} more today", font(15, "semibold"))
                break
            cv.draw.line((x + time_w - 8, cy, x + time_w - 8, cy + need), fill=BLACK, width=2)
            cv.text((x, cy + 4), "All day" if r["all_day"] else _t(r["start"]), f_time)
            cv.text((x + time_w + 4, cy), cv.fit(r["title"], f_ev, w - time_w - 4), f_ev)
            if sub:
                cv.text((x + time_w + 4, cy + 27), cv.fit(sub, f_sub, w - time_w - 4), f_sub)
            cy += need
            shown += 1
        if not drew_now:
            cy = self._now_line(cv, x, cy, w, now)
            if not any(not r["all_day"] for r in events):
                cv.text((x + time_w + 4, cy), "Nothing else today", font(18))
        # footer: first thing tomorrow and the nearest countdown
        cv.draw.line((x, foot_y - 6, x + w, foot_y - 6), fill=BLACK, width=2)
        tmr = _events_on(rows, today + timedelta(days=1))
        if tmr:
            r = tmr[0]
            when = "All day" if r["all_day"] else _t(r["start"])
            fb = font(16, "bold")
            cv.text((x, foot_y), "Tomorrow", fb)
            lx = x + cv.text_width("Tomorrow ", fb)
            cv.text((lx, foot_y), cv.fit(f"{when} {r['title']}", font(16), w * 0.62 - (lx - x)), font(16))
        cds = upcoming(today, self.s.get("countdowns", []))
        if cds:
            it = cds[0]
            txt = f"Today: {it['label']}" if it["days"] == 0 else f"{it['days']} {'day' if it['days'] == 1 else 'days'} to {it['label']}"
            cv.text((x + w, foot_y), cv.fit(txt, font(16, "semibold"), w * 0.36), font(16, "semibold"), anchor="ra")

    def _now_line(self, cv, x, cy, w, now):
        f = font(14, "bold")
        label = _t(now)
        tw = cv.text_width(label, f) + 12
        cv.draw.rounded_rectangle((x, cy, x + tw, cy + 20), radius=4, fill=BLACK)
        cv.text((x + 6, cy + 10), label, f, fill=WHITE, anchor="lm")
        for dx in range(int(x + tw + 4), int(x + w), 10):
            cv.draw.line((dx, cy + 10, min(dx + 5, x + w), cy + 10), fill=BLACK, width=3)
        return cy + 30


@register
class WeekLayout(Panel):
    name = "layout_week"
    label = "Week ahead"
    layout_only = True
    needs_fetch = False
    uses = ("weather", "calendar")

    def draw(self, cv, box, _):
        x, y, w, h = box
        today = datetime.now(self.ctx.tz).date()
        rows = self.peer("calendar") or []
        wx = self.peer("weather")
        wdays = {}
        if wx:
            dl = wx["daily"]
            for i, t in enumerate(dl["time"]):
                wdays[date.fromisoformat(t)] = (dl["weather_code"][i], dl["temperature_2m_max"][i], dl["temperature_2m_min"][i])
        cds = {}
        for it in upcoming(today, self.s.get("countdowns", [])):
            cds.setdefault(it["when"], it["label"])
        col = w / 7
        for i in range(7):
            d = today + timedelta(days=i)
            cx = x + col * i
            fg = BLACK
            if i == 0:
                cv.draw.rectangle((cx, y, cx + col, y + h), fill=BLACK)
                fg = WHITE
            else:
                cv.draw.line((cx, y, cx, y + h), fill=BLACK, width=2)
            px, pw = cx + 9, col - 16
            cv.text((px, y + 8), d.strftime("%a"), font(15, "bold"), fill=fg)
            cv.text((px, y + 26), str(d.day), font(34, "bold"), fill=fg)
            cy = y + 68
            if d in wdays:
                code, hi, lo = wdays[d]
                if i == 0:
                    # icons are drawn black on white; give them a small white chip on the dark column
                    cv.draw.rounded_rectangle((px - 2, cy - 2, px + 30, cy + 30), radius=4, fill=WHITE)
                weather_icon(cv.draw, code, (px, cy, 28, 28))
                cv.text((px + 34, cy + 14), f"{round(hi)}/{round(lo)}", font(14, "semibold"), fill=fg, anchor="lm")
                cy += 38
            bottom = y + h - (40 if d in cds else 8)
            evs = _events_on(rows, d)
            for n, r in enumerate(evs):
                lines = cv.wrap(r["title"], font(14), pw - 8, 3)
                need = 17 + 17 * len(lines) + 6
                if cy + need > bottom:
                    cv.text((px, cy), f"+{len(evs) - n} more", font(13, "bold"), fill=fg)
                    break
                cv.draw.line((px, cy, px, cy + need - 6), fill=fg, width=3)
                cv.text((px + 7, cy), "All day" if r["all_day"] else _t(r["start"]), font(12, "bold"), fill=fg)
                for k, line in enumerate(lines):
                    cv.text((px + 7, cy + 16 + k * 17), line, font(14), fill=fg)
                cy += need
            if d in cds:
                cv.draw.line((px, y + h - 36, px + pw, y + h - 36), fill=fg, width=2)
                for k, line in enumerate(cv.wrap(cds[d], font(13, "bold"), pw, 2)):
                    cv.text((px, y + h - 32 + k * 15), line, font(13, "bold"), fill=fg)


@register
class TilesLayout(Panel):
    name = "layout_tiles"
    label = "Six tiles"
    layout_only = True
    needs_fetch = False
    uses = ("weather", "calendar", "sports", "packages", "todo", "air_quality")

    def _tiles(self, now):
        """Candidate tiles, most useful first: (label, big value, unit, line below)."""
        out = []
        today = now.date()
        wx = self.peer("weather")
        if wx:
            cur, dl = wx["current"], wx["daily"]
            out.append((self.ctx.city.get("name", "Weather").split(",")[0], f"{round(cur['temperature_2m'])}{DEG}", "",
                        f"{describe(cur['weather_code'])}, high {round(dl['temperature_2m_max'][0])}{DEG}"))
        cds = upcoming(today, self.s.get("countdowns", []))
        if cds:
            it = cds[0]
            sub = f"Then {cds[1]['label']} in {cds[1]['days']}" if len(cds) > 1 else it["when"].strftime("%A, %B %-d")
            out.append((it["label"], str(it["days"]), "day" if it["days"] == 1 else "days", sub))
        timed = [r for r in (self.peer("calendar") or []) if not r["all_day"]]
        if timed:
            nxt = timed[0]
            when = "Today" if nxt["day"] == today else nxt["day"].strftime("%A")
            out.append(("Next up", nxt["start"].strftime("%-I:%M"), nxt["start"].strftime("%p"),
                        f"{when}: {nxt['title']}"))
        for team in self.peer("sports") or []:
            g = team.get("last")
            if g and g.get("us") is not None:
                state = "Live" if g["state"] == "in" else ("Won" if g.get("won") else "Lost")
                out.append((team["name"], f"{g['us']}", f"–{g['them']}", f"{state}, {g['detail']} {g['vs']}".strip()))
                break
        pk = self.peer("packages")
        if pk:
            moving = [p for p in pk if p["code"] != 0]
            if moving:
                out.append(("Packages", str(len(moving)), "on the way", f"{moving[0]['name']}: {moving[0]['event']}"))
        todo = self.peer("todo")
        if todo:
            out.append((self.s.get("todo", {}).get("title") or "Shopping list", str(len(todo)),
                        "item" if len(todo) == 1 else "items", ", ".join(todo[:4])))
        aq = self.peer("air_quality")
        if aq:
            a = aq["aqi"]
            word = "Good" if a <= 50 else "Moderate" if a <= 100 else "Unhealthy for some" if a <= 150 else "Unhealthy"
            out.append(("Air quality", str(round(a)), "", f"{word}, UV max {round(aq['uv_max'])}", min(1, a / 200)))
        if wx:
            dl = wx["daily"]
            rise = datetime.fromisoformat(dl["sunrise"][0])
            sset = datetime.fromisoformat(dl["sunset"][0])
            out.append(("Sunset", sset.strftime("%-I:%M"), sset.strftime("%p"), f"Sunrise {rise.strftime('%-I:%M %p')}"))
        return out[:6]

    def draw(self, cv, box, _):
        x, y, w, h = box
        x, y, w, h = x + 14, y + 8, w - 28, h - 20
        tiles = self._tiles(datetime.now(self.ctx.tz))
        if not tiles:
            cv.text((x, y + 10), "Tiles appear as weather, countdowns and other sources load.", font(18))
            return
        cols, rws = 3, 2
        tw, th = w / cols, h / rws
        cv.draw.line((x, y + th, x + w, y + th), fill=BLACK, width=2)
        for c in (1, 2):
            cv.draw.line((x + tw * c, y, x + tw * c, y + h), fill=BLACK, width=2)
        for i, t in enumerate(tiles):
            label, big, unit, sub = t[:4]
            tx = x + (i % cols) * tw + (12 if i % cols else 0)
            ty = y + (i // cols) * th + 10
            inner = tw - 24
            cv.text((tx, ty), cv.fit(label, font(16, "bold"), inner), font(16, "bold"))
            bf = font(56, "bold")
            if cv.text_width(big, bf) > inner * 0.8:
                bf = font(40, "bold")
            cv.text((tx, ty + 24), big, bf)
            if unit:
                ux = tx + cv.text_width(big, bf) + 6
                cv.text((ux, ty + 24 + bf.size * 0.95), cv.fit(unit, font(20, "semibold"), tx + inner - ux),
                        font(20, "semibold"), anchor="ld")
            for k, line in enumerate(cv.wrap(sub, font(15), inner, 2)):
                cv.text((tx, ty + 92 + k * 19), line, font(15))
            if len(t) > 4:  # a meter for values with a scale
                by = ty + 140
                cv.draw.rectangle((tx, by, tx + inner, by + 12), outline=BLACK, width=2)
                cv.draw.rectangle((tx, by, tx + inner * t[4], by + 12), fill=BLACK)


@register
class CountdownLayout(Panel):
    name = "layout_countdown"
    label = "Big countdown"
    layout_only = True
    needs_fetch = False
    uses = ("cities",)

    def draw(self, cv, box, _):
        x, y, w, h = box
        today = datetime.now(self.ctx.tz).date()
        items = upcoming(today, self.s.get("countdowns", []))
        side_w = 250
        mx, mw = x + 30, w - side_w - 60
        cv.draw.line((x + w - side_w, y, x + w - side_w, y + h), fill=BLACK, width=2)
        if not items:
            cv.text((mx, y + h / 2), "Add countdowns in the web settings", font(22, "bold"), anchor="lm")
        else:
            it = items[0]
            if it["days"] == 0:
                big, line = "Today", it["label"]
            else:
                big = str(it["days"])
                line = f"{'day' if it['days'] == 1 else 'days'} until {it['label']}"
            bf = font(230, "bold")
            while cv.text_width(big, bf) > mw and bf.size > 60:
                bf = font(int(bf.size * 0.85), "bold")
            cv.text((mx - 6, y + 40), big, bf, anchor="lt")
            ly = y + 40 + bf.size * 0.78 + 30
            lines = cv.wrap(line, font(34, "bold"), mw, 2)
            for k, l in enumerate(lines):
                cv.text((mx, ly + k * 40), l, font(34, "bold"))
            cv.text((mx, ly + len(lines) * 40 + 4), it["when"].strftime("%A, %B %-d"), font(20))
        # side: the next few dates, then the temperature in each city
        sx, sw = x + w - side_w + 16, side_w - 30
        cy = cv.title((sx, y + 12, sw, 0), "Coming up", 17)
        for it in items[1:5]:
            cv.text((sx, cy + 22), cv.fit(it["label"], font(17), sw - 50), font(17), anchor="ld")
            cv.text((sx + sw, cy + 24), str(it["days"]), font(24, "bold"), anchor="rd")
            cy += 32
            cv.draw.line((sx, cy - 3, sx + sw, cy - 3), fill=BLACK, width=1)
        if len(items) <= 1:
            cv.text((sx, cy), "Nothing else yet", font(16))
            cy += 24
        cities = self.peer("cities") or []
        if cities:
            cy = cv.title((sx, cy + 18, sw, 0), "Now", 17)
            for c in cities[:3]:
                if cy + 32 > y + h:
                    break
                cv.text((sx, cy + 22), cv.fit(c["name"].split(",")[0], font(17), sw - 60), font(17), anchor="ld")
                cv.text((sx + sw, cy + 24), f"{round(c['current']['temperature_2m'])}{DEG}", font(24, "bold"), anchor="rd")
                cy += 32
                cv.draw.line((sx, cy - 3, sx + sw, cy - 3), fill=BLACK, width=1)
