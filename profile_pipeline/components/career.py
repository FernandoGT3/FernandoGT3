"""Career as a `git log --graph`, and the ARIES research as an agent diagram."""

from __future__ import annotations

import hashlib
import math

from ..svg import MONO, SANS, Svg, esc, fmt, rect, text
from ..theme import Theme, mix


def _hash(message: str) -> str:
    return hashlib.sha1(message.encode()).hexdigest()[:7]


def gitgraph(profile: dict, theme: Theme) -> str:
    """Rows are newest first. Lanes: 0 education, 1 career, 2 research.

    No dates are drawn: only the order of commits within a lane is meaningful.
    """
    edu, exp, res = profile["education"], profile["experience"], profile["research"]
    rows = [
        (1, "career", f'feat: {exp[-1]["area"]} @ {exp[-1]["company"]}', "HEAD -> career"),
        (2, "research", f'feat({res["name"].lower()}): LLM multi-agent surveillance of antimicrobial resistance', "research"),
        (0, "education", f'feat: {edu[-1]["degree"]} — {edu[-1]["school"]} · {edu[-1]["status"]}', "education"),
        (1, "career", f'feat: {exp[0]["area"]} @ {exp[0]["company"]}', ""),
        (0, "education", f'feat: {edu[0]["degree"]} — {edu[0]["school"]}', ""),
        (0, "main", "init: hello, world", ""),
    ]
    W, lh, top, lane_w, gx = 900, 40, 62, 22, 34
    H = top + lh * (len(rows) - 1) + 44
    svg = Svg(W, H, "Career drawn as a git log graph",
              "; ".join(m.split(": ", 1)[1] for _, _, m, _ in rows[:-1]))
    svg.use_fonts("mono", "mono-medium")
    colors = [theme.accent, theme.accent2, theme.accent3]
    svg.style(
        f".mono{{font-family:{MONO}}}"
        f".frame{{fill:{theme.surface};stroke:{theme.border}}}"
        f".h{{fill:{theme.text};font-size:14px;font-weight:500}}.hint{{fill:{theme.faint};font-size:11.5px}}"
        f".sha{{fill:{theme.faint};font-size:12.5px}}.msg{{fill:{theme.text};font-size:13px}}"
        f".ref{{font-size:11px;font-weight:500}}"
        ".ln{stroke-width:2.2;fill:none}"
        f".head{{animation:glow 2.2s ease-in-out infinite;transform-box:fill-box;transform-origin:center}}"
        "@keyframes glow{50%{transform:scale(1.6);opacity:.25}}"
    )
    svg.add(rect(.5, .5, W - 1, H - 1, 14, class_="frame"))
    svg.add(text(24, 34, "git log --graph --oneline", "mono h"))
    svg.add(text(24 + 25 * 8.4 + 12, 34, "# order within each branch; dates omitted", "mono hint"))

    ys = [top + 8 + i * lh for i in range(len(rows))]
    lane_x = [gx + k * lane_w for k in range(3)]
    root_y = ys[-1]
    # Lane lines: education from root to its newest commit; career and research fork off.
    def lane_span(k: int) -> tuple[float, float]:
        idx = [i for i, r in enumerate(rows) if r[0] == k]
        return ys[min(idx)], ys[max(idx)]

    e_top, _ = lane_span(0)
    svg.add(f'<path class="ln" stroke="{colors[0]}" d="M{lane_x[0]} {fmt(root_y)}V{fmt(e_top)}"/>')
    c_top, c_bot = lane_span(1)
    svg.add(f'<path class="ln" stroke="{colors[1]}" d="M{lane_x[0]} {fmt(root_y)}C{lane_x[0]} {fmt(root_y - 22)} {lane_x[1]} {fmt(c_bot + 22)} {lane_x[1]} {fmt(c_bot)}V{fmt(c_top)}"/>')
    r_top, _ = lane_span(2)
    fork = ys[2]  # research forks from the Computer Science commit
    svg.add(f'<path class="ln" stroke="{colors[2]}" d="M{lane_x[0]} {fmt(fork)}C{lane_x[0]} {fmt(fork - 20)} {lane_x[2]} {fmt(r_top + 20)} {lane_x[2]} {fmt(r_top)}"/>')

    msg_x = lane_x[2] + 36
    for i, (lane, _, message, ref) in enumerate(rows):
        y, x = ys[i], lane_x[lane]
        col = colors[lane]
        if i == 0:
            svg.add(f'<circle class="head" cx="{x}" cy="{fmt(y)}" r="6" fill="{col}"/>')
        svg.add(f'<circle cx="{x}" cy="{fmt(y)}" r="5.5" fill="{theme.surface}" stroke="{col}" stroke-width="2.4"/>')
        svg.add(text(msg_x, y + 4.5, _hash(message), "mono sha"))
        mx = msg_x + 70
        if ref:
            w = len(ref) * 6.9 + 14
            svg.add(rect(mx, y - 10, w, 20, 10, fill=mix(theme.surface, col, .14), stroke=col, stroke_opacity=".55"))
            svg.add(text(mx + w / 2, y + 4, ref, "mono ref", text_anchor="middle", fill=col))
            mx += w + 10
        svg.add(text(mx, y + 4.5, message, "mono msg"))
    return svg.render()


