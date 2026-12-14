"""The tech stack drawn as a data platform, with data packets flowing between stages."""

from __future__ import annotations

from ..icons import icon
from ..svg import MONO, SANS, Svg, fmt, rect, text
from ..theme import Theme, mix

GCP_BLUE = "#4285F4"


def architecture(profile: dict, theme: Theme) -> str:
    stages = [s for s in profile["stack"] if s["stage"] != "Ship"]
    ship = next((s for s in profile["stack"] if s["stage"] == "Ship"), None)

    W = 900
    col_w, gap, x0 = 133, 14.4, 12
    chip_h, chip_gap = 34, 9
    top = 70
    rows = max(len(s["tools"]) for s in stages)
    flow_bottom = top + 30 + rows * (chip_h + chip_gap)
    H = flow_bottom + (118 if ship else 30)

    names = ", ".join(f'{s["stage"]}: ' + ", ".join(t["name"] for t in s["tools"]) for s in profile["stack"])
    svg = Svg(W, H, "Tech stack arranged as a data platform", names)
    svg.use_fonts("sans", "sans-medium", "mono", "mono-medium")
    dark = theme.mode == "dark"
    svg.style(
        f".sans{{font-family:{SANS}}}.mono{{font-family:{MONO}}}"
        f".frame{{fill:{theme.surface};stroke:{theme.border}}}"
        f".h{{fill:{theme.text};font-size:14px;font-weight:500}}.hint{{fill:{theme.faint};font-size:11.5px}}"
        f".stage{{fill:{theme.accent};font-size:11px;letter-spacing:1.6px;font-weight:500}}"
        f".idx{{fill:{theme.faint};font-size:11px}}"
        f".col{{fill:{mix(theme.surface, theme.accent, .035 if dark else .025)};stroke:{theme.border};stroke-dasharray:3 3}}"
        f".chip{{fill:{theme.bg if dark else theme.surface};stroke:{theme.border}}}"
        f".chipt{{fill:{theme.text};font-size:12px}}"
        f".gcp{{fill:{GCP_BLUE}}}"
        f".wire{{stroke:{theme.faint};stroke-width:1.2;opacity:.6}}"
        f".pkt{{fill:{theme.accent2};animation:move 2.8s cubic-bezier(.4,0,.2,1) infinite;opacity:0}}"
        "@keyframes move{0%{offset-distance:0%;opacity:0}20%,80%{opacity:1}100%{offset-distance:100%;opacity:0}}"
        f".lane{{fill:{mix(theme.surface, theme.accent2, .05 if dark else .03)};stroke:{theme.border}}}"
        f".loop{{stroke:{theme.accent3};stroke-width:1.4;fill:none;stroke-dasharray:5 5;animation:spin 1.6s linear infinite}}"
        "@keyframes spin{to{stroke-dashoffset:-20}}"
        f".leg{{fill:{theme.muted};font-size:11.5px}}"
    )
    svg.add(rect(.5, .5, W - 1, H - 1, 14, class_="frame"))
    svg.add(text(24, 34, "stack.toml", "mono h"))
    svg.add(text(24 + 11 * 8.4, 34, "→ rendered as a data platform", "mono hint"))
    svg.add(f'<circle cx="{W - 150}" cy="29.5" r="4" class="gcp"/>')
    svg.add(text(W - 140, 33.5, "on Google Cloud", "sans leg"))

    centers = []
    for i, stage in enumerate(stages):
        x = x0 + i * (col_w + gap)
        svg.add(rect(x, top - 22, col_w, flow_bottom - top + 22, 10, class_="col"))
        svg.add(text(x + 12, top - 4, f"{i + 1:02d}", "mono idx"))
        svg.add(text(x + 34, top - 4, stage["stage"].upper(), "mono stage"))
        for j, tool in enumerate(stage["tools"]):
            y = top + 12 + j * (chip_h + chip_gap)
            svg.add(rect(x + 8, y, col_w - 16, chip_h, 8, class_="chip"))
            color = theme.text if dark else theme.text
            svg.add(icon(tool.get("icon"), x + 25, y + chip_h / 2, 15, color, tool["name"]))
            svg.add(text(x + 37, y + 21.5, tool.get("short", tool["name"]), "sans chipt"))
            if tool.get("gcp"):
                svg.add(f'<circle cx="{fmt(x + col_w - 17)}" cy="{fmt(y + chip_h / 2)}" r="3" class="gcp"/>')
        centers.append((x, x + col_w))

    # Straight wires between consecutive stages, on the rows both stages share.
    for i in range(len(centers) - 1):
        x1, x2 = centers[i][1] - 8, centers[i + 1][0] + 8
        shared = min(len(stages[i]["tools"]), len(stages[i + 1]["tools"]), 2)
        for k in range(shared):
            y = top + 12 + k * (chip_h + chip_gap) + chip_h / 2
            path = f"M{fmt(x1)} {fmt(y)}H{fmt(x2)}"
            svg.add(f'<path class="wire" d="{path}"/>')
            svg.add(f'<circle class="pkt" r="2.6" style="offset-path:path(\'{path}\');animation-delay:{(i * .5 + k * 1.4) % 2.8:.2f}s"/>')

    if ship:
        ly = flow_bottom + 22
        svg.add(rect(x0, ly, W - 2 * x0, 76, 10, class_="lane"))
        svg.add(text(x0 + 14, ly + 22, "SHIP", "mono stage"))
        svg.add(text(x0 + 58, ly + 22, "version · containerize · automate · deliver", "mono hint"))
        n = len(ship["tools"])
        cw = 150
        span = W - 2 * x0 - 120
        step = (span - cw) / max(1, n - 1)
        chips_y = ly + 32
        xs = [x0 + 60 + k * step for k in range(n)]
        loop = (f"M{fmt(xs[0] + cw / 2)} {fmt(chips_y + 17)}H{fmt(xs[-1] + cw / 2)}")
        svg.add(f'<path class="loop" d="{loop}"/>')
        for k, tool in enumerate(ship["tools"]):
            x = xs[k]
            svg.add(rect(x, chips_y, cw, chip_h, 8, class_="chip"))
            svg.add(icon(tool.get("icon"), x + 18, chips_y + chip_h / 2, 15, theme.text, tool["name"]))
            svg.add(text(x + 33, chips_y + 21.5, tool["name"], "sans chipt"))
    return svg.render()
