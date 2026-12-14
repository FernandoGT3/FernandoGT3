"""The toolbox, grouped by domain.

Public view: natural domain groups, no proficiency levels. The `ctx` field of
each tool (work / research / academic / familiar) stays in profile.toml as
content governance and is intentionally not rendered.
"""

from __future__ import annotations

from ..icons import icon
from ..svg import COMPACT, PAD, WIDE, Svg, fmt, panel, rect, text, text_width
from ..theme import Theme, mix

CHIP_H, GAP = 30, 8


def _styles(svg: Svg, theme: Theme) -> None:
    svg.use_fonts("sans", "sans-semibold", "mono", "mono-medium")
    svg.style(
        f".ink{{fill:{theme.text}}}.mut{{fill:{theme.muted}}}"
        f".card{{fill:{mix(theme.surface, theme.bg, .5)};stroke:{theme.border}}}"
        f".chip{{fill:{theme.raised};stroke:{theme.border}}}"
        ".pulse{transform-box:fill-box;transform-origin:center;animation:pulse 7.5s ease-out infinite}"
        "@keyframes pulse{0%,100%{transform:scale(1);opacity:.35}6%{transform:scale(2.2);opacity:0}7%{opacity:0}}"
    )


def _chip_w(tool: dict) -> float:
    return text_width(tool["name"], 13) + (40 if "icon" in tool else 22)


def _layout(tools: list[dict], width: float) -> tuple[list[tuple[float, float, dict]], float]:
    """Flow chips into rows inside a card; returns positions and content height."""
    x = y = 0.0
    out = []
    for t in tools:
        w = _chip_w(t)
        if x and x + w > width:
            x, y = 0.0, y + CHIP_H + GAP
        out.append((x, y, t))
        x += w + GAP
    return out, y + CHIP_H


def _card(svg: Svg, theme: Theme, group: dict, x: float, y: float, w: float, h: float, i: int) -> None:
    color = getattr(theme, group["color"])
    svg.add(rect(x, y, w, h, 10, class_="card"))
    svg.add(f'<circle class="pulse" cx="{fmt(x + 20)}" cy="{fmt(y + 24)}" r="4" fill="{color}" style="animation-delay:{i * 1.5}s"/>')
    svg.add(f'<circle cx="{fmt(x + 20)}" cy="{fmt(y + 24)}" r="4" fill="{color}"/>')
    svg.add(text(x + 32, y + 29, group["name"], "sans w6 t14 ink"))
    chips, _ = _layout(group["tools"], w - 28)
    for cx, cy, t in chips:
        cw = _chip_w(t)
        X, Y = x + 14 + cx, y + 44 + cy
        svg.add(rect(X, Y, cw, CHIP_H, 7, class_="chip"))
        if "icon" in t:
            svg.add(icon(t["icon"], X + 16, Y + CHIP_H / 2, 14, theme.text, t["name"]))
        svg.add(text(X + (30 if "icon" in t else 11), Y + CHIP_H / 2 + 4.6, t["name"], "sans t13 ink"))


def _card_h(group: dict, w: float) -> float:
    return 44 + _layout(group["tools"], w - 28)[1] + 16


def _describe(profile: dict) -> str:
    return "; ".join(f'{g["name"]}: ' + ", ".join(t["name"] for t in g["tools"]) for g in profile["groups"]) + "."


def toolbox(profile: dict, theme: Theme, compact: bool = False) -> str:
    groups = profile["groups"]
    W = COMPACT if compact else WIDE
    svg = Svg(W, 2000, "Toolbox grouped by domain", _describe(profile))
    _styles(svg, theme)
    y = panel(svg, theme, "toolbox", "" if compact else "tools I've worked with, grouped by domain")
    inner = W - 2 * PAD
    if compact:
        rows = [[g] for g in groups]
    else:  # pairs, and a full-width last card when the count is odd
        rows = [groups[i:i + 2] for i in range(0, len(groups), 2)]
    i = 0
    for row in rows:
        w = (inner - 12 * (len(row) - 1)) / len(row)
        h = max(_card_h(g, w) for g in row)
        for k, g in enumerate(row):
            _card(svg, theme, g, PAD + k * (w + 12), y, w, h, i)
            i += 1
        y += h + 12
    svg.height = y + PAD - 12
    return svg.render()


def toolbox_compact(profile: dict, theme: Theme) -> str:
    return toolbox(profile, theme, compact=True)
