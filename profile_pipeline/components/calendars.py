"""Creative takes on the contribution calendar.

* dag_grid   - the year as an Airflow-style grid view: weeks are DAG runs,
               days are task instances, bars are run "size".
* life       - the calendar seeds Conway's Game of Life on a torus and is
               re-streamed one week per tick (a nod to Rainbow-Game-of-Life).
"""

from __future__ import annotations

import colorsys
import math

from ..data import Calendar
from ..svg import MONO, SANS, Svg, fmt, rect, text
from ..theme import Theme, mix

MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def _month_labels(cal: Calendar) -> list[tuple[int, str]]:
    out, last = [], None
    for i, week in enumerate(cal.weeks):
        m = week[0].date.month
        if m != last and week[0].date.day <= 7:
            out.append((i, MONTHS[m - 1]))
        last = m
    return out


# ---------------------------------------------------------------------------
def dag_grid(cal: Calendar, theme: Theme) -> str:
    W = 900
    left, right = 58, 20
    n = len(cal.weeks)
    step = (W - left - right) / n
    cell = step * 0.78
    bars_top, bars_h = 92, 54
    grid_top = bars_top + bars_h + 10
    H = grid_top + 7 * step + 64
    totals = cal.weekly_totals()
    peak = max(totals) or 1

    desc = (f"{cal.total} contributions in the last year, {cal.active_days} active days, "
            f"longest streak {cal.longest_streak} days, busiest weekday {cal.busiest_weekday}.")
    svg = Svg(W, round(H), "Contribution calendar drawn as an Airflow grid view", desc)
    svg.use_fonts("sans", "sans-medium", "mono", "mono-medium")
    dark = theme.mode == "dark"
    svg.style(
        f".sans{{font-family:{SANS}}}.mono{{font-family:{MONO}}}"
        f".frame{{fill:{theme.surface};stroke:{theme.border}}}"
        f".k{{fill:{theme.faint};font-size:12px}}.v{{fill:{theme.text};font-size:12px;font-weight:500}}"
        f".stat{{fill:{theme.text};font-size:20px;font-weight:600}}.statl{{fill:{theme.muted};font-size:11.5px}}"
        f".bar{{fill:{theme.accent};opacity:.7}}.rl{{fill:{theme.faint};font-size:10.5px}}"
        f".axis{{stroke:{theme.border}}}"
        ".run{animation:bf 16s infinite backwards}"
        "@keyframes bf{0%{opacity:.3}3%{opacity:1}92%{opacity:1}97%,100%{opacity:.3}}"
        f".live{{fill:none;stroke:{theme.levels[3]};stroke-width:1.5;animation:pulse 1.4s ease-in-out infinite}}"
        "@keyframes pulse{50%{opacity:.2}}"
        f".lg{{fill:{theme.muted};font-size:11px}}"
    )
    svg.add(rect(.5, .5, W - 1, H - 1, 14, class_="frame"))
    # Header: DAG metadata
    meta = [("dag_id", "contributions"), ("schedule", "@daily"), ("runs", str(n)),
            ("source", "GitHub GraphQL" if cal.source == "github" else "sample data")]
    x = 24
    for k, v in meta:
        svg.add(f'<text x="{x}" y="34" class="mono"><tspan class="k">{k}: </tspan><tspan class="v">{v}</tspan></text>')
        x += (len(k) + len(v) + 2) * 7.3 + 22
    stats = [(f"{cal.total:,}", "contributions"), (str(cal.active_days), "active days"),
             (f"{cal.longest_streak}d", "longest streak"), (cal.busiest_weekday[:3], "busiest day")]
    for i, (v, l) in enumerate(stats):
        sx = 24 + i * 150
        svg.add(text(sx, 70, v, "sans stat"))
        svg.add(text(sx + len(v) * 12.5 + 8, 70, l, "sans statl"))

    # Bars (run size) + task instances
    for i, week in enumerate(cal.weeks):
        gx = left + i * step
        h = bars_h * math.log1p(totals[i]) / math.log1p(peak) if totals[i] else 1.5
        parts = [rect(gx, bars_top + bars_h - h, cell, h, 1.5, class_="bar")]
        for day in week:
            row = (day.date.weekday() + 1) % 7
            parts.append(rect(gx, grid_top + row * step, cell, cell, 2.5, fill=theme.levels[day.level]))
        svg.add(f'<g class="run" style="animation-delay:{i * 0.04:.2f}s">{"".join(parts)}</g>')
    last = cal.weeks[-1][-1]
    lrow = (last.date.weekday() + 1) % 7
    svg.add(rect(left + (n - 1) * step - 1.5, grid_top + lrow * step - 1.5, cell + 3, cell + 3, 3.5, class_="live"))
    svg.add(f'<line class="axis" x1="{left}" y1="{bars_top + bars_h + .5}" x2="{W - right}" y2="{bars_top + bars_h + .5}"/>')
    for row, label in ((1, "mon"), (3, "wed"), (5, "fri")):
        svg.add(text(left - 10, grid_top + row * step + cell * .8, label, "mono rl", text_anchor="end"))
    svg.add(text(left - 10, bars_top + bars_h - 2, "size", "mono rl", text_anchor="end"))
    for i, m in _month_labels(cal):
        svg.add(text(left + i * step, grid_top + 7 * step + 14, m, "mono rl"))
    # Legend (Airflow-like state names)
    ly = H - 22
    svg.add(text(left, ly + 9, "no_status", "mono lg"))
    lx = left + 76
    svg.add(text(lx + 5 * 16 + 6, ly + 9, "success", "mono lg"))
    for k in range(5):
        svg.add(rect(lx + k * 16, ly, 11, 11, 2.5, fill=theme.levels[k]))
    svg.add(text(W - right, ly + 9, "one column = one weekly run · one square = one daily task", "sans lg", text_anchor="end"))
    return svg.render()


