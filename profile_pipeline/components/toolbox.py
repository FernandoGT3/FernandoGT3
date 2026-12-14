"""The toolbox, grouped by data-lifecycle stage.

It is deliberately a *map of tools*, not a system diagram: no wires between
specific tools, only a scan that walks through the stages. Each chip says
where the tool was used (work, research, academic, familiar).
"""

from __future__ import annotations

from ..icons import icon
from ..svg import COMPACT, PAD, WIDE, Svg, fmt, panel, rect, text, text_width
from ..theme import Theme, mix

GCP_BLUE = "#4285F4"
CTX = ("work", "research", "academic", "familiar")


def _styles(svg: Svg, theme: Theme) -> None:
    svg.use_fonts("sans", "sans-medium", "mono", "mono-medium")
    svg.style(
        f".ink{{fill:{theme.text}}}.mut{{fill:{theme.muted}}}"
        f".st{{fill:{theme.accent}}}"
        f".work{{fill:{theme.raised};stroke:{theme.border}}}"
        f".research{{fill:{mix(theme.raised, theme.accent2, .08)};stroke:{mix(theme.border, theme.accent2, .45)}}}"
        f".academic{{fill:none;stroke:{theme.border}}}"
        f".familiar{{fill:none;stroke:{theme.border};stroke-dasharray:3 3}}"
        f".barw{{fill:{theme.accent}}}.barr{{fill:{theme.accent2}}}"
        f".gcp{{fill:{GCP_BLUE}}}"
        f".col{{fill:{mix(theme.surface, theme.bg, .5)};stroke:{theme.border}}}"
        f".scan{{fill:{theme.accent};opacity:.15;animation:scan 6s ease-in-out infinite}}"
        "@keyframes scan{0%,100%{opacity:.15}8%{opacity:1}22%{opacity:.15}}"
        f".lane{{fill:{mix(theme.surface, theme.bg, .5)};stroke:{theme.border}}}"
    )


def _chip(svg: Svg, theme: Theme, x: float, y: float, w: float, h: float, tool: dict) -> None:
    ctx = tool.get("ctx", "work")
    svg.add(rect(x, y, w, h, 7, class_=ctx))
    if ctx in ("work", "research"):
        svg.add(rect(x + 1, y + 7, 2.5, h - 14, 1.25, class_="barw" if ctx == "work" else "barr"))
    svg.add(icon(tool.get("icon"), x + 18, y + h / 2, 14, theme.text, tool["name"]))
    svg.add(text(x + 32, y + h / 2 + 4.6, tool.get("short", tool["name"]), "sans t13 ink"))
    if tool.get("gcp"):
        svg.add(f'<circle cx="{fmt(x + w - 11)}" cy="{fmt(y + h / 2)}" r="3" class="gcp"/>')


def _legend(svg: Svg, theme: Theme, x: float, y: float, wrap_at: float | None = None) -> float:
    items = [("work", "work"), ("research", "research"), ("academic", "academic"), ("familiar", "familiar")]
    x0 = x
    for cls, label in items:
        svg.add(rect(x, y - 10, 22, 14, 4, class_=cls))
        if cls in ("work", "research"):
            svg.add(rect(x + 1, y - 7, 2, 8, 1, class_="barw" if cls == "work" else "barr"))
        svg.add(text(x + 30, y + 1.5, label, "mono t12 mut"))
        x += 30 + text_width(label, 12, True) + 22
    if wrap_at and x > wrap_at:
        x, y = x0, y + 22
    svg.add(f'<circle cx="{fmt(x + 6)}" cy="{fmt(y - 3)}" r="3.5" class="gcp"/>')
    svg.add(text(x + 16, y + 1.5, "Google Cloud", "mono t12 mut"))
    return y


