"""Two readings of the contribution calendar.

life      The signature. The last 365 days seed Conway's Game of Life on a
          torus (B3/S23) and the calendar is re-streamed one week per tick,
          so the board never dies. Cells fade in and out, a population
          sparkline plots the run and a counter tracks the generation.
          A nod to Rainbow-Game-of-Life (C, Pthreads, OpenMP, MPI).
dag_grid  The year as an Apache Airflow grid view: weeks are DAG runs, days
          are task instances and bars are run size.
"""

from __future__ import annotations

import colorsys
import math

from ..data import Calendar, Day
from ..svg import COMPACT, PAD, WIDE, Svg, fmt, panel, rect, text
from ..theme import Theme, mix, ramp

MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def _row(day: Day) -> int:
    return (day.date.weekday() + 1) % 7  # Sunday first, like GitHub


def _month_labels(cal: Calendar) -> list[tuple[int, str]]:
    out, last = [], None
    for i, week in enumerate(cal.weeks):
        m = week[0].date.month
        if m != last and week[0].date.day <= 7 and i < len(cal.weeks) - 2:
            out.append((i, MONTHS[m - 1]))
        last = m
    return out


def _grid(cal: Calendar, width: int = WIDE) -> tuple[int, int, int]:
    """Integral step keeps every row/column on whole pixels."""
    cols = len(cal.weeks)
    step = (width - 2 * PAD - 8) // cols
    left = (width - step * cols) // 2
    return cols, step, left


# ---------------------------------------------------------------------------
# Game of Life
# ---------------------------------------------------------------------------
def life_frames(cal: Calendar, generations: int, inject_level: int = 2) -> list[list[list[bool]]]:
    cols, rows = len(cal.weeks), 7
    seed = [[False] * cols for _ in range(rows)]
    level = [[0] * cols for _ in range(rows)]
    for c, week in enumerate(cal.weeks):
        for day in week:
            seed[_row(day)][c] = day.level >= 1
            level[_row(day)][c] = day.level
    frames = [seed]
    board = [r[:] for r in seed]
    for t in range(1, generations):
        nxt = [[False] * cols for _ in range(rows)]
        for r in range(rows):
            for c in range(cols):
                n = sum(board[(r + dr) % rows][(c + dc) % cols]
                        for dr in (-1, 0, 1) for dc in (-1, 0, 1) if dr or dc)
                nxt[r][c] = n == 3 or (board[r][c] and n == 2)
        c = t % cols  # stream one week of the calendar back in
        for r in range(rows):
            if level[r][c] >= inject_level:
                nxt[r][c] = True
        board = nxt
        frames.append(board)
    return frames


def _keyframes(states: list[bool], fade_in: float = .35, fade_out: float = .7) -> str:
    """Opacity keyframes with soft births and deaths (fractions of a tick)."""
    g = len(states)
    pct = lambda t: f"{max(0.0, min(100.0, t / g * 100)):.3g}%"  # noqa: E731
    stops = [f"0%{{opacity:{int(states[0])}}}"]
    for i in range(1, g):
        if states[i] != states[i - 1]:
            to = int(states[i])
            stops.append(f"{pct(i)}{{opacity:{1 - to}}}")
            stops.append(f"{pct(i + (fade_in if to else fade_out))}{{opacity:{to}}}")
    if states[-1] != states[0]:  # glide back to the seed at the loop boundary
        stops.append(f"{pct(g - .6)}{{opacity:{int(states[-1])}}}")
    stops.append(f"100%{{opacity:{int(states[0])}}}")
    return "".join(stops)


def _rainbow(t: float, dark: bool) -> str:
    r, g, b = colorsys.hls_to_rgb(t * .85, .62 if dark else .47, .75)
    return "#{:02x}{:02x}{:02x}".format(int(r * 255), int(g * 255), int(b * 255))


