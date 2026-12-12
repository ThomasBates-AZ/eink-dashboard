"""A trivia question from the Open Trivia Database (free, no key). The answer shows with the
next question, or right away in small print if you prefer."""
import base64
import html
import random
import time

import requests

from ..canvas import BLACK, font
from .base import Panel, register

CATEGORIES = {
    "": "Any", "9": "General knowledge", "17": "Science & nature", "18": "Computers", "21": "Sports",
    "22": "Geography", "23": "History", "11": "Film", "12": "Music", "14": "Television",
    "15": "Video games", "27": "Animals", "10": "Books", "20": "Mythology", "25": "Art",
}


def _d(s):
    return html.unescape(base64.b64decode(s).decode("utf-8", "replace"))


@register
class Trivia(Panel):
    name = "trivia"
    label = "Trivia question"
    default_ttl = 3600

    def __init__(self, ctx):
        super().__init__(ctx)
        self.ttl = int(float(self.s["trivia"].get("new_every_hours", 3)) * 3600)
        self.previous = None

    def fetch(self):
        t = self.s["trivia"]
        params = {"amount": 1, "encode": "base64"}
        if t.get("category"):
            params["category"] = t["category"]
        if t.get("difficulty"):
            params["difficulty"] = t["difficulty"]
        r = requests.get("https://opentdb.com/api.php", params=params, timeout=15)
        r.raise_for_status()
        j = r.json()
        if j.get("response_code") != 0 or not j.get("results"):
            raise RuntimeError(f"Open Trivia DB code {j.get('response_code')}")
        q = j["results"][0]
        choices = [_d(a) for a in q["incorrect_answers"]] + [_d(q["correct_answer"])]
        if _d(q["type"]) == "boolean":
            choices = ["True", "False"]
        else:
            random.Random(time.time()).shuffle(choices)
        if self.data:
            self.previous = self.data
        return {"question": _d(q["question"]), "answer": _d(q["correct_answer"]),
                "choices": choices, "category": _d(q["category"])}

    def draw(self, cv, box, q):
        x, y, w, h = box
        y2 = cv.title(box, "Trivia")
        h -= y2 - y
        y = y2
        bottom = y + h
        f = font(17, "semibold")
        lh = cv.line_height(f) + 2
        show_now = self.s["trivia"].get("show_answer") == "now"
        foot = 20 if (show_now or self.previous) else 0
        for line in cv.wrap(q["question"], f, w, 4):
            cv.text((x, y), line, f)
            y += lh
        y += 4
        cf = font(15)
        letters = "ABCD"
        cols = 2 if w > 360 and len(q["choices"]) > 2 else 1
        col_w = w / cols
        for i, c in enumerate(q["choices"]):
            cx = x + (i % cols) * col_w
            cy = y + (i // cols) * 21
            if cy + 20 > bottom - foot:
                break
            cv.text((cx, cy), cv.fit(f"{letters[i]}. {c}", cf, col_w - 8), cf)
        if show_now:
            cv.text((x, bottom - 16), cv.fit("Answer: " + q["answer"], font(13), w), font(13))
        elif self.previous:
            cv.text((x, bottom - 16), cv.fit(f"Last answer: {self.previous['answer']}", font(13), w), font(13))
