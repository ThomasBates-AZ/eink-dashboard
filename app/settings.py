"""All user settings live in /data/settings.json and are edited from the web UI.

On first start the defaults below are written out. Env vars ICLOUD_USERNAME and
ICLOUD_APP_PASSWORD, if set, pre-fill the calendar login on first start only.
"""
import copy
import os
from pathlib import Path

DATA_DIR = Path(os.environ.get("DATA_DIR", "/data"))

DEFAULTS = {
    "timezone": "America/Phoenix",
    "units": "fahrenheit",
    "display": {
        "refresh_minutes": 15,
        "quiet_hours": {"enabled": True, "start": "23:00", "end": "05:30"},
        "show_battery": True,
        "show_updated": False,
        "font": "inter",
        "bolder": True,       # one weight heavier: thin strokes break up on 1-bit e-paper
        "grayscale": False,   # 4 shades of gray: smoother text
        "width": 800,
        "height": 480,
    },
    "cities": [
        {"name": "Phoenix, AZ", "latitude": 33.4484, "longitude": -112.074},
    ],
    "calendar": {
        "url": "https://caldav.icloud.com",
        "username": "",
        "password": "",
        "calendars": [],      # names to show; empty = all
        "days": 7,
        "ics_urls": [],       # optional extra public/ICS calendars
    },
    "news": {
        "feeds": [
            {"name": "AP", "url": "https://news.google.com/rss/search?q=when:24h+allinurl:apnews.com&hl=en-US&gl=US&ceid=US:en", "enabled": True},
            {"name": "NPR", "url": "https://feeds.npr.org/1001/rss.xml", "enabled": True},
            {"name": "AZ", "url": "https://www.azfamily.com/arc/outboundfeeds/rss/?outputType=xml", "enabled": True},
        ],
        "per_feed": 3,
        "max_lines": 2,
    },
    "weather": {"forecast_days": 4},
    "home_assistant": {"url": "", "token": ""},
    "alerts": {"min_severity": "Minor", "show_details": True},
    "sports": {"teams": [
        {"league": "nba", "team": "phx", "name": "Suns"},
        {"league": "nfl", "team": "ari", "name": "Cardinals"},
        {"league": "mlb", "team": "ari", "name": "D-backs"},
    ]},
    "packages": {"parcel_api_key": "", "show_delivered_days": 1},
    "commute": {"tomtom_api_key": "", "routes": []},  # route: label, from, to, hours ("06:00-09:30")
    "trivia": {"category": "", "difficulty": "", "new_every_hours": 3, "show_answer": "next"},
    "todo": {"entity_id": "", "title": "Shopping list"},
    "countdown": {"max_items": 3},
    "countdowns": [],  # {"id", "label", "date": "YYYY-MM-DD", "annual": bool, "enabled": bool}
    "quotes": [
        "The best way to predict the future is to create it.",
        "Do what you can, with what you have, where you are.",
        "Well done is better than well said.",
    ],
    "pages": [
        {"name": "Home", "preset": "four_panel",
         "slots": {"top_left": "calendar", "top_right": "weather", "bottom_left": "news", "bottom_right": "countdown"}},
    ],
    "paging": {
        "return_home_minutes": 10,   # after a button press, go back to page 1 after this long (0 = stay)
        "rotate": False,             # also move to the next page on every timed refresh
    },
}

