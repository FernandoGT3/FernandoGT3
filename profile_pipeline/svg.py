"""SVG document builder and the shared panel chrome.

Design rules every component follows:
* The static state (no animation) is the complete, final picture. Animations
  only add motion, so `prefers-reduced-motion` simply switches them off.
* Fonts are subset to the glyphs actually used and embedded as WOFF2, because
  images served through GitHub's camo proxy cannot load external fonts.
* Every document carries <title>/<desc> for screen readers.
* Every panel shares the same frame, header, padding and type scale, so the
  page reads as one system rather than a collection of widgets.
"""

from __future__ import annotations

import base64
import html
import io
import re
from functools import lru_cache
from pathlib import Path

from .theme import Theme, mix

FONT_DIR = Path(__file__).resolve().parent.parent / "assets" / "fonts"

# key -> (CSS family, file, weight)
FONTS = {
    "sans": ("Inter", "Inter-Regular.woff2", 400),
    "sans-medium": ("Inter", "Inter-Medium.woff2", 500),
    "sans-semibold": ("Inter", "Inter-SemiBold.woff2", 600),
    "display": ("Inter Display", "InterDisplay-Bold.woff2", 700),
    "mono": ("JetBrains Mono", "JetBrainsMono-Regular.woff2", 400),
    "mono-medium": ("JetBrains Mono", "JetBrainsMono-Medium.woff2", 500),
}

SANS = "'Inter',-apple-system,'Segoe UI',Helvetica,Arial,sans-serif"
DISPLAY = "'Inter Display','Inter',-apple-system,'Segoe UI',Helvetica,Arial,sans-serif"
MONO = "'JetBrains Mono',ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"

# Layout tokens (px in the SVG's own coordinate space).
WIDE = 900  # desktop width; GitHub scales it to the README column
COMPACT = 480  # served to narrow screens through <picture media>
PAD = 24
HEADER = 52
RADIUS = 12

# Type scale. Nothing smaller than 12px at WIDE.
TYPE_CSS = (
    f".sans{{font-family:{SANS}}}.mono{{font-family:{MONO}}}"
    f".display{{font-family:{DISPLAY};font-weight:700}}"
    ".t12{font-size:12px}.t13{font-size:13px}.t14{font-size:14px}.t15{font-size:15px}"
    ".t17{font-size:17px}.t22{font-size:22px}.w5{font-weight:500}.w6{font-weight:600}"
)

REDUCED_MOTION = "@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}"


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def fmt(value: float) -> str:
    """Compact number formatting for coordinates."""
    if abs(value - round(value)) < 1e-6:
        return str(int(round(value)))
    return f"{value:.1f}".rstrip("0").rstrip(".")


def _attrs(attrs: dict) -> str:
    return "".join(f' {k.rstrip("_").replace("_", "-")}="{esc(v)}"' for k, v in attrs.items() if v is not None)


@lru_cache(maxsize=128)
def _subset(file_name: str, text: str) -> str | None:
    try:
        from fontTools import subset  # type: ignore
        from fontTools.ttLib import TTFont  # type: ignore
    except ImportError:  # pragma: no cover - fonts are an enhancement
        return None
    path = FONT_DIR / file_name
    if not path.exists():
        return None
    font = TTFont(str(path))
    options = subset.Options()
    options.flavor = "woff2"
    options.layout_features = ["kern"]
    options.hinting = False
    options.desubroutinize = True
    options.name_IDs = []
    options.notdef_outline = True
    subsetter = subset.Subsetter(options=options)
    subsetter.populate(text=text + " ")
    subsetter.subset(font)
    buffer = io.BytesIO()
    font.flavor = "woff2"
    font.save(buffer)
    return base64.b64encode(buffer.getvalue()).decode("ascii")


_TEXT_RE = re.compile(r"<(text|tspan)\b[^>]*>([^<]*)")


def used_text(body: str) -> str:
    chars: set[str] = set()
    for _, content in _TEXT_RE.findall(body):
        chars.update(html.unescape(content))
    return "".join(sorted(chars))


