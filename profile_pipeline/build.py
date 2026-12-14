"""Transform + load: render every component for every palette.

    python -m profile_pipeline --data sample --out proposals/assets
    python -m profile_pipeline --data github --out dist        # in GitHub Actions
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .components import architecture, calendars, career, hero, links
from .data import Calendar, fetch_calendar, load_profile, sample_calendar
from .theme import PALETTES

# component name -> (callable, needs calendar)
COMPONENTS = {
    "hero-editorial": (hero.editorial, False),
    "hero-network": (hero.network, False),
    "hero-terminal": (hero.terminal, False),
    "architecture": (architecture.architecture, False),
    "career": (career.gitgraph, False),
    "aries": (career.aries, False),
    "dag-grid": (calendars.dag_grid, True),
    "life": (calendars.life, True),
    "linkedin": (links.linkedin, False),
}


def render_all(profile: dict, calendar: Calendar, out: Path, palettes: list[str], only: list[str] | None = None) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for name, (fn, needs_cal) in COMPONENTS.items():
        if only and name not in only:
            continue
        for palette in palettes:
            for theme in PALETTES[palette]:
                svg = fn(calendar, theme) if needs_cal else fn(profile, theme)
                path = out / f"{name}-{palette}-{theme.mode}.svg"
                if not path.exists() or path.read_text(encoding="utf-8") != svg:
                    path.write_text(svg, encoding="utf-8")
                written.append(path)
    return written


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="profile_pipeline", description=__doc__)
    parser.add_argument("--data", choices=["sample", "github"], default="sample")
    parser.add_argument("--login", default=None, help="GitHub login (defaults to profile.toml handle)")
    parser.add_argument("--out", type=Path, default=Path("dist"))
    parser.add_argument("--palette", action="append", choices=sorted(PALETTES), help="repeatable; default: all")
    parser.add_argument("--only", action="append", choices=sorted(COMPONENTS), help="repeatable; default: all")
    args = parser.parse_args(argv)

    profile = load_profile()
    login = args.login or profile["person"]["handle"]
    calendar = fetch_calendar(login) if args.data == "github" else sample_calendar()
    files = render_all(profile, calendar, args.out, args.palette or list(PALETTES), args.only)
    total = sum(f.stat().st_size for f in files)
    print(f"{len(files)} SVGs · {total / 1024:.0f} KiB · calendar={calendar.source} "
          f"({calendar.total} contributions)", file=sys.stderr)
    return 0
