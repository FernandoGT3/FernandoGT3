"""Trajectory as `git log --graph --topo-order`, and ARIES as a concept map.

The git graph is topological, never chronological: only the order of commits
inside one branch carries meaning, so no dates or durations are implied.
"""

from __future__ import annotations

import hashlib
import math

from ..svg import COMPACT, PAD, WIDE, Svg, fmt, panel, pill, rect, text, text_width
from ..theme import Theme, mix


def _sha(message: str) -> str:
    return hashlib.sha1(message.encode()).hexdigest()[:7]


def _wrap(words: str, limit: int) -> list[str]:
    lines, line = [], ""
    for w in words.split():
        if line and len(line) + 1 + len(w) > limit:
            lines.append(line)
            line = w
        else:
            line = f"{line} {w}".strip()
    return lines + [line]


def _rows(profile: dict) -> tuple[list[dict], dict[str, int]]:
    branches = {b["branch"]: b for b in profile["path"]}
    lanes = {"career": 0, "education": 1, "research": 2}
    order = ["career", "research", "education"]
    rows = []
    for name in order:
        b = branches.get(name)
        if not b:
            continue
        for k, msg in enumerate(b["commits"]):
            rows.append({"lane": lanes[name], "branch": name, "msg": f"feat({name}): {msg}", "raw": msg,
                         "ref": ("HEAD -> " + name if name == "career" else name) if k == 0 else ""})
    rows.append({"lane": 0, "branch": "main", "msg": "init: hello, world", "raw": "init", "ref": ""})
    return rows, lanes


def path_summary(profile: dict) -> str:
    """Plain-language version of the git graph (alt text and <desc>)."""
    parts = []
    for b in profile["path"]:
        commits = b["commits"]
        text_ = commits[0] + (f"; earlier: {'; '.join(commits[1:])}" if len(commits) > 1 else "")
        parts.append(f'{b["branch"].capitalize()}: {text_}')
    return (". ".join(parts) + ". Drawn as a git log graph; only the order within each branch is meaningful, "
            "no dates.")


def gitgraph(profile: dict, theme: Theme, compact: bool = False) -> str:
    rows, lanes = _rows(profile)
    W = COMPACT if compact else WIDE
    lh = 84 if compact else 40
    lane_w = 20
    gx = PAD + 8
    msg_x = gx + lane_w * 2 + 26
    char = 7.8
    limit = int((W - msg_x - PAD) / char)
    H = 52 + PAD + 8 + lh * (len(rows) - 1) + (40 if compact else 30) + 22
    svg = Svg(W, H, "Career, education and research drawn as a git log graph", path_summary(profile))
    svg.use_fonts("mono", "mono-medium")
    y0 = panel(svg, theme, "git log --graph", "" if compact else "--topo-order · order within a branch only, no dates")
    colors = {"career": theme.accent, "education": theme.accent2, "research": theme.accent3, "main": theme.accent}
    svg.style(
        f".sha{{fill:{theme.muted}}}.msg{{fill:{theme.text}}}"
        ".ln{stroke-width:2.2;fill:none}"
        f".trav{{offset-rotate:0deg;animation:trav 2.2s ease-in-out infinite;opacity:0}}"
        "@keyframes trav{0%{offset-distance:0%;opacity:0}10%,85%{opacity:1}100%{offset-distance:100%;opacity:0}}"
        f".hl{{fill:{theme.accent};opacity:0}}"
        ".head{animation:glow 2.4s ease-in-out infinite;transform-box:fill-box;transform-origin:center}"
        "@keyframes glow{50%{transform:scale(1.7);opacity:.2}}"
    )
    ys = [y0 + 8 + i * lh for i in range(len(rows))]
    lx = [gx + k * lane_w for k in range(3)]
    n = len(rows)

    def idx(branch: str) -> list[int]:
        return [i for i, r in enumerate(rows) if r["branch"] == branch]

    root = ys[-1]
    paths = []
    car = idx("career")
    if car:
        paths.append(("career", f"M{lx[0]} {fmt(root)}V{fmt(ys[car[0]])}", 0))
    edu = idx("education")
    if edu:
        bot, top = ys[edu[-1]], ys[edu[0]]
        paths.append(("education", f"M{lx[0]} {fmt(root)}C{lx[0]} {fmt(root - 18)} {lx[1]} {fmt(bot + 18)} {lx[1]} {fmt(bot)}V{fmt(top)}", .3))
    res = idx("research")
    if res and edu:
        fork = ys[edu[0]]
        top = ys[res[0]]
        paths.append(("research", f"M{lx[1]} {fmt(fork)}C{lx[1]} {fmt(fork - 18)} {lx[2]} {fmt(top + 18)} {lx[2]} {fmt(top)}", 1.1))
    for branch, d, dl in paths:
        svg.add(f'<path class="ln" stroke="{colors[branch]}" d="{d}"/>')
        svg.add(f'<circle class="trav" r="3" fill="{colors[branch]}" style="offset-path:path(\'{d}\');animation-delay:{dl * 2:.1f}s"/>')
    # history replay: rows light up from the root to HEAD, then rest
    step, cycle = .45, n * .45 + 5
    for i in range(n):
        a = (n - 1 - i) * step / cycle * 100
        svg.style(f"@keyframes h{i}{{0%,{a:.1f}%{{opacity:0}}{a + 2:.1f}%{{opacity:.13}}{a + 9:.1f}%,100%{{opacity:0}}}}"
                  f".h{i}{{animation:h{i} {cycle:.1f}s ease-out infinite}}")
        svg.add(rect(PAD - 8, ys[i] - lh / 2 + 3, W - 2 * PAD + 16, lh - 6, 6, class_=f"hl h{i}"))

    for i, r in enumerate(rows):
        y, x = ys[i], lx[r["lane"]]
        col = colors[r["branch"]]
        parts = []
        if i == 0:
            parts.append(f'<circle class="head" cx="{x}" cy="{fmt(y)}" r="6" fill="{col}"/>')
        parts.append(f'<circle cx="{x}" cy="{fmt(y)}" r="5.5" fill="{theme.surface}" stroke="{col}" stroke-width="2.4"/>')
        parts.append(text(msg_x, y + 4.5, _sha(r["msg"]), "mono t13 sha"))
        mx = msg_x + 70
        if r["ref"]:
            markup, w = pill(mx, y, r["ref"], theme, col, 12)
            parts.append(markup)
            mx += w + 10
        if compact:
            for k, line in enumerate(_wrap(r["msg"], limit)[:3]):
                parts.append(text(msg_x, y + 26 + 19 * k, line, "mono t13 msg"))
        else:
            parts.append(text(mx, y + 4.5, r["msg"], "mono t13 msg"))
        svg.add("".join(parts))
    return svg.render()


