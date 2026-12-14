"""Self-hosted contact button (no third-party badge service)."""

from __future__ import annotations

from ..svg import SANS, Svg, rect, text
from ..theme import Theme

LINKEDIN_BLUE = "#0A66C2"


def linkedin(profile: dict, theme: Theme) -> str:
    W, H = 236, 44
    svg = Svg(W, H, "Connect on LinkedIn", f'LinkedIn profile of {profile["person"]["name"]}')
    svg.use_fonts("sans-semibold")
    svg.style(
        f".sans{{font-family:{SANS}}}"
        f".b{{fill:{theme.surface};stroke:{theme.border}}}"
        f".t{{fill:{theme.text};font-size:14px;font-weight:600}}"
        f".arr{{fill:{theme.muted};font-size:14px;font-weight:600}}"
    )
    svg.add(rect(.5, .5, W - 1, H - 1, 22, class_="b"))
    svg.add(rect(10, 10, 24, 24, 5, fill=LINKEDIN_BLUE))
    # "in" mark drawn with primitives (the brand glyph is not in simple-icons).
    svg.add('<circle cx="16.6" cy="15.9" r="1.8" fill="#fff"/>'
            '<rect x="15" y="19" width="3.2" height="10" fill="#fff"/>'
            '<path d="M20.6 19h3v1.5c.6-1 1.8-1.8 3.4-1.8 2.6 0 3.4 1.6 3.4 4.1V29h-3.2v-5.6c0-1.3-.3-2.2-1.6-2.2s-1.8 1-1.8 2.3V29h-3.2z" fill="#fff"/>')
    svg.add(text(46, 27, "Connect on LinkedIn", "sans t"))
    svg.add(text(W - 22, 27, "→", "sans arr", text_anchor="end"))
    return svg.render()