class Svg:
    def __init__(self, width: int, height: int, title: str, desc: str = "") -> None:
        self.width = width
        self.height = height
        self.title = title
        self.desc = desc
        self.css: list[str] = [TYPE_CSS]
        self.defs: list[str] = []
        self.body: list[str] = []
        self.fonts: set[str] = set()
        self.frame_class: str | None = None  # drawn at render time with the final height

    def style(self, css: str) -> "Svg":
        self.css.append(css)
        return self

    def define(self, markup: str) -> "Svg":
        self.defs.append(markup)
        return self

    def add(self, markup: str) -> "Svg":
        self.body.append(markup)
        return self

    def use_fonts(self, *keys: str) -> "Svg":
        self.fonts.update(keys)
        return self

    def font_faces(self, chars: str, embed: bool) -> str:
        if not embed or not chars.strip():
            return ""
        faces = []
        for key in sorted(self.fonts):
            family, file_name, weight = FONTS[key]
            data = _subset(file_name, chars)
            if data:
                faces.append(
                    f"@font-face{{font-family:'{family}';font-weight:{weight};"
                    f"src:url(data:font/woff2;base64,{data}) format('woff2')}}"
                )
        return "".join(faces)

    def render(self, embed_fonts: bool = True) -> str:
        frame = rect(.5, .5, self.width - 1, self.height - 1, RADIUS, class_=self.frame_class) if self.frame_class else ""
        body = frame + "".join(self.body)
        css = self.font_faces(used_text(body), embed_fonts) + "".join(self.css) + REDUCED_MOTION
        defs = f"<defs>{''.join(self.defs)}</defs>" if self.defs else ""
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.width}" height="{fmt(self.height)}" '
            f'viewBox="0 0 {self.width} {fmt(self.height)}" role="img" aria-labelledby="t d" fill="none">'
            f'<title id="t">{esc(self.title)}</title><desc id="d">{esc(self.desc)}</desc>'
            f"<style>{css}</style>{defs}{body}</svg>\n"
        )


def text(x: float, y: float, content: object, cls: str = "", **attrs: object) -> str:
    klass = f' class="{cls}"' if cls else ""
    return f'<text x="{fmt(x)}" y="{fmt(y)}"{klass}{_attrs(attrs)}>{esc(content)}</text>'


def rect(x: float, y: float, w: float, h: float, rx: float = 0, **attrs: object) -> str:
    r = f' rx="{fmt(rx)}"' if rx else ""
    return f'<rect x="{fmt(x)}" y="{fmt(y)}" width="{fmt(w)}" height="{fmt(h)}"{r}{_attrs(attrs)}/>'


def text_width(content: str, size: float, mono: bool = False) -> float:
    """Rough advance width; good enough to place pills and follow-up text."""
    return len(content) * size * (0.6 if mono else 0.56)


def node_glyph(x: float, y: float, theme: Theme) -> str:
    """The identity mark: a node with two edges (used in every panel header)."""
    return (
        f'<path d="M{fmt(x)} {fmt(y)}l7-5M{fmt(x)} {fmt(y)}l7 5" stroke="{theme.faint}" stroke-width="1.4"/>'
        f'<circle cx="{fmt(x + 7)}" cy="{fmt(y - 5)}" r="2" fill="{theme.accent2}"/>'
        f'<circle cx="{fmt(x + 7)}" cy="{fmt(y + 5)}" r="2" fill="{theme.accent2}"/>'
        f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="3.6" fill="{theme.accent}"/>'
    )


def panel(svg: Svg, theme: Theme, title: str, hint: str = "", meta: str = "") -> float:
    """Frame + header shared by every panel. Returns the y where content starts."""
    w = svg.width
    svg.use_fonts("mono", "mono-medium")
    svg.style(
        f".pf{{fill:{theme.surface};stroke:{theme.border}}}"
        f".ph{{fill:{theme.text}}}.pm{{fill:{theme.muted}}}"
        f".prule{{stroke:{theme.border}}}"
    )
    svg.frame_class = "pf"
    svg.add(node_glyph(PAD + 2, HEADER / 2, theme))
    svg.add(text(PAD + 20, HEADER / 2 + 4.5, title, "mono w5 t13 ph"))
    if hint:
        svg.add(text(PAD + 32 + text_width(title, 13, True), HEADER / 2 + 4.5, hint, "mono t12 pm"))
    if meta:
        svg.add(text(w - PAD, HEADER / 2 + 4.5, meta, "mono t12 pm", text_anchor="end"))
    svg.add(f'<line class="prule" x1="0" y1="{HEADER}" x2="{w}" y2="{HEADER}"/>')
    return HEADER + PAD


def pill(x: float, y: float, label: str, theme: Theme, color: str | None = None, size: float = 12,
         mono: bool = True, anchor: str = "start") -> tuple[str, float]:
    """A rounded label. Returns (markup, width)."""
    color = color or theme.muted
    w = text_width(label, size, mono) + 18
    x0 = x - w / 2 if anchor == "middle" else (x - w if anchor == "end" else x)
    h = size + 10
    markup = (
        rect(x0, y - h / 2, w, h, h / 2, fill=mix(theme.surface, color, .12), stroke=mix(theme.border, color, .45))
        + text(x0 + w / 2, y + size * .36, label, f"{'mono' if mono else 'sans'} w5", text_anchor="middle",
               fill=color, font_size=size)
    )
    return markup, w
