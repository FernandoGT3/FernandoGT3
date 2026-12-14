"""Narrative pieces: stage badges and the build colophon.

The colophon is the README describing its own construction: the DAG of the
pipeline that produced the page, with numbers taken from the run itself.
"""

from __future__ import annotations

from ..svg import COMPACT, PAD, WIDE, Svg, fmt, node_glyph, panel, rect, text
from ..theme import Theme

# Pipeline stage -> section title. The stage is a small badge next to a native
# Markdown heading: identity without hurting navigation (headings keep anchors).
STAGES = {
    "extract": "About",
    "transform": "Toolbox & trajectory",
    "load": "Research & selected work",
    "observe": "Activity",
    "orchestrate": "Behind this page",
}


def stage_badge(stage: str, index: int, theme: Theme) -> str:
    label = f"{index:02d} · {stage}"
    W, H = int(28 + len(label) * 8.4 + 6), 24
    svg = Svg(W, H, f"Pipeline stage {index:02d}: {stage}", f"Section {STAGES[stage]}")
    svg.use_fonts("mono-medium")
    svg.add(node_glyph(5, H / 2, theme))
    svg.add(text(24, H / 2 + 5, label, "mono w5", font_size=14, fill=theme.accent))
    return svg.render()


def colophon(meta: dict, theme: Theme, compact: bool = False) -> str:
    nodes = [
        ("extract", meta.get("source", "GraphQL")),
        ("validate", "schema"),
        ("transform", "life · stats"),
        ("render", f'{meta.get("svgs", "?")} SVGs'),
        ("test", f'{meta["tests"]} tests' if meta.get("tests", "?") != "?" else "unit · a11y"),
        ("publish", "output"),
    ]
    W = COMPACT if compact else WIDE
    cols = 3 if compact else 6
    gap = 14
    cw = (W - 2 * PAD - gap * (cols - 1)) / cols
    ch = 62
    rows = -(-len(nodes) // cols)
    run = meta.get("run", "local")
    svg = Svg(W, 1000, "How this profile is built",
              "Pipeline: " + " → ".join(f"{n} ({d})" for n, d in nodes) + f". Run {run}, {meta.get('date', '')}.")
    svg.use_fonts("mono", "mono-medium", "sans")
    y0 = panel(svg, theme, "profile_pipeline", "" if compact else "this profile is built like a data product",
               f"run #{run} · {meta.get('date', '')}")
    step = 1.1
    cycle = step * len(nodes) + 3
    svg.style(
        f".nb{{fill:{theme.raised};stroke:{theme.border}}}.nn{{fill:{theme.text}}}.ns{{fill:{theme.muted}}}"
        f".ok{{fill:{theme.accent}}}.okm{{stroke:{theme.bg};stroke-width:1.8;fill:none}}"
        f".ed{{stroke:{theme.faint};stroke-width:1.4}}"
        f".spin{{fill:none;stroke:{theme.accent3};stroke-width:2;stroke-dasharray:14 30;opacity:0;"
        f"transform-box:fill-box;transform-origin:center}}"
        "@keyframes spin{from{transform:rotate(0)}to{transform:rotate(360deg)}}"
        f".foot{{fill:{theme.muted}}}"
    )
    for i, (name, sub) in enumerate(nodes):
        r, c = divmod(i, cols)
        x = PAD + c * (cw + gap)
        y = y0 + r * (ch + gap)
        a, b = i * step / cycle * 100, (i + 1) * step / cycle * 100
        svg.style(
            f"@keyframes r{i}{{0%,{a:.1f}%{{opacity:0}}{a + .1:.1f}%,{b:.1f}%{{opacity:1}}{b + .1:.1f}%,100%{{opacity:0}}}}"
            f"@keyframes c{i}{{0%,{a:.1f}%{{opacity:1}}{a + .1:.1f}%,{b:.1f}%{{opacity:.15}}{b + 1:.1f}%,100%{{opacity:1}}}}"
            f".r{i}{{animation:r{i} {cycle:.1f}s infinite,spin .8s linear infinite}}.c{i}{{animation:c{i} {cycle:.1f}s infinite}}"
        )
        svg.add(rect(x, y, cw, ch, 9, class_="nb"))
        cx, cy = x + 20, y + ch / 2
        svg.add(f'<g class="c{i}"><circle class="ok" cx="{fmt(cx)}" cy="{fmt(cy)}" r="8"/>'
                f'<path class="okm" d="M{fmt(cx - 3.6)} {fmt(cy)}l2.5 2.6 4.8-5"/></g>')
        svg.add(f'<circle class="spin r{i}" cx="{fmt(cx)}" cy="{fmt(cy)}" r="10"/>')
        svg.add(text(x + 36, cy - 3, name, "mono w5 t13 nn"))
        svg.add(text(x + 36, cy + 15, sub, "mono t12 ns"))
        if c < cols - 1 and i < len(nodes) - 1:
            svg.add(f'<line class="ed" x1="{fmt(x + cw)}" y1="{fmt(cy)}" x2="{fmt(x + cw + gap)}" y2="{fmt(cy)}"/>')
    y = y0 + rows * (ch + gap) + 14
    facts = [f'{meta.get("components", "?")} components', "light + dark", "fonts embedded",
             "no third-party services at view time", "rebuilt daily"]
    if compact:
        for k in range(0, len(facts), 2):
            svg.add(text(PAD, y, " · ".join(facts[k:k + 2]), "mono t12 foot"))
            y += 20
        svg.height = y + 6
    else:
        svg.add(text(PAD, y, " · ".join(facts), "mono t12 foot"))
        sha = meta.get("sha", "")
        if sha:
            svg.add(text(W - PAD, y, f"commit {sha[:7]}", "mono t12 foot", text_anchor="end"))
        svg.height = y + 22
    return svg.render()
