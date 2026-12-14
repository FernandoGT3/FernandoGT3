"""Header banners: editorial, network (data & AI) and terminal (creative)."""

from __future__ import annotations

import math
import random

from ..svg import DISPLAY, MONO, SANS, Svg, esc, fmt, rect, text
from ..theme import Theme, mix

BASE_CSS = (
    ".sans{{font-family:{sans}}}.display{{font-family:{display};font-weight:700}}"
    ".mono{{font-family:{mono}}}"
).format(sans=SANS, display=DISPLAY, mono=MONO)


def _current(profile: dict) -> str:
    cur = profile["current"]
    return f'{cur["role"]} at {cur["company"]}'


def _degree(profile: dict) -> str:
    cs = profile["education"][-1]
    return f'{cs["degree"]} · {cs["school"]}'


# ---------------------------------------------------------------------------
# A. Editorial
# ---------------------------------------------------------------------------
def editorial(profile: dict, theme: Theme) -> str:
    p = profile["person"]
    svg = Svg(900, 230, f'{p["name"]} — {p["headline"]}',
              f'{_current(profile)}. {_degree(profile)}.')
    svg.use_fonts("display", "sans", "mono-medium")
    svg.style(BASE_CSS)
    svg.style(
        f".lbl{{fill:{theme.accent};font-size:13px;letter-spacing:3px;font-weight:500}}"
        f".name{{fill:{theme.text};font-size:54px;letter-spacing:-1.2px}}"
        f".sub{{fill:{theme.muted};font-size:18px}}"
        f".edge{{stroke:{theme.faint};stroke-width:1;opacity:.55}}"
        f".node{{fill:{theme.bg};stroke:{theme.accent};stroke-width:1.6}}"
        f".hub{{fill:{theme.accent}}}"
        f".pulse{{fill:{theme.accent2};offset-rotate:0deg;animation:travel 6s ease-in-out infinite}}"
        "@keyframes travel{0%{offset-distance:0%;opacity:0}10%{opacity:1}90%{opacity:1}100%{offset-distance:100%;opacity:0}}"
        f".rule{{stroke:url(#rule);stroke-width:2}}"
    )
    svg.define(
        f'<linearGradient id="rule" x1="0" x2="1"><stop offset="0" stop-color="{theme.accent}"/>'
        f'<stop offset=".45" stop-color="{theme.accent2}"/><stop offset="1" stop-color="{theme.accent2}" stop-opacity="0"/></linearGradient>'
    )
    svg.add(text(0, 44, p["headline"].upper(), "mono lbl"))
    svg.add(text(-3, 112, p["name"], "display name"))
    svg.add(text(0, 152, _current(profile), "sans sub"))
    svg.add(text(0, 180, _degree(profile), "sans sub"))
    svg.add('<line class="rule" x1="0" y1="214" x2="900" y2="214"/>')

    # A small constellation: the "graph" signature, kept quiet.
    rng = random.Random(11)
    nodes = [(760 + 95 * math.cos(a) * rng.uniform(.55, 1), 110 + 78 * math.sin(a) * rng.uniform(.55, 1))
             for a in [i * 2 * math.pi / 9 for i in range(9)]]
    hub = (760, 110)
    edges = [(hub, n) for n in nodes] + [(nodes[i], nodes[(i + 1) % 9]) for i in range(0, 9, 2)]
    for a, b in edges:
        svg.add(f'<line class="edge" x1="{fmt(a[0])}" y1="{fmt(a[1])}" x2="{fmt(b[0])}" y2="{fmt(b[1])}"/>')
    for i, (x, y) in enumerate(nodes[:4]):
        path = f"M{fmt(hub[0])} {fmt(hub[1])}L{fmt(x)} {fmt(y)}"
        svg.add(f'<circle class="pulse" r="2.6" style="offset-path:path(\'{path}\');animation-delay:{i * 1.5}s"/>')
    for x, y in nodes:
        svg.add(f'<circle class="node" cx="{fmt(x)}" cy="{fmt(y)}" r="4.5"/>')
    svg.add(f'<circle class="hub" cx="{hub[0]}" cy="{hub[1]}" r="7"/>')
    return svg.render()


