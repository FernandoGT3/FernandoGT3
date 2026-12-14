"""Minimal SVG document builder.

Design rules every component follows:
* The static state (no animation) is the complete, final picture. Animations
  only add motion, so `prefers-reduced-motion` simply switches them off.
* Fonts are subset to the glyphs actually used and embedded as WOFF2, because
  images rendered through GitHub's camo proxy cannot load external fonts.
* Every document carries <title>/<desc> for screen readers.
"""

from __future__ import annotations

import base64
import html
import io
import re
from functools import lru_cache
from pathlib import Path

FONT_DIR = Path(__file__).resolve().parent.parent / "assets" / "fonts"

# CSS family name -> (file, weight)
FONTS = {
    "sans": ("Inter", "Inter-Regular.woff2", 400),
    "sans-medium": ("Inter", "Inter-Medium.woff2", 500),
    "sans-semibold": ("Inter", "Inter-SemiBold.woff2", 600),
    "display": ("Inter Display", "InterDisplay-Bold.woff2", 700),
    "mono": ("JetBrains Mono", "JetBrainsMono-Regular.woff2", 400),
    "mono-medium": ("JetBrains Mono", "JetBrainsMono-Medium.woff2", 500),
}

SANS = "'Inter', -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
DISPLAY = "'Inter Display', 'Inter', -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

REDUCED_MOTION = "@media (prefers-reduced-motion: reduce){*{animation:none!important;transition:none!important}}"


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def fmt(value: float) -> str:
    """Compact number formatting for coordinates."""
    if abs(value - round(value)) < 1e-6:
        return str(int(round(value)))
    return f"{value:.1f}".rstrip("0").rstrip(".")


@lru_cache(maxsize=64)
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
    chars = set()
    for _, content in _TEXT_RE.findall(body):
        chars.update(html.unescape(content))
    return "".join(sorted(chars))


class Svg:
    def __init__(self, width: int, height: int, title: str, desc: str = "") -> None:
        self.width = width
        self.height = height
        self.title = title
        self.desc = desc
        self.css: list[str] = []
        self.defs: list[str] = []
        self.body: list[str] = []
        self.fonts: set[str] = set()

    # -- building -----------------------------------------------------------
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

    # -- output -------------------------------------------------------------
    def font_faces(self, text: str, embed: bool) -> str:
        if not embed or not text.strip():
            return ""
        faces = []
        for key in sorted(self.fonts):
            family, file_name, weight = FONTS[key]
            data = _subset(file_name, text)
            if data:
                faces.append(
                    f"@font-face{{font-family:'{family}';font-weight:{weight};"
                    f"src:url(data:font/woff2;base64,{data}) format('woff2')}}"
                )
        return "".join(faces)

    def render(self, embed_fonts: bool = True) -> str:
        body = "".join(self.body)
        css = self.font_faces(used_text(body), embed_fonts) + "".join(self.css) + REDUCED_MOTION
        defs = f"<defs>{''.join(self.defs)}</defs>" if self.defs else ""
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.width}" height="{self.height}" '
            f'viewBox="0 0 {self.width} {self.height}" role="img" aria-labelledby="t d" fill="none">'
            f'<title id="t">{esc(self.title)}</title><desc id="d">{esc(self.desc)}</desc>'
            f"<style>{css}</style>{defs}{body}</svg>\n"
        )


def text(x: float, y: float, content: str, cls: str = "", **attrs: object) -> str:
    extra = "".join(f' {k.rstrip("_").replace("_", "-")}="{esc(v)}"' for k, v in attrs.items())
    klass = f' class="{cls}"' if cls else ""
    return f'<text x="{fmt(x)}" y="{fmt(y)}"{klass}{extra}>{esc(content)}</text>'


def rect(x: float, y: float, w: float, h: float, rx: float = 0, **attrs: object) -> str:
    extra = "".join(f' {k.rstrip("_").replace("_", "-")}="{esc(v)}"' for k, v in attrs.items())
    r = f' rx="{fmt(rx)}"' if rx else ""
    return f'<rect x="{fmt(x)}" y="{fmt(y)}" width="{fmt(w)}" height="{fmt(h)}"{r}{extra}/>'