# Each preset: header strip plus named slots [x, y, w, h], with optional borders.
PRESETS = {
    "single": {
        "label": "One panel, full screen",
        "slots": {"main": {"box": [14, 58, 772, 412], "scale": 1.5}},
    },
    "four_panel": {
        "label": "Two big panels, two smaller along the bottom",
        "slots": {
            "top_left":     {"box": [14, 58, 452, 282]},
            "top_right":    {"box": [494, 58, 292, 282], "border": ["left"]},
            "bottom_left":  {"box": [14, 352, 506, 118], "border": ["top"]},
            "bottom_right": {"box": [548, 352, 238, 118], "border": ["top", "left"]},
        },
    },
    "classic": {
        "label": "Big left column, three stacked on the right",
        "slots": {
            "main":        {"box": [14, 58, 452, 412]},
            "side_top":    {"box": [494, 58, 292, 196], "border": ["left"]},
            "side_mid":    {"box": [494, 262, 292, 92], "border": ["left", "top"]},
            "side_bottom": {"box": [494, 362, 292, 108], "border": ["left", "top"]},
        },
    },
    "two_column": {
        "label": "Two equal columns, each split top and bottom",
        "slots": {
            "left_top":     {"box": [14, 58, 372, 250]},
            "left_bottom":  {"box": [14, 318, 372, 152], "border": ["top"]},
            "right_top":    {"box": [414, 58, 372, 250], "border": ["left"]},
            "right_bottom": {"box": [414, 318, 372, 152], "border": ["left", "top"]},
        },
    },
    "three_column": {
        "label": "Three columns",
        "slots": {
            "left":   {"box": [14, 58, 248, 412]},
            "middle": {"box": [276, 58, 248, 412], "border": ["left"]},
            "right":  {"box": [538, 58, 248, 412], "border": ["left"]},
        },
    },
    "wide_top": {
        "label": "Wide panel on top, two below",
        "slots": {
            "top":          {"box": [14, 58, 772, 220]},
            "bottom_left":  {"box": [14, 290, 372, 180], "border": ["top"]},
            "bottom_right": {"box": [414, 290, 372, 180], "border": ["top", "left"]},
        },
    },
    # Full-screen layouts drawn by one built-in panel ("fixed"), so they have no spots to fill.
    "today": {
        "label": "Today: weather beside a timeline of today's events",
        "fixed": {"main": "layout_today"},
        "sketch": [[0, 48, 300, 432], [300, 48, 500, 432]],  # outline for the settings page thumbnail
        "slots": {"main": {"box": [0, 48, 800, 432]}},
    },
    "week": {
        "label": "Week ahead, one column per day",
        "fixed": {"main": "layout_week"},
        "sketch": [[0, 48, 115, 432], [115, 48, 114, 432], [229, 48, 114, 432], [343, 48, 114, 432], [457, 48, 114, 432], [571, 48, 114, 432], [685, 48, 115, 432]],  # outline for the settings page thumbnail
        "slots": {"main": {"box": [0, 48, 800, 432]}},
    },
    "tiles": {
        "label": "Six tiles, one big number each",
        "fixed": {"main": "layout_tiles"},
        "sketch": [[14, 56, 257, 206], [271, 56, 258, 206], [529, 56, 257, 206], [14, 262, 257, 206], [271, 262, 258, 206], [529, 262, 257, 206]],  # outline for the settings page thumbnail
        "slots": {"main": {"box": [0, 48, 800, 432]}},
    },
    "big_countdown": {
        "label": "Big countdown",
        "fixed": {"main": "layout_countdown"},
        "sketch": [[0, 48, 550, 432], [550, 48, 250, 432]],  # outline for the settings page thumbnail
        "slots": {"main": {"box": [0, 48, 800, 432]}},
    },
}
HEADER_BOX = [0, 0, 800, 48]


def defaults():
    d = copy.deepcopy(DEFAULTS)
    d["calendar"]["username"] = os.environ.get("ICLOUD_USERNAME", "")
    d["calendar"]["password"] = os.environ.get("ICLOUD_APP_PASSWORD", "")
    return d


def migrate(s):
    """Older settings files had a single "layout"; turn it into the first page."""
    if "layout" in s and "pages" not in s:
        lay = s.pop("layout")
        s["pages"] = [{"name": "Home", "preset": lay.get("preset", "four_panel"), "slots": lay.get("slots", {})}]
    s.pop("layout", None)
    return s


def merge(base, new):
    """Deep-merge `new` onto `base` so older settings files pick up new keys."""
    out = copy.deepcopy(base)
    for k, v in (new or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = merge(out[k], v)
        else:
            out[k] = v
    return out