def gitgraph_compact(profile: dict, theme: Theme) -> str:
    return gitgraph(profile, theme, compact=True)


# ---------------------------------------------------------------------------
# ARIES — conceptual overview
# ---------------------------------------------------------------------------
def _aries_styles(svg: Svg, theme: Theme) -> None:
    svg.use_fonts("sans", "sans-medium", "mono", "mono-medium")
    svg.style(
        f".ink{{fill:{theme.text}}}.mut{{fill:{theme.muted}}}"
        f".card{{fill:{theme.raised};stroke:{theme.border}}}"
        f".w{{stroke:{theme.faint};stroke-width:1.4}}"
        f".src{{fill:none;stroke:{theme.accent};stroke-width:1.5}}"
        f".ag{{fill:{theme.raised};stroke:{theme.accent2};stroke-width:1.6}}.orc{{fill:{theme.accent2}}}"
        f".talk{{stroke:{theme.accent2};stroke-width:1.3;stroke-dasharray:2 6;animation:talk 1.2s linear infinite}}"
        "@keyframes talk{to{stroke-dashoffset:-8}}"
        f".pkt{{fill:{theme.accent};animation:mv 3.2s ease-in-out infinite;opacity:0}}"
        "@keyframes mv{0%{offset-distance:0%;opacity:0}15%,85%{opacity:1}100%{offset-distance:100%;opacity:0}}"
        f".loop{{stroke:{theme.accent3};stroke-width:1.4;stroke-dasharray:4 4;fill:none;animation:talk 1.6s linear infinite}}"
        f".layer{{fill:{mix(theme.surface, theme.bg, .5)};stroke:{theme.border}}}"
    )


def _sources(svg: Svg, theme: Theme, cx: float, cy: float) -> None:
    # document, database, globe: "heterogeneous sources", nothing specific
    svg.add(f'<path class="src" d="M{fmt(cx - 46)} {fmt(cy - 14)}h14l6 6v22h-20z M{fmt(cx - 42)} {fmt(cy - 2)}h12M{fmt(cx - 42)} {fmt(cy + 4)}h12"/>')
    svg.add(f'<ellipse class="src" cx="{fmt(cx)}" cy="{fmt(cy - 10)}" rx="11" ry="4"/>'
            f'<path class="src" d="M{fmt(cx - 11)} {fmt(cy - 10)}v20c0 5 22 5 22 0v-20M{fmt(cx - 11)} {fmt(cy)}c0 5 22 5 22 0"/>')
    svg.add(f'<circle class="src" cx="{fmt(cx + 42)}" cy="{fmt(cy)}" r="13"/>'
            f'<path class="src" d="M{fmt(cx + 29)} {fmt(cy)}h26M{fmt(cx + 42)} {fmt(cy - 13)}c-8 8-8 18 0 26c8-8 8-18 0-26"/>')


