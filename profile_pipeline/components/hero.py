"""Header: identity on the left, a graph of focus areas on the right.

Wide (900) and compact (480, stacked) layouts share the same pieces.
"""

from __future__ import annotations

import math
import random

from ..svg import COMPACT, PAD, RADIUS, WIDE, Svg, fmt, rect, text
from ..theme import Theme, mix

STATUS_COLORS = ("accent", "accent2", "accent3")


def _styles(svg: Svg, theme: Theme) -> None:
    dark = theme.mode == "dark"
    svg.use_fonts("display", "sans", "sans-medium", "mono", "mono-medium")
    svg.style(
        f".hf{{fill:url(#hbg);stroke:{theme.border}}}"
        f".ink{{fill:{theme.text}}}.mut{{fill:{theme.muted}}}.acc{{fill:{theme.accent}}}"
        f".e{{stroke:{theme.faint};stroke-width:1}}"
        f".x{{stroke:{theme.accent2};stroke-width:1;opacity:.45;stroke-dasharray:2 5}}"
        f".leaf{{fill:{theme.faint}}}"
        f".dn{{fill:{theme.raised};stroke:{theme.accent};stroke-width:1.6}}"
        f".lb{{fill:{theme.raised};stroke:{theme.border}}}"
        f".me{{fill:{theme.accent}}}.mei{{fill:{theme.bg}}}"
        f".halo{{fill:{theme.accent};opacity:.16;transform-box:fill-box;transform-origin:center;animation:breath 5s ease-in-out infinite}}"
        "@keyframes breath{50%{transform:scale(1.45);opacity:.04}}"
        f".pk{{fill:{theme.accent};offset-rotate:0deg;animation:pk 3.6s cubic-bezier(.45,0,.2,1) infinite;opacity:0}}"
        "@keyframes pk{0%{offset-distance:100%;opacity:0}12%,80%{opacity:1}100%{offset-distance:0%;opacity:0}}"
        ".tw{animation:tw 4s ease-in-out infinite}@keyframes tw{50%{opacity:.25}}"
        ".sd{animation:sd 2.4s ease-in-out infinite;transform-box:fill-box;transform-origin:center}"
        "@keyframes sd{50%{transform:scale(1.5);opacity:.5}}"
        f".dot{{fill:{theme.faint};opacity:{'.5' if dark else '.6'}}}"
    )
    top = mix(theme.surface, theme.accent, .07 if dark else .035)
    svg.define(
        f'<linearGradient id="hbg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{top}"/>'
        f'<stop offset=".6" stop-color="{theme.surface}"/></linearGradient>'
        '<pattern id="hdots" width="20" height="20" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" class="dot"/></pattern>'
        '<radialGradient id="hfade"><stop offset=".35" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
    )


def _identity(svg: Svg, profile: dict, theme: Theme, x: float, y: float, name_size: int, statement_size: int,
              stacked: bool = False) -> float:
    p = profile["person"]
    svg.add(text(x, y, p["kicker"], f'mono {"t12" if stacked else "t13"} acc'))
    first, _, last = p["name"].rpartition(" ")
    y += name_size + 8
    svg.add(text(x - 2, y, first, "display ink", font_size=name_size, letter_spacing=-1))
    y += name_size + 2
    svg.add(text(x - 2, y, last, "display ink", font_size=name_size, letter_spacing=-1))
    y += statement_size + 18
    for line in p["statement"]:
        svg.add(text(x, y, line, "sans ink", font_size=statement_size))
        y += statement_size + 7
    y += 14
    key_w = max(len(s["key"]) for s in profile["status"]) * 7.8 + 18
    for i, s in enumerate(profile["status"]):
        color = getattr(theme, STATUS_COLORS[i % 3])
        svg.add(f'<circle class="sd" cx="{fmt(x + 4)}" cy="{fmt(y - 4)}" r="3.6" fill="{color}" style="animation-delay:{i * .8}s"/>')
        svg.add(text(x + 16, y, s["key"], "mono t13 mut"))
        if stacked:
            svg.add(text(x + 16, y + 21, s["value"], "mono t14 ink"))
            y += 50
        else:
            svg.add(text(x + 16 + key_w, y, s["value"], "mono t13 ink"))
            y += 24
    return y