def aries(profile: dict, theme: Theme) -> str:
    res = profile["research"]
    W, H = 900, 300
    svg = Svg(W, H, f'{res["name"]} research overview', res["summary"] + ". " + ", ".join(res["pillars"]) + ".")
    svg.use_fonts("sans", "sans-medium", "mono", "mono-medium")
    dark = theme.mode == "dark"
    svg.style(
        f".sans{{font-family:{SANS}}}.mono{{font-family:{MONO}}}"
        f".frame{{fill:{theme.surface};stroke:{theme.border}}}"
        f".h{{fill:{theme.text};font-size:14px;font-weight:500}}.hint{{fill:{theme.faint};font-size:11.5px}}"
        f".box{{fill:{theme.bg if dark else theme.surface};stroke:{theme.border}}}"
        f".lbl{{fill:{theme.text};font-size:12.5px;font-weight:500}}.sub{{fill:{theme.muted};font-size:11px}}"
        f".w{{stroke:{theme.faint};stroke-width:1.2;opacity:.7}}"
        f".ag{{fill:{theme.surface};stroke:{theme.accent2};stroke-width:1.6}}"
        f".orc{{fill:{theme.accent2}}}"
        f".talk{{stroke:{theme.accent2};stroke-width:1.4;stroke-dasharray:3 9;animation:t 1.2s linear infinite}}"
        "@keyframes t{to{stroke-dashoffset:-12}}"
        f".pkt{{fill:{theme.accent};animation:mv 3s ease-in-out infinite;opacity:0}}"
        "@keyframes mv{0%{offset-distance:0%;opacity:0}15%,85%{opacity:1}100%{offset-distance:100%;opacity:0}}"
        f".pill{{fill:{mix(theme.surface, theme.accent, .1)};stroke:{theme.border}}}.pt{{fill:{theme.muted};font-size:10.5px}}"
        f".oh{{fill:none;stroke-width:1.6}}"
    )
    svg.add(rect(.5, .5, W - 1, H - 1, 14, class_="frame"))
    svg.add(text(24, 34, f'research/{res["name"].lower()}', "mono h"))
    svg.add(text(24 + (9 + len(res["name"])) * 8.4 + 12, 34, "# One Health · antimicrobial resistance surveillance", "mono hint"))

    cy = 135
    # Sources
    for i, (name, sub) in enumerate([("multi-source", "data acquisition"), ("processing", "& normalization")]):
        x = 24 + i * 150
        svg.add(rect(x, cy - 32, 132, 64, 10, class_="box"))
        svg.add(text(x + 66, cy - 4, name, "sans lbl", text_anchor="middle"))
        svg.add(text(x + 66, cy + 14, sub, "sans sub", text_anchor="middle"))
    # Agents
    ax, ar = 470, 62
    agents = []
    for k in range(5):
        a = -math.pi / 2 + k * 2 * math.pi / 5
        agents.append((ax + ar * math.cos(a) * 1.25, cy + ar * math.sin(a)))
    for i, (x, y) in enumerate(agents):
        svg.add(f'<line class="talk" x1="{ax}" y1="{cy}" x2="{fmt(x)}" y2="{fmt(y)}" style="animation-delay:-{i * .25:.2f}s"/>')
    for x, y in agents:
        svg.add(f'<circle class="ag" cx="{fmt(x)}" cy="{fmt(y)}" r="11"/>')
    svg.add(f'<circle class="orc" cx="{ax}" cy="{cy}" r="16"/>')
    svg.add(text(ax, cy + 4, "LLM", "mono sub", text_anchor="middle", fill=theme.surface))
    svg.add(text(ax, cy + ar + 34, "multi-agent orchestration", "sans lbl", text_anchor="middle"))
    # Output: One Health triad
    ox, oy = 720, cy - 6
    triad = [("human", theme.accent), ("animal", theme.accent2), ("environment", theme.accent3)]
    for i, (name, col) in enumerate(triad):
        a = -math.pi / 2 + i * 2 * math.pi / 3
        x, y = ox + 26 * math.cos(a), oy + 26 * math.sin(a)
        svg.add(f'<circle class="oh" cx="{fmt(x)}" cy="{fmt(y)}" r="30" stroke="{col}" opacity=".85"/>')
    svg.add(text(ox, oy + 80, "surveillance signals", "sans lbl", text_anchor="middle"))
    label_pos = [(ox, oy - 66, "middle"), (ox + 66, oy + 40, "start"), (ox - 66, oy + 40, "end")]
    for (name, col), (lx, ly, anchor) in zip(triad, label_pos):
        svg.add(text(lx, ly, name, "mono sub", text_anchor=anchor, fill=col))
    # Wires + packets
    paths = [f"M156 {cy}H174", f"M306 {cy}C350 {cy} 380 {cy} {ax - 80} {cy}",
             f"M{ax + 80} {cy}C{ax + 120} {cy} 640 {cy} {ox - 58} {cy}"]
    for i, d in enumerate(paths):
        svg.add(f'<path class="w" d="{d}"/>')
        if i:
            svg.add(f'<circle class="pkt" r="3" style="offset-path:path(\'{d}\');animation-delay:{i * .9:.1f}s"/>')
    # Pillars
    widths = [len(p) * 6.1 + 20 for p in res["pillars"]]
    gap = 8
    x = (W - sum(widths) - gap * (len(widths) - 1)) / 2
    for p, w in zip(res["pillars"], widths):
        svg.add(rect(x, H - 44, w, 24, 12, class_="pill"))
        svg.add(text(x + w / 2, H - 28, p, "sans pt", text_anchor="middle"))
        x += w + gap
    return svg.render()