def life(cal: Calendar, theme: Theme, tick: float = .32, variant: str = "identity", compact: bool = False) -> str:
    W = COMPACT if compact else WIDE
    if compact:  # last 26 weeks, bigger cells for narrow screens
        cal = Calendar(cal.weeks[-26:], cal.source, cal.private)
    cols, step, left = _grid(cal, W)
    cell = step - 3
    generations = cols  # one full sweep of the calendar per loop
    frames = life_frames(cal, generations)
    population = [sum(map(sum, f)) for f in frames]
    dur = generations * tick
    dark = theme.mode == "dark"

    spark_h = 40
    top_board = 0  # set after panel
    H = 52 + PAD + 7 * step + 18 + spark_h + 46
    svg = Svg(W, H, "My GitHub contribution calendar running as Conway's Game of Life",
              f"Each active day of the last year seeds a live cell; the calendar is re-streamed one week per "
              f"generation. Population ranges from {min(population)} to {max(population)} cells over {generations} generations.")
    svg.use_fonts("sans", "mono", "mono-medium")
    top_board = panel(svg, theme, "life(calendar)",
                      "last 26 weeks" if compact else "conway's game of life · seeded by my last 365 days",
                      "B3/S23" if compact else "B3/S23 · torus")
    svg.style(
        f".idle{{fill:{theme.levels[0]}}}.c{{opacity:0}}.c.a{{opacity:1}}"
        f".cur{{fill:{theme.accent3};animation:sweep {dur:.2f}s steps({cols}) infinite}}"
        f"@keyframes sweep{{to{{transform:translateX({step * cols}px)}}}}"
        f".base{{stroke:{theme.faint};stroke-width:1.2}}"
        f".pop{{stroke:url(#pg);stroke-width:2;fill:none;stroke-dasharray:1;"
        f"animation:draw {dur:.2f}s steps({generations}) infinite}}"
        "@keyframes draw{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}"
        f".area{{fill:url(#pa)}}.popbg{{stroke:{theme.faint};stroke-width:1.5;fill:none}}"
        f".head{{fill:{theme.accent3};animation:ride {dur:.2f}s steps({generations}) infinite}}"
        "@keyframes ride{to{offset-distance:100%}}"
        f".gen{{fill:{theme.text}}}.lbl{{fill:{theme.muted}}}"
        f".odo{{animation:odo {dur:.2f}s steps({generations}) infinite}}"
        f"@keyframes odo{{to{{transform:translateY(-{generations * 16}px)}}}}"
    )
    svg.define(
        f'<linearGradient id="pg" x1="0" x2="1"><stop offset="0" stop-color="{theme.accent}"/>'
        f'<stop offset="1" stop-color="{theme.accent2}"/></linearGradient>'
        f'<linearGradient id="pa" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{theme.accent}" stop-opacity=".18"/>'
        f'<stop offset="1" stop-color="{theme.accent}" stop-opacity="0"/></linearGradient>'
        f'<pattern id="lg" x="{left}" y="{top_board}" width="{step}" height="{step}" patternUnits="userSpaceOnUse">'
        f'<rect width="{cell}" height="{cell}" rx="2.5" class="idle"/></pattern>'
    )
    # Board
    svg.add(rect(left, top_board, step * cols, step * 7, 0, fill="url(#lg)"))
    names: dict[str, str] = {}
    cells = []
    for r in range(7):
        for c in range(cols):
            states = [f[r][c] for f in frames]
            if not any(states):
                continue
            pattern = "".join("1" if s else "0" for s in states)
            if pattern not in names:
                names[pattern] = f"k{len(names)}"
                svg.style(f"@keyframes {names[pattern]}{{{_keyframes(states)}}}"
                          f".{names[pattern]}{{animation:{names[pattern]} {dur:.2f}s linear infinite}}")
            t = c / (cols - 1)
            color = _rainbow(t, dark) if variant == "rainbow" else ramp(theme, t)
            alive0 = " a" if states[0] else ""
            cells.append(f'<rect x="{left + c * step}" y="{top_board + r * step}" width="{cell}" height="{cell}" '
                         f'rx="2.5" fill="{color}" class="c {names[pattern]}{alive0}"/>')
    svg.add("".join(cells))
    # Streaming cursor above the column being re-injected
    svg.add(rect(left, top_board - 8, cell, 3, 1.5, class_="cur"))

    # Population sparkline, drawn generation by generation
    sy = top_board + 7 * step + 18
    steady = population[1:] or population  # the seed frame is an outlier: scale to the run, clamp the seed
    lo, hi = min(steady), max(steady)
    span = (hi - lo) or 1
    xs = [left + i * (step * cols - cell) / (generations - 1) + cell / 2 for i in range(generations)]
    ys = [sy + spark_h - 4 - min(1.0, (p - lo) / span) * (spark_h - 8) for p in population]
    line = "M" + "L".join(f"{fmt(x)} {fmt(y)}" for x, y in zip(xs, ys))
    svg.add(f'<path class="area" d="{line}L{fmt(xs[-1])} {sy + spark_h}L{fmt(xs[0])} {sy + spark_h}Z"/>')
    svg.add(f'<line class="base" x1="{left}" y1="{sy + spark_h}" x2="{left + step * cols}" y2="{sy + spark_h}"/>')
    svg.add(f'<path class="popbg" d="{line}"/>')
    svg.add(f'<path class="pop" pathLength="1" d="{line}"/>')
    svg.add(f'<circle class="head" r="3.6" style="offset-path:path(\'{line}\')"/>')

    # Footer: generation odometer + legend
    fy = H - 20
    svg.add(text(left, fy, "gen", "mono t12 lbl"))
    svg.define(f'<clipPath id="oc"><rect x="{left + 30}" y="{fy - 13}" width="40" height="17"/></clipPath>')
    digits = "".join(f'<text x="{left + 30}" y="{fy + i * 16}" class="mono w5 t13 gen">{i:02d}/{generations}</text>'
                     for i in range(generations))
    svg.add(f'<g clip-path="url(#oc)"><g class="odo">{digits}</g></g>')
    svg.add(text(left + 90, fy, f"population {min(population)}–{max(population)}", "mono t12 lbl"))
    if not compact:
        svg.add(text(left + step * cols, fy, "one week of the calendar re-streamed per generation", "mono t12 lbl",
                     text_anchor="end"))
    return svg.render()


