"""Last result and next game for your teams, from ESPN's public (unofficial) scoreboard data."""
from datetime import datetime

import requests

from ..canvas import BLACK, WHITE, font
from .base import Panel, register

HOSTS = ["https://site.api.espn.com", "https://site.web.api.espn.com"]

# league key -> ESPN path
LEAGUES = {
    "nba": "basketball/nba", "wnba": "basketball/wnba", "nfl": "football/nfl", "mlb": "baseball/mlb",
    "nhl": "hockey/nhl", "mls": "soccer/usa.1", "ncaaf": "football/college-football",
    "ncaam": "basketball/mens-college-basketball", "ncaaw": "basketball/womens-college-basketball",
}


def _get(path):
    last = None
    for host in HOSTS:
        try:
            r = requests.get(host + path, timeout=15, headers={"User-Agent": "Mozilla/5.0"})
            r.raise_for_status()
            return r.json()
        except requests.RequestException as e:
            last = e
    raise last


def _score(c):
    s = c.get("score")
    if isinstance(s, dict):
        return s.get("displayValue") or str(int(s.get("value", 0)))
    return s or ""


def _summarize(ev, team_id, tz):
    comp = (ev.get("competitions") or [{}])[0]
    status = (comp.get("status") or ev.get("status") or {}).get("type", {})
    teams = comp.get("competitors", [])
    us = next((c for c in teams if str(c.get("team", {}).get("id")) == str(team_id)), None)
    them = next((c for c in teams if c is not us), None)
    if not us or not them:
        return None
    opp = them.get("team", {}).get("shortDisplayName") or them.get("team", {}).get("abbreviation", "?")
    when = datetime.fromisoformat(ev["date"].replace("Z", "+00:00")).astimezone(tz)
    return {
        "state": status.get("state"),  # pre / in / post
        "detail": status.get("shortDetail", ""),
        "vs": ("vs " if us.get("homeAway") == "home" else "@ ") + opp,
        "us": _score(us), "them": _score(them),
        "won": us.get("winner"), "when": when.isoformat(),
    }


@register
class Sports(Panel):
    name = "sports"
    label = "Sports scores"
    default_ttl = 600

    def fetch(self):
        out = []
        for t in self.s["sports"].get("teams", []):
            league = LEAGUES.get(t.get("league"))
            if not league or not t.get("team"):
                continue
            row = {"name": t.get("name") or t["team"].upper(), "last": None, "next": None, "record": ""}
            try:
                info = _get(f"/apis/site/v2/sports/{league}/teams/{t['team'].lower()}").get("team", {})
                tid = info.get("id")
                row["name"] = t.get("name") or info.get("shortDisplayName") or row["name"]
                rec = (info.get("record", {}).get("items") or [{}])[0].get("summary", "")
                row["record"] = rec
                events = _get(f"/apis/site/v2/sports/{league}/teams/{tid}/schedule").get("events", [])
                games = [g for g in (_summarize(e, tid, self.ctx.tz) for e in events) if g]
                done = [g for g in games if g["state"] == "post"]
                live = [g for g in games if g["state"] == "in"]
                upcoming = [g for g in games if g["state"] == "pre"]
                row["last"] = live[0] if live else (done[-1] if done else None)
                row["next"] = upcoming[0] if upcoming else None
            except Exception as e:
                row["error"] = str(e)[:80]
            out.append(row)
        if not out:
            raise RuntimeError("Add teams in the web settings")
        return out

    def draw(self, cv, box, rows):
        x, y, w, h = box
        y2 = cv.title(box, "Scores")
        h -= y2 - y
        y = y2
        rh = max(40, min(56, h / max(1, len(rows))))
        nf, sf, small = font(17, "bold"), font(16, "semibold"), font(14)
        for i, r in enumerate(rows):
            ry = y + i * rh
            if ry + 38 > y + h + 2:
                break
            name = r["name"] + (f"  {r['record']}" if r.get("record") else "")
            cv.text((x, ry), cv.fit(name, nf, w * 0.5), nf)
            g = r.get("last")
            if g:
                if g["state"] == "in":
                    tag, tf = "LIVE", True
                else:
                    tag, tf = ("W" if g["won"] else "L"), bool(g["won"])
                line = f"{g['us']}-{g['them']} {g['vs']}"
                tw = cv.text_width(tag, font(14, "bold")) + 10
                tx = x + w - cv.text_width(line, sf) - tw - 6
                cv.draw.rounded_rectangle((tx, ry + 1, tx + tw, ry + 19), radius=3,
                                          fill=BLACK if tf else None, outline=BLACK, width=2)
                cv.text((tx + tw / 2, ry + 10), tag, font(14, "bold"), fill=WHITE if tf else BLACK, anchor="mm")
                cv.text((x + w, ry), line, sf, anchor="ra")
                if g["state"] == "in":
                    cv.text((x + w, ry + 20), g["detail"], small, anchor="ra")
            n = r.get("next")
            if n and not (g and g["state"] == "in"):
                when = datetime.fromisoformat(n["when"])
                today = datetime.now(self.ctx.tz).date()
                day = "Today" if when.date() == today else when.strftime("%a %b %-d")
                cv.text((x, ry + 20), cv.fit(f"Next: {n['vs']}, {day} {when:%-I:%M %p}", small, w), small)
            elif r.get("error") and not g:
                cv.text((x, ry + 20), "couldn't load", small)