# ---------------------------------------------------------------------------
def life_frames(cal: Calendar, generations: int = 64, inject_level: int = 2) -> list[list[list[bool]]]:
    cols, rows = len(cal.weeks), 7
    seed = [[False] * cols for _ in range(rows)]
    level = [[0] * cols for _ in range(rows)]
    for c, week in enumerate(cal.weeks):
        for day in week:
            r = (day.date.weekday() + 1) % 7
            seed[r][c] = day.level >= 1
            level[r][c] = day.level
    frames = [seed]
    board = [row[:] for row in seed]
    for t in range(1, generations):
        nxt = [[False] * cols for _ in range(rows)]
        for r in range(rows):
            for c in range(cols):
                n = sum(board[(r + dr) % rows][(c + dc) % cols]
                        for dr in (-1, 0, 1) for dc in (-1, 0, 1) if dr or dc)
                nxt[r][c] = n == 3 or (board[r][c] and n == 2)
        # Stream the calendar back in, one week per tick.
        c = t % cols
        for r in range(rows):
            if level[r][c] >= inject_level:
                nxt[r][c] = True
        board = nxt
        frames.append(board)
    return frames


def life(cal: Calendar, theme: Theme, sweeps: int = 1, tick: float = 0.18) -> str:
    W = 900
    cols = len(cal.weeks)
    step = (W - 48) // cols  # integral step keeps the <pattern> grid aligned
    left = (W - step * cols) // 2
    right = W - left - step * cols
    cell = round(step * 0.8)
    top = 64
    H = top + 7 * step + 46
    generations = sweeps * cols
    frames = life_frames(cal, generations)
    svg = Svg(W, round(H), "Contribution calendar evolving as Conway's Game of Life",
              "Each active day seeds a live cell; the calendar is re-streamed one week per generation.")
    svg.use_fonts("sans", "mono", "mono-medium")
    dark = theme.mode == "dark"
    dur = generations * tick
    svg.style(
        f".sans{{font-family:{SANS}}}.mono{{font-family:{MONO}}}"
        f".frame{{fill:{theme.surface};stroke:{theme.border}}}"
        f".h{{fill:{theme.text};font-size:14px;font-weight:500}}.hint{{fill:{theme.faint};font-size:11.5px}}"
        f".gen{{fill:{theme.muted};font-size:11.5px}}"
        f".dead{{fill:{theme.levels[0]}}}"
        ".c{opacity:0}.c.a{opacity:1}"
    )
    svg.add(rect(.5, .5, W - 1, H - 1, 14, class_="frame"))
    svg.add(text(24, 34, "life.run(calendar)", "mono h"))
    svg.add(text(178, 34, "B3/S23 · toroidal · one week re-streamed per tick", "mono hint"))

    keyframes: dict[str, str] = {}
    cells = []
    for r in range(7):
        for c in range(cols):
            x, y = left + c * step, top + r * step
            states = [f[r][c] for f in frames]
            if not any(states):
                continue
            pattern = "".join("1" if s else "0" for s in states)
            if pattern not in keyframes:
                stops, prev = [], None
                for g, s in enumerate(states):
                    if s != prev:
                        stops.append(f"{g / generations * 100:.4g}%{{opacity:{1 if s else 0}}}")
                        prev = s
                keyframes[pattern] = f"p{len(keyframes)}"
                svg.style(f"@keyframes {keyframes[pattern]}{{{''.join(stops)}}}"
                          f".{keyframes[pattern]}{{animation:{keyframes[pattern]} {dur:.1f}s step-end infinite}}")
            hue = (c / cols) * 0.85
            light = .62 if dark else .48
            sat = .78 if dark else .72
            rr, gg, bb = colorsys.hls_to_rgb(hue, light, sat)
            color = "#{:02x}{:02x}{:02x}".format(int(rr * 255), int(gg * 255), int(bb * 255))
            alive0 = " a" if states[0] else ""
            cells.append(f'<rect x="{fmt(x)}" y="{fmt(y)}" width="{fmt(cell)}" height="{fmt(cell)}" rx="2.5" '
                         f'fill="{color}" class="c {keyframes[pattern]}{alive0}"/>')
    svg.define(f'<pattern id="grid" x="{fmt(left)}" y="{fmt(top)}" width="{fmt(step)}" height="{fmt(step)}" '
               f'patternUnits="userSpaceOnUse"><rect width="{fmt(cell)}" height="{fmt(cell)}" rx="2.5" class="dead"/></pattern>')
    svg.add(rect(left, top, step * cols, step * 7, 0, fill="url(#grid)"))
    svg.add("".join(cells))
    # A cursor marks the column being re-streamed.
    svg.style(
        f".cur{{fill:{theme.text};opacity:.5;animation:sweep {cols * tick:.2f}s steps({cols}) infinite}}"
        f"@keyframes sweep{{to{{transform:translateX({fmt(step * cols)}px)}}}}"
    )
    svg.add(f'<g clip-path="url(#board)"><rect class="cur" x="{fmt(left - 1)}" y="{fmt(top - 8)}" width="{fmt(cell + 2)}" height="3" rx="1.5"/></g>')
    svg.define(f'<clipPath id="board"><rect x="{left}" y="0" width="{fmt(W - left - right)}" height="{fmt(H)}"/></clipPath>')
    for i, m in _month_labels(cal):
        svg.add(text(left + i * step, top + 7 * step + 18, m, "mono gen"))
    svg.add(text(W - right, H - 14, "seeded daily from my GitHub calendar", "sans hint", text_anchor="end"))
    return svg.render()