# ---------------------------------------------------------------------------
# B. Network (Data Engineering & AI)
# ---------------------------------------------------------------------------
DOMAINS = [
    ("Data Engineering", "Data Eng"),
    ("Big Data & Analytics", "Big Data"),
    ("Artificial Intelligence", "AI"),
    ("Cloud Computing", "Cloud"),
    ("LLMs & Multi-Agent Systems", "LLM Agents"),
    ("Data Architecture", "Data Arch"),
    ("Software Engineering", "Software"),
    ("Automation & CI/CD", "CI/CD"),
]
CROSS = [(0, 3), (0, 5), (1, 0), (2, 4), (3, 2), (6, 7), (5, 1), (4, 6)]


def network(profile: dict, theme: Theme, width: int = 900, height: int = 360) -> str:
    p = profile["person"]
    svg = Svg(width, height, f'{p["name"]} — {p["headline"]}',
              f'{_current(profile)}. Network of focus areas: ' + ", ".join(d for d, _ in DOMAINS) + ".")
    svg.use_fonts("display", "sans", "sans-medium", "mono", "mono-medium")
    dark = theme.mode == "dark"
    svg.style(BASE_CSS)
    svg.style(
        f".card{{fill:url(#bg);stroke:{theme.border}}}"
        f".kick{{fill:{theme.accent};font-size:13px;font-weight:500}}"
        f".name{{fill:{theme.text};font-size:46px;letter-spacing:-1px}}"
        f".head{{fill:{theme.text};font-size:17px;font-weight:500}}"
        f".body{{fill:{theme.muted};font-size:14.5px}}"
        f".chip{{fill:{theme.surface};stroke:{theme.border}}}"
        f".chipt{{fill:{theme.muted};font-size:12px}}"
        f".e{{stroke:{theme.faint};stroke-width:1;opacity:.45}}"
        f".x{{stroke:{theme.accent2};stroke-width:1;opacity:.35;stroke-dasharray:2 4}}"
        f".spoke{{stroke:url(#spoke);stroke-width:1.4;stroke-dasharray:4 120;animation:flow 3.2s linear infinite}}"
        "@keyframes flow{to{stroke-dashoffset:-124}}"
        f".dn{{fill:{theme.surface};stroke:{theme.accent};stroke-width:1.5}}"
        f".leaf{{fill:{theme.faint}}}"
        f".me{{fill:{theme.accent}}}.halo{{fill:{theme.accent};opacity:.18;transform-origin:center;transform-box:fill-box;animation:breath 4s ease-in-out infinite}}"
        "@keyframes breath{50%{transform:scale(1.35);opacity:.05}}"
        f".dl{{fill:{theme.text};font-size:12px;font-weight:500}}"
        f".dot{{fill:{theme.faint};opacity:{'.22' if dark else '.35'}}}"
    )
    top = mix(theme.surface, theme.accent, .06 if dark else .03)
    svg.define(
        f'<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{top}"/>'
        f'<stop offset="1" stop-color="{theme.bg}"/></linearGradient>'
        f'<linearGradient id="spoke" x1="0" x2="1"><stop offset="0" stop-color="{theme.accent}"/>'
        f'<stop offset="1" stop-color="{theme.accent2}"/></linearGradient>'
        f'<pattern id="dots" width="18" height="18" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" class="dot"/></pattern>'
    )
    svg.add(rect(.5, .5, width - 1, height - 1, 14, class_="card"))
    svg.add(rect(440, 1, width - 441, height - 2, 0, fill="url(#dots)"))

    # Left: identity
    x0 = 40
    svg.add(text(x0, 62, "> profile --init", "mono kick"))
    first, _, last = p["name"].rpartition(" ")
    svg.add(text(x0 - 2, 116, first, "display name"))
    svg.add(text(x0 - 2, 164, last, "display name"))
    svg.add(text(x0, 202, p["headline"], "sans head"))
    words, line, lines = p["tagline"].split(), "", []
    for w in words:
        if len(line) + len(w) > 46:
            lines.append(line)
            line = ""
        line = f"{line} {w}".strip()
    lines.append(line)
    for i, ln in enumerate(lines):
        svg.add(text(x0, 230 + i * 21, ln, "sans body"))
    chips = [profile["current"]["company"], f'CS · {profile["education"][-1]["school"]}']
    cx = x0
    for c in chips:
        w = 16 + len(c) * 7.1
        svg.add(rect(cx, 290, w, 28, 14, class_="chip"))
        svg.add(text(cx + w / 2, 308.5, c, "sans chipt", text_anchor="middle"))
        cx += w + 10

    # Right: focus graph
    cx0, cy0 = 675, height / 2
    rx, ry = 165, 122
    pos = []
    for i in range(len(DOMAINS)):
        a = -math.pi / 2 + i * 2 * math.pi / len(DOMAINS)
        pos.append((cx0 + rx * math.cos(a), cy0 + ry * math.sin(a), a))
    rng = random.Random(5)
    for (x, y, a) in pos:
        for k in range(3):
            aa = a + rng.choice((-1, 1)) * rng.uniform(.9, 1.6)  # sideways, away from the label
            r = rng.uniform(26, 44)
            lx, ly = x + r * math.cos(aa), y + r * math.sin(aa) * .8
            svg.add(f'<line class="e" x1="{fmt(x)}" y1="{fmt(y)}" x2="{fmt(lx)}" y2="{fmt(ly)}"/>')
            svg.add(f'<circle class="leaf" cx="{fmt(lx)}" cy="{fmt(ly)}" r="{fmt(rng.uniform(1.6, 2.8))}"/>')
    for a, b in CROSS:
        (x1, y1, _), (x2, y2, _) = pos[a], pos[b]
        svg.add(f'<path class="x" d="M{fmt(x1)} {fmt(y1)}Q{fmt(cx0)} {fmt(cy0)} {fmt(x2)} {fmt(y2)}"/>')
    for i, (x, y, _) in enumerate(pos):
        svg.add(f'<line class="e" x1="{fmt(cx0)}" y1="{fmt(cy0)}" x2="{fmt(x)}" y2="{fmt(y)}"/>')
        svg.add(f'<line class="spoke" x1="{fmt(cx0)}" y1="{fmt(cy0)}" x2="{fmt(x)}" y2="{fmt(y)}" '
                f'style="animation-delay:-{i * .4:.1f}s"/>')
    svg.add(f'<circle class="halo" cx="{fmt(cx0)}" cy="{fmt(cy0)}" r="20"/>')
    svg.add(f'<circle class="me" cx="{fmt(cx0)}" cy="{fmt(cy0)}" r="9"/>')
    for (x, y, a), (_, short) in zip(pos, DOMAINS):
        svg.add(f'<circle class="dn" cx="{fmt(x)}" cy="{fmt(y)}" r="6"/>')
        cos = math.cos(a)
        anchor = "middle" if abs(cos) < .3 else ("start" if cos > 0 else "end")
        dx = 0 if anchor == "middle" else (11 if cos > 0 else -11)
        dy = -13 if math.sin(a) < -.5 else (21 if math.sin(a) > .5 else 4)
        svg.add(text(x + dx, y + dy, short, "mono dl", text_anchor=anchor))
    return svg.render()