def _graph(svg: Svg, profile: dict, theme: Theme, cx: float, cy: float, rx: float, ry: float, label_size: int) -> None:
    domains = [short for _, short in profile["focus"]]
    n = len(domains)
    pos = []
    for i in range(n):
        a = -math.pi / 2 + i * 2 * math.pi / n
        pos.append((cx + rx * math.cos(a), cy + ry * math.sin(a), a))
    rng = random.Random(5)
    # leaves: tools orbiting each domain, sideways so labels stay clear
    for k, (x, y, a) in enumerate(pos):
        for j in range(3):
            aa = a + (1 if j % 2 else -1) * rng.uniform(.95, 1.55)
            r = rng.uniform(22, 38)
            lx, ly = x + r * math.cos(aa), y + r * math.sin(aa) * .85
            svg.add(f'<line class="e" x1="{fmt(x)}" y1="{fmt(y)}" x2="{fmt(lx)}" y2="{fmt(ly)}"/>')
            svg.add(f'<circle class="leaf tw" cx="{fmt(lx)}" cy="{fmt(ly)}" r="{fmt(rng.uniform(1.8, 2.8))}" '
                    f'style="animation-delay:{rng.uniform(0, 4):.1f}s"/>')
    # cross links between related areas
    for a, b in ((0, 3), (0, 5), (1, 0), (2, 4), (3, 2), (6, 7), (5, 1), (4, 6)):
        (x1, y1, _), (x2, y2, _) = pos[a % n], pos[b % n]
        svg.add(f'<path class="x" d="M{fmt(x1)} {fmt(y1)}Q{fmt(cx)} {fmt(cy)} {fmt(x2)} {fmt(y2)}"/>')
    # spokes with packets travelling towards the centre
    for i, (x, y, _) in enumerate(pos):
        path = f"M{fmt(cx)} {fmt(cy)}L{fmt(x)} {fmt(y)}"
        svg.add(f'<path class="e" d="{path}"/>')
        svg.add(f'<circle class="pk" r="2.6" style="offset-path:path(\'{path}\');animation-delay:{i * .45:.2f}s"/>')
    svg.add(f'<circle class="halo" cx="{fmt(cx)}" cy="{fmt(cy)}" r="26"/>')
    svg.add(f'<circle class="me" cx="{fmt(cx)}" cy="{fmt(cy)}" r="19"/>')
    svg.add(text(cx, cy + 5, profile["person"]["initials"], "display mei", text_anchor="middle", font_size=14))
    for (x, y, a), label in zip(pos, domains):
        svg.add(f'<circle class="dn" cx="{fmt(x)}" cy="{fmt(y)}" r="5.5"/>')
        c, s = math.cos(a), math.sin(a)
        w = len(label) * label_size * .6 + 14
        h = label_size + 9
        if abs(c) < .3:
            lx, ly = x - w / 2, (y - 14 - h if s < 0 else y + 14)
        else:
            lx, ly = (x + 12 if c > 0 else x - 12 - w), y - h / 2
        svg.add(rect(lx, ly, w, h, h / 2, class_="lb"))
        svg.add(text(lx + w / 2, ly + h / 2 + label_size * .36, label, "mono w5 ink", text_anchor="middle", font_size=label_size))


def hero(profile: dict, theme: Theme) -> str:
    p = profile["person"]
    W, H = WIDE, 400
    svg = Svg(W, H, f'{p["name"]} — {p["kicker"]}',
              " ".join(p["statement"]) + " " + "; ".join(f'{s["key"]}: {s["value"]}' for s in profile["status"])
              + ". Focus areas: " + ", ".join(f for f, _ in profile["focus"]) + ".")
    _styles(svg, theme)
    svg.add(rect(.5, .5, W - 1, H - 1, RADIUS, class_="hf"))
    svg.define(f'<mask id="hm"><rect x="420" y="0" width="{W - 420}" height="{H}" fill="url(#hfade)"/></mask>')
    svg.add(f'<rect x="420" y="1" width="{W - 421}" height="{H - 2}" fill="url(#hdots)" mask="url(#hm)"/>')
    _identity(svg, profile, theme, 44, 66, 50, 17)
    _graph(svg, profile, theme, 682, H / 2, 150, 128, 12)
    return svg.render()


def hero_compact(profile: dict, theme: Theme) -> str:
    p = profile["person"]
    W, H = COMPACT, 780
    svg = Svg(W, H, f'{p["name"]} — {p["kicker"]}',
              " ".join(p["statement"]) + " " + "; ".join(f'{s["key"]}: {s["value"]}' for s in profile["status"]))
    _styles(svg, theme)
    svg.add(rect(.5, .5, W - 1, H - 1, RADIUS, class_="hf"))
    y = _identity(svg, profile, theme, PAD + 4, 56, 46, 17, stacked=True)
    svg.add(f'<rect x="1" y="{fmt(y)}" width="{W - 2}" height="{fmt(H - y - 1)}" fill="url(#hdots)"/>')
    _graph(svg, profile, theme, W / 2, y + (H - y) / 2 + 4, 150, 112, 13)
    return svg.render()
