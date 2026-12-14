"""Narrative pieces: section dividers and the build colophon.

The colophon is the README describing its own construction: the DAG of the
pipeline that produced the page, with numbers taken from the run itself.
"""

from __future__ import annotations

from ..svg import COMPACT, PAD, WIDE, Svg, fmt, panel, rect, text
from ..theme import Theme

STAGES = {
    "extract": ("who", "profile.toml · GitHub GraphQL"),
    "transform": ("what I work with", "tools · path · research"),
    "load": ("what I've built", "selected open-source work"),
    "observe": ("activity, alive", "last 365 days → Conway's Life"),
    "orchestrate": ("how this page is built", "Python · GitHub Actions"),
}


def divider(stage: str, index: int, theme: Theme, compact: bool = False) -> str:
    title, hint = STAGES[stage]
    W, H = (COMPACT if compact else WIDE), 76
    svg = Svg(W, H, f"Stage {index:02d}: {stage} — {title}", hint)
    svg.use_fonts("sans-semibold", "mono", "mono-medium")
    svg.style(
        f".sp{{stroke:{theme.faint};stroke-width:1.6;stroke-dasharray:3 4}}"
        f".nd{{fill:{theme.bg};stroke:{theme.accent};stroke-width:2}}.nc{{fill:{theme.accent}}}"
        f".ring{{fill:none;stroke:{theme.accent};opacity:.5;transform-box:fill-box;transform-origin:center;"
        "animation:ring 2.8s ease-out infinite}@keyframes ring{from{transform:scale(1);opacity:.5}to{transform:scale(2.4);opacity:0}}"
        f".k{{fill:{theme.accent}}}.ti{{fill:{theme.text}}}.hi{{fill:{theme.muted}}}"
        f".rule{{stroke:{theme.border}}}"
    )
    x = PAD - 6
    svg.add(f'<line class="sp" x1="{x}" y1="0" x2="{x}" y2="{H}"/>')
    svg.add(f'<circle class="ring" cx="{x}" cy="38" r="8"/>')
    svg.add(f'<circle class="nd" cx="{x}" cy="38" r="8"/><circle class="nc" cx="{x}" cy="38" r="3.2"/>')
    svg.add(text(x + 26, 30, f"{index:02d} · {stage}", "mono w5 t13 k"))
    svg.add(text(x + 26, 56, title, "sans w6 ti", font_size=21))
    if not compact:
        svg.add(text(W - PAD, 56, hint, "mono t12 hi", text_anchor="end"))
    svg.add(f'<line class="rule" x1="{x + 26}" y1="{H - 1}" x2="{W - PAD}" y2="{H - 1}"/>')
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
    y0 = panel(svg, theme, "profile_pipeline", "" if compact else "this README is built like a data pipeline",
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
