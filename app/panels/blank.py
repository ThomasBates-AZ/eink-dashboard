from .base import Panel, register


@register
class Blank(Panel):
    name = "blank"
    label = "(empty)"
    needs_fetch = False

    def draw(self, cv, box, _):
        pass
