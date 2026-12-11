"""A to-do or shopping list from Home Assistant, such as the Alexa shopping list.

Home Assistant 2026.7+ exposes Alexa's shopping and to-do lists as to-do entities
through its built-in Alexa Devices integration. The same panel works with any other
Home Assistant list (its own Shopping list, AnyList, Bring!, Todoist, ...).
"""
import requests

from ..canvas import font
from .base import Panel, register


def ha_request(s, method, path, **kw):
    ha = s["home_assistant"]
    if not ha.get("url") or not ha.get("token"):
        raise RuntimeError("Connect Home Assistant in the web settings")
    r = requests.request(method, ha["url"].rstrip("/") + path, timeout=15,
                         headers={"Authorization": f"Bearer {ha['token']}"}, **kw)
    r.raise_for_status()
    return r.json()


def list_todo_entities(s):
    return [{"entity_id": e["entity_id"], "name": e.get("attributes", {}).get("friendly_name", e["entity_id"])}
            for e in ha_request(s, "GET", "/api/states") if e["entity_id"].startswith("todo.")]


@register
class Todo(Panel):
    name = "todo"
    label = "Alexa shopping list / to-do (Home Assistant)"
    default_ttl = 300

    def fetch(self):
        t = self.s["todo"]
        if not t.get("entity_id"):
            raise RuntimeError("Pick a list in the web settings")
        j = ha_request(self.s, "POST", "/api/services/todo/get_items?return_response",
                       json={"entity_id": t["entity_id"], "status": "needs_action"})
        items = j.get("service_response", {}).get(t["entity_id"], {}).get("items", [])
        return [i.get("summary", "") for i in items if i.get("summary")]

    def draw(self, cv, box, items):
        x, y, w, h = box
        y2 = cv.title(box, self.s["todo"].get("title") or "Shopping list")
        h -= y2 - y
        y = y2
        if not items:
            cv.text((x, y + 2), "Nothing on the list", font(16))
            return
        f = font(16)
        lh = cv.line_height(f) + 4
        rows = max(1, int(h // lh))
        # use two columns when the box is wide and the list is long
        cols = 2 if w > 320 and len(items) > rows else 1
        col_w = w / cols
        cap = rows * cols
        shown = items[:cap] if len(items) <= cap else items[:cap - 1]
        for i, item in enumerate(shown):
            cx = x + (i // rows) * col_w
            cy = y + (i % rows) * lh
            cv.draw.rectangle((cx, cy + 4, cx + 11, cy + 15), outline=0, width=2)
            cv.text((cx + 18, cy), cv.fit(item, f, col_w - 26), f)
        if len(shown) < len(items):
            i = len(shown)
            cv.text((x + (i // rows) * col_w + 18, y + (i % rows) * lh), f"+{len(items) - len(shown)} more", font(15, "semibold"))