# ---------------------------------------------------------------------------
# C. Terminal (creative)
# ---------------------------------------------------------------------------
def terminal(profile: dict, theme: Theme) -> str:
    p, cur, research = profile["person"], profile["current"], profile["research"]
    edu = profile["education"]
    lines: list[tuple[str, str]] = [
        ("cmd", "whoami"),
        ("out", f'{p["name"]} — {cur["role"]} @ {cur["company"]}'),
        ("cmd", "cat focus.txt"),
        ("out", "data engineering · big data & analytics · AI · cloud · LLM multi-agent systems"),
        ("cmd", "ls education/"),
        ("out", "bsc-computer-science@unifesp (2026)   bsc-science-and-technology@unifesp"),
        ("cmd", f'./{research["name"].lower()} --status'),
        ("ok", "research: LLM multi-agent surveillance of antimicrobial resistance · One Health"),
    ]
    W, lh, top = 900, 27, 84
    H = top + lh * (len(lines) + 1) + 18
    svg = Svg(W, H, f'Terminal introducing {p["name"]}',
              " ".join(t for _, t in lines))
    svg.use_fonts("mono", "mono-medium")
    svg.style(BASE_CSS)
    svg.style(
        f".win{{fill:{theme.surface};stroke:{theme.border}}}"
        f".bar{{fill:{mix(theme.surface, theme.text, .04)}}}"
        f".ttl{{fill:{theme.faint};font-size:12px}}"
        f".t{{font-size:15px}}.prompt{{fill:{theme.accent3};font-weight:500}}.cmd{{fill:{theme.text}}}"
        f".out{{fill:{theme.muted}}}.ok{{fill:{theme.accent2}}}.dot{{fill:{theme.accent}}}"
        f".cur{{fill:{theme.accent};animation:blink 1.1s steps(1) infinite}}"
        "@keyframes blink{50%{opacity:0}}"
        ".clip{transform-box:fill-box;transform-origin:left}"
    )
    svg.add(rect(.5, .5, W - 1, H - 1, 12, class_="win"))
    svg.add(f'<path class="bar" d="M12.5 .5H{W - 12.5}a12 12 0 0 1 12 12V40H.5V12.5a12 12 0 0 1 12-12z"/>')
    for i, c in enumerate(["#ff5f57", "#febc2e", "#28c840"]):
        svg.add(f'<circle cx="{22 + i * 20}" cy="20.5" r="6" fill="{c}"/>')
    svg.add(text(W / 2, 25, f'{p["handle"].lower()}@github: ~', "mono ttl", text_anchor="middle"))

    cycle = 18.0
    t = 0.6
    css = []
    char_w = 9.03
    for i, (kind, content) in enumerate(lines):
        y = top + i * lh
        prompt = "$ " if kind == "cmd" else ("● " if kind == "ok" else "")
        full = prompt + content
        dur = (len(full) * (0.055 if kind == "cmd" else 0.012)) + 0.15
        start, end = t / cycle * 100, (t + dur) / cycle * 100
        t += dur + (0.35 if kind == "cmd" else 0.5)
        n = max(1, len(full))
        css.append(
            f"@keyframes k{i}{{0%,{start:.2f}%{{transform:scaleX(0);animation-timing-function:steps({n},end)}}"
            f"{end:.2f}%,95%{{transform:scaleX(1)}}96%,100%{{transform:scaleX(0)}}}}"
            f".c{i}{{animation:k{i} {cycle}s infinite}}"
        )
        svg.define(f'<clipPath id="l{i}"><rect class="clip c{i}" x="28" y="{y - 18}" width="{fmt(n * char_w + 4)}" height="{lh}"/></clipPath>')
        spans = ""
        if kind == "cmd":
            spans = f'<tspan class="prompt">$ </tspan><tspan class="cmd">{esc(content)}</tspan>'
        elif kind == "ok":
            spans = f'<tspan class="dot">● </tspan><tspan class="ok">{esc(content)}</tspan>'
        else:
            spans = f'<tspan class="out">{esc(content)}</tspan>'
        svg.add(f'<text class="mono t" x="30" y="{y}" clip-path="url(#l{i})" xml:space="preserve">{spans}</text>')
    y = top + len(lines) * lh
    svg.add(f'<text class="mono t" x="30" y="{y}"><tspan class="prompt">$ </tspan></text>')
    svg.add(rect(30 + 2 * char_w, y - 15, 9, 19, 1, class_="cur"))
    svg.style("".join(css))
    return svg.render()