def _lanes(svg: Svg, theme: Theme, profile: dict, x: float, y: float, width: float, chip_w: float) -> float:
    ship = next((s for s in profile["stack"] if s["stage"] == "Ship"), None)
    h = 32
    if ship:
        per_row = max(1, int((width - 24 + 10) // (chip_w + 10)))
        rows = -(-len(ship["tools"]) // per_row)
        lane_h = 44 + rows * (h + 10)
        svg.add(rect(x, y, width, lane_h, 10, class_="lane"))
        svg.add(text(x + 14, y + 24, "ship", "mono w5 t13 st"))
        svg.add(text(x + 56, y + 24, "version · containerize · automate", "mono t12 mut"))
        for k, tool in enumerate(ship["tools"]):
            cx = x + 12 + (k % per_row) * (chip_w + 10)
            cy = y + 38 + (k // per_row) * (h + 10)
            _chip(svg, theme, cx, cy, chip_w, h, tool)
        y += lane_h + 12
    found = profile.get("foundations", [])
    if found:
        svg.add(text(x + 14, y + 24, "foundations", "mono w5 t13 st"))
        svg.add(text(x + 112, y + 24, "computer science shown in public repositories", "mono t12 mut"))
        cx, cy = x + 12, y + 38
        for f in found:
            w = text_width(f, 13) + 26
            if cx + w > x + width - 12:
                cx, cy = x + 12, cy + h + 10
            svg.add(rect(cx, cy, w, h, 7, class_="academic"))
            svg.add(text(cx + w / 2, cy + h / 2 + 4.6, f, "sans t13 ink", text_anchor="middle"))
            cx += w + 8
        y = cy + h + 14
    return y


def _stages(profile: dict) -> list[dict]:
    return [s for s in profile["stack"] if s["stage"] != "Ship"]


def _describe(profile: dict) -> str:
    return "; ".join(f'{s["stage"]}: ' + ", ".join(f'{t["name"]} ({t.get("ctx", "work")})' for t in s["tools"])
                     for s in profile["stack"]) + ". Foundations: " + ", ".join(profile.get("foundations", [])) + "."


def toolbox(profile: dict, theme: Theme) -> str:
    stages = _stages(profile)
    n = len(stages)
    gap, h, cgap = 10, 32, 8
    col_w = (WIDE - 2 * PAD - gap * (n - 1)) / n
    rows = max(len(s["tools"]) for s in stages)
    col_h = 40 + rows * (h + cgap) + 4
    H = 52 + PAD + 30 + col_h + 16 + 44 + 2 * (h + 10) + 90
    svg = Svg(WIDE, H, "Toolbox grouped by data-lifecycle stage", _describe(profile))
    _styles(svg, theme)
    y0 = panel(svg, theme, "toolbox", "grouped by lifecycle stage · a map, not a system diagram")
    _legend(svg, theme, PAD, y0 + 4)
    top = y0 + 30
    for i, stage in enumerate(stages):
        x = PAD + i * (col_w + gap)
        svg.add(rect(x, top, col_w, col_h, 10, class_="col"))
        svg.add(text(x + 12, top + 24, stage["stage"].lower(), "mono w5 t13 st"))
        svg.add(rect(x + 12, top + 32, col_w - 24, 2, 1, class_="scan", style=f"animation-delay:{i * .6:.1f}s"))
        for j, tool in enumerate(stage["tools"]):
            _chip(svg, theme, x + 8, top + 42 + j * (h + cgap), col_w - 16, h, tool)
    end = _lanes(svg, theme, profile, PAD, top + col_h + 16, WIDE - 2 * PAD, (WIDE - 2 * PAD - 24 - 30) / 4)
    svg.height = end + 8
    return svg.render()


def toolbox_compact(profile: dict, theme: Theme) -> str:
    stages = _stages(profile)
    gap, h, cgap = 10, 32, 8
    col_w = (COMPACT - 2 * PAD - gap) / 2
    svg = Svg(COMPACT, 2000, "Toolbox grouped by data-lifecycle stage", _describe(profile))
    _styles(svg, theme)
    y0 = panel(svg, theme, "toolbox", "by lifecycle stage")
    y = _legend(svg, theme, PAD, y0 + 4, wrap_at=COMPACT - PAD - 120) + 24
    for r in range(0, len(stages), 2):
        pair = stages[r:r + 2]
        col_h = 40 + max(len(s["tools"]) for s in pair) * (h + cgap) + 4
        for i, stage in enumerate(pair):
            x = PAD + i * (col_w + gap)
            svg.add(rect(x, y, col_w, col_h, 10, class_="col"))
            svg.add(text(x + 12, y + 24, stage["stage"].lower(), "mono w5 t13 st"))
            svg.add(rect(x + 12, y + 32, col_w - 24, 2, 1, class_="scan", style=f"animation-delay:{(r + i) * .6:.1f}s"))
            for j, tool in enumerate(stage["tools"]):
                _chip(svg, theme, x + 8, y + 42 + j * (h + cgap), col_w - 16, h, tool)
        y += col_h + gap
    end = _lanes(svg, theme, profile, PAD, y + 6, COMPACT - 2 * PAD, (COMPACT - 2 * PAD - 24 - 10) / 2)
    svg.height = end + 8
    return svg.render()