# ---------------------------------------------------------------------------
# Airflow grid view
# ---------------------------------------------------------------------------
def _streak_days(cal: Calendar) -> list[Day]:
    best: list[Day] = []
    run: list[Day] = []
    for d in cal.days:
        run = run + [d] if d.count else []
        if len(run) > len(best):
            best = run[:]
    return best


def dag_grid(cal: Calendar, theme: Theme) -> str:
    cols, step, left = _grid(cal, WIDE)
    left += 20  # room for row labels
    step = (WIDE - left - PAD) // cols
    cell = step - 3
    totals = cal.weekly_totals()
    peak = max(totals) or 1
    best_week = max(range(cols), key=totals.__getitem__)
    bars_h = 50
    H = 52 + PAD + 52 + bars_h + 10 + 7 * step + 64

    desc = (f"{cal.total} contributions in the last year, {cal.active_days} active days, longest streak "
            f"{cal.longest_streak} days, busiest weekday {cal.busiest_weekday}.")
    svg = Svg(WIDE, H, "Contribution calendar drawn as an Apache Airflow grid view", desc)
    svg.use_fonts("sans", "sans-semibold", "mono", "mono-medium")
    y0 = panel(svg, theme, "dag: contributions", "@daily · one run per week",
               "source: GitHub GraphQL" if cal.source == "github" else "source: sample data")
    svg.style(
        f".kv{{fill:{theme.text}}}.kl{{fill:{theme.muted}}}"
        f".bar{{fill:{theme.accent};opacity:.55}}.best{{fill:{theme.accent3}}}"
        f".axis{{stroke:{theme.border}}}"
        ".run{animation:bf 18s infinite backwards}"
        "@keyframes bf{0%{opacity:.55}3%{opacity:1}93%{opacity:1}98%,100%{opacity:.55}}"
        f".live{{fill:none;stroke:{theme.accent3};stroke-width:1.6;animation:pulse 1.4s ease-in-out infinite}}"
        "@keyframes pulse{50%{opacity:.15}}"
        f".stk{{fill:none;stroke:{theme.accent3};stroke-width:1.3}}"
    )
    stats = [(f"{cal.total:,}", f"contributions · incl. {cal.private:,} private" if cal.private else "contributions"), (str(cal.active_days), "active days"),
             (f"{cal.longest_streak}d", "longest streak"), (cal.busiest_weekday[:3], "busiest weekday")]
    for i, (v, label) in enumerate(stats):
        sx = left + i * 190 + (70 if i and cal.private else 0)
        svg.add(text(sx, y0 + 18, v, "sans w6 t22 kv"))
        svg.add(text(sx + len(v) * 13 + 8, y0 + 17, label, "sans t13 kl"))

    bars_top = y0 + 52
    grid_top = bars_top + bars_h + 10
    for i, week in enumerate(cal.weeks):
        gx = left + i * step
        h = bars_h * math.log1p(totals[i]) / math.log1p(peak) if totals[i] else 1.5
        cls = "best" if i == best_week else "bar"
        parts = [rect(gx, bars_top + bars_h - h, cell, h, 1.5, class_=cls)]
        for day in week:
            parts.append(rect(gx, grid_top + _row(day) * step, cell, cell, 2.5, fill=theme.levels[day.level]))
        svg.add(f'<g class="run" style="animation-delay:{i * .04:.2f}s">{"".join(parts)}</g>')
    bx = left + best_week * step + cell / 2
    svg.add(text(bx, bars_top - 6, "best week", "mono t12 kl", text_anchor="middle"))
    # longest streak outline
    week_of = {d.date: i for i, w in enumerate(cal.weeks) for d in w}
    for d in _streak_days(cal):
        svg.add(rect(left + week_of[d.date] * step - 1, grid_top + _row(d) * step - 1, cell + 2, cell + 2, 3, class_="stk"))
    last = cal.weeks[-1][-1]
    svg.add(rect(left + (cols - 1) * step - 2, grid_top + _row(last) * step - 2, cell + 4, cell + 4, 4, class_="live"))
    svg.add(f'<line class="axis" x1="{left}" y1="{bars_top + bars_h + .5}" x2="{left + cols * step}" y2="{bars_top + bars_h + .5}"/>')
    for row, label in ((1, "mon"), (3, "wed"), (5, "fri")):
        svg.add(text(left - 8, grid_top + row * step + cell * .8, label, "mono t12 kl", text_anchor="end"))
    for i, m in _month_labels(cal):
        svg.add(text(left + i * step, grid_top + 7 * step + 16, m, "mono t12 kl"))
    # legend
    ly = H - 24
    svg.add(text(left, ly + 10, "no_status", "mono t12 kl"))
    lx = left + 78
    for k in range(5):
        svg.add(rect(lx + k * 16, ly, 11, 11, 2.5, fill=theme.levels[k]))
    svg.add(text(lx + 86, ly + 10, "success", "mono t12 kl"))
    svg.add(rect(lx + 160, ly, 11, 11, 2.5, class_="stk"))
    svg.add(text(lx + 178, ly + 10, "longest streak", "mono t12 kl"))
    svg.add(text(WIDE - PAD, ly + 10, "column = weekly run · square = daily task", "mono t12 kl", text_anchor="end"))
    return svg.render()