def _agents(svg: Svg, theme: Theme, cx: float, cy: float) -> None:
    pts = [(cx + 46 * math.cos(-math.pi / 2 + k * 2 * math.pi / 5), cy + 30 * math.sin(-math.pi / 2 + k * 2 * math.pi / 5))
           for k in range(5)]
    for i, (x, y) in enumerate(pts):
        svg.add(f'<line class="talk" x1="{fmt(cx)}" y1="{fmt(cy)}" x2="{fmt(x)}" y2="{fmt(y)}" style="animation-delay:-{i * .25:.2f}s"/>')
    for x, y in pts:
        svg.add(f'<circle class="ag" cx="{fmt(x)}" cy="{fmt(y)}" r="8"/>')
    svg.add(f'<circle class="orc" cx="{fmt(cx)}" cy="{fmt(cy)}" r="12"/>')


def _triad(svg: Svg, theme: Theme, cx: float, cy: float) -> None:
    for i, col in enumerate((theme.accent, theme.accent2, theme.accent3)):
        a = -math.pi / 2 + i * 2 * math.pi / 3
        svg.add(f'<circle cx="{fmt(cx + 15 * math.cos(a))}" cy="{fmt(cy + 15 * math.sin(a))}" r="19" stroke="{col}" stroke-width="1.6"/>')


def aries(profile: dict, theme: Theme, compact: bool = False) -> str:
    res = profile["research"]
    W = COMPACT if compact else WIDE
    names = res["stages"]
    subs = ["multiple data sources", "orchestrated LLM agents", "human · animal · environment"]
    svg = Svg(W, 1000, f'{res["name"]} research, conceptual overview',
              res["summary"] + " Flow: " + " → ".join(names) + ". Layers: " + ", ".join(res["layers"]) + ".")
    _aries_styles(svg, theme)
    y0 = panel(svg, theme, f'research/{res["name"].lower()}', "conceptual overview", "" if compact else "One Health")
    draw = (_sources, _agents, _triad)
    if compact:
        cw, ch = W - 2 * PAD, 108
        ys = [y0 + i * (ch + 30) for i in range(3)]
        for i in range(3):
            svg.add(rect(PAD, ys[i], cw, ch, 10, class_="card"))
            draw[i](svg, theme, PAD + 80, ys[i] + ch / 2)
            svg.add(text(PAD + 170, ys[i] + ch / 2 - 4, names[i], "sans w5 t15 ink"))
            svg.add(text(PAD + 170, ys[i] + ch / 2 + 16, subs[i], "mono t12 mut"))
            if i < 2:
                d = f"M{W / 2} {fmt(ys[i] + ch + 2)}V{fmt(ys[i + 1] - 2)}"
                svg.add(f'<path class="w" d="{d}"/><circle class="pkt" r="3" style="offset-path:path(\'{d}\');animation-delay:{i * .8}s"/>')
        y = ys[-1] + ch + 16
    else:
        cw, ch, gap = 236, 150, 46
        xs = [PAD + i * (cw + gap) for i in range(3)]
        for i in range(3):
            svg.add(rect(xs[i], y0, cw, ch, 10, class_="card"))
            draw[i](svg, theme, xs[i] + cw / 2, y0 + 54)
            svg.add(text(xs[i] + cw / 2, y0 + 112, names[i], "sans w5 t15 ink", text_anchor="middle"))
            svg.add(text(xs[i] + cw / 2, y0 + 132, subs[i], "mono t12 mut", text_anchor="middle"))
            if i < 2:
                d = f"M{fmt(xs[i] + cw + 4)} {fmt(y0 + ch / 2)}H{fmt(xs[i + 1] - 4)}"
                svg.add(f'<path class="w" d="{d}"/><circle class="pkt" r="3" style="offset-path:path(\'{d}\');animation-delay:{i * .8}s"/>')
        # evaluation feedback loop: surveillance -> agents
        lx1, lx2 = xs[2] + cw / 2, xs[1] + cw / 2
        loop = f"M{fmt(lx1)} {fmt(y0 + ch + 2)}C{fmt(lx1)} {fmt(y0 + ch + 30)} {fmt(lx2)} {fmt(y0 + ch + 30)} {fmt(lx2)} {fmt(y0 + ch + 2)}"
        svg.add(f'<path class="loop" d="{loop}"/>')
        svg.add(text((lx1 + lx2) / 2, y0 + ch + 44, "evaluation loop", "mono t12 mut", text_anchor="middle"))
        y = y0 + ch + 66
    # platform layer
    svg.add(text(PAD, y + 4, "layers", "mono w5 t13", fill=theme.accent))
    x, ly = PAD + 64, y
    for layer in res["layers"]:
        w = text_width(layer, 12, True) + 18
        if x + w > W - PAD:
            x, ly = PAD + 64, ly + 30
        markup, w = pill(x, ly, layer, theme, theme.muted, 12)
        svg.add(markup)
        x += w + 8
    svg.height = ly + 30
    return svg.render()


def aries_compact(profile: dict, theme: Theme) -> str:
    return aries(profile, theme, compact=True)
