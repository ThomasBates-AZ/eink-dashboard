"""Drawing helpers shared by all panels: fonts, text fitting and wrapping."""
from functools import lru_cache
from pathlib import Path

from PIL import ImageDraw, ImageFont

BLACK = 0
WHITE = 255
GRAY = 128  # rendered as black on 1-bit output; use sparingly

_FONT_DIRS = [
    Path(__file__).parent / "fonts",
    Path("/usr/share/fonts/opentype/inter"),
    Path("/usr/share/fonts/truetype/inter"),
]
_WEIGHTS = {
    "regular": ["Inter-Regular.otf", "Inter-Regular.ttf", "DejaVuSans.ttf"],
    "medium": ["Inter-Medium.otf", "Inter-Medium.ttf", "DejaVuSans.ttf"],
    "semibold": ["Inter-SemiBold.otf", "Inter-SemiBold.ttf", "DejaVuSans-Bold.ttf"],
    "bold": ["Inter-Bold.otf", "Inter-Bold.ttf", "DejaVuSans-Bold.ttf"],
}
_FALLBACK_DIRS = [Path("/usr/share/fonts/truetype/dejavu")]


@lru_cache(maxsize=128)
def font(size: int, weight: str = "regular") -> ImageFont.FreeTypeFont:
    for name in _WEIGHTS.get(weight, _WEIGHTS["regular"]):
        for d in _FONT_DIRS + _FALLBACK_DIRS:
            p = d / name
            if p.exists():
                return ImageFont.truetype(str(p), size)
    return ImageFont.load_default(size)


class Canvas:
    """Thin wrapper over ImageDraw with text helpers."""

    def __init__(self, image, crisp: bool):
        self.image = image
        self.draw = ImageDraw.Draw(image)
        if crisp:
            self.draw.fontmode = "1"  # no anti-aliasing: clean edges on 1-bit panels

    def text_width(self, text, f):
        return self.draw.textlength(text, font=f)

    def text(self, xy, text, f, fill=BLACK, anchor="la"):
        self.draw.text(xy, text, font=f, fill=fill, anchor=anchor)

    def fit(self, text, f, max_width):
        """Truncate text with an ellipsis so it fits max_width."""
        if self.text_width(text, f) <= max_width:
            return text
        while text and self.text_width(text + "…", f) > max_width:
            text = text[:-1]
        return text.rstrip() + "…"

    def wrap(self, text, f, max_width, max_lines=2):
        words = text.split()
        lines, cur = [], ""
        for w in words:
            trial = f"{cur} {w}".strip()
            if self.text_width(trial, f) <= max_width:
                cur = trial
                continue
            if cur:
                lines.append(cur)
            cur = w
            if len(lines) == max_lines:
                break
        if cur and len(lines) < max_lines:
            lines.append(cur)
        consumed = " ".join(lines)
        if len(consumed) < len(" ".join(words)) and lines:
            lines[-1] = self.fit(lines[-1] + " …", f, max_width)
            if not lines[-1].endswith("…"):
                lines[-1] += "…"
        return [self.fit(l, f, max_width) for l in lines]

    def title(self, box, label, size=18):
        """Panel heading with a rule underneath. Returns the y below it."""
        x, y, w, _ = box
        f = font(size, "bold")
        self.text((x, y), label.upper(), f)
        line_y = y + size + 6
        self.draw.line((x, line_y, x + w, line_y), fill=BLACK, width=2)
        return line_y + 8

    def line_height(self, f):
        a, d = f.getmetrics()
        return a + d
