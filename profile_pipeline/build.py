"""Extract → validate → transform → render → publish-ready directory.

    python -m profile_pipeline --data sample --out dist          # local preview
    python -m profile_pipeline --data github --out dist \\
        --cache dist/calendar.json                               # in GitHub Actions

Output names: <component>-<light|dark>.svg and <component>-compact-<light|dark>.svg,
plus calendar.json (cache for the next run) and manifest.json.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from .components import calendars, career, hero, links, story, toolbox
from .data import Calendar, calendar_from_json, calendar_to_json, fetch_calendar, load_profile, sample_calendar
from .schema import validate
from .theme import THEMES, Theme


@dataclass(frozen=True)
class Spec:
    name: str
    render: Callable[[dict, Calendar, Theme], str]


SPECS: list[Spec] = [
    Spec("hero", lambda p, c, t: hero.hero(p, t)),
    Spec("hero-compact", lambda p, c, t: hero.hero_compact(p, t)),
    Spec("toolbox", lambda p, c, t: toolbox.toolbox(p, t)),
    Spec("toolbox-compact", lambda p, c, t: toolbox.toolbox_compact(p, t)),
    Spec("path", lambda p, c, t: career.gitgraph(p, t)),
    Spec("path-compact", lambda p, c, t: career.gitgraph_compact(p, t)),
    Spec("aries", lambda p, c, t: career.aries(p, t)),
    Spec("aries-compact", lambda p, c, t: career.aries_compact(p, t)),
    Spec("life", lambda p, c, t: calendars.life(c, t)),
    Spec("life-rainbow", lambda p, c, t: calendars.life(c, t, variant="rainbow")),
    Spec("dag", lambda p, c, t: calendars.dag_grid(c, t)),
    Spec("linkedin", lambda p, c, t: links.linkedin(p, t)),
] + [
    Spec(f"stage-{s}", (lambda s, i: lambda p, c, t: story.divider(s, i, t))(s, i))
    for i, s in enumerate(story.STAGES, 1)
] + [
    Spec(f"stage-{s}-compact", (lambda s, i: lambda p, c, t: story.divider(s, i, t, compact=True))(s, i))
    for i, s in enumerate(story.STAGES, 1)
]

MIN_DAYS = 300  # a broken calendar must fail loudly, never publish an empty board


def get_calendar(mode: str, login: str, cache: Path | None) -> Calendar:
    if mode == "sample":
        return sample_calendar()
    try:
        cal = fetch_calendar(login)
    except Exception as exc:  # network, auth or API change
        if cache and cache.exists():
            print(f"warning: GraphQL failed ({exc}); using cached calendar", file=sys.stderr)
            return calendar_from_json(json.loads(cache.read_text(encoding="utf-8")))
        raise
    if len(cal.days) < MIN_DAYS:
        raise RuntimeError(f"calendar has only {len(cal.days)} days; refusing to publish")
    return cal


def _write(path: Path, content: str) -> None:
    if not path.exists() or path.read_text(encoding="utf-8") != content:
        path.write_text(content, encoding="utf-8")


def build(profile: dict, calendar: Calendar, out: Path, meta: dict | None = None) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for spec in SPECS:
        for theme in THEMES:
            path = out / f"{spec.name}-{theme.mode}.svg"
            _write(path, spec.render(profile, calendar, theme))
            written.append(path)
    meta = dict(meta or {})
    meta.setdefault("components", len({s.name.replace("-compact", "") for s in SPECS}))
    meta.setdefault("svgs", len(written) + 4)
    meta.setdefault("source", "GraphQL" if calendar.source == "github" else "sample")
    for compact in (False, True):
        for theme in THEMES:
            path = out / f"colophon{'-compact' if compact else ''}-{theme.mode}.svg"
            _write(path, story.colophon(meta, theme, compact))
            written.append(path)
    _write(out / "calendar.json", json.dumps(calendar_to_json(calendar), separators=(",", ":")))
    manifest = {
        "generated": meta.get("date"),
        "calendar_source": calendar.source,
        "files": {p.name: {"bytes": p.stat().st_size,
                           "sha256": hashlib.sha256(p.read_bytes()).hexdigest()[:16]} for p in written},
    }
    _write(out / "manifest.json", json.dumps(manifest, indent=1, sort_keys=True))
    return written


def readme_main(argv: list[str]) -> int:
    from . import readme

    parser = argparse.ArgumentParser(prog="profile_pipeline readme",
                                     description="Generate README.md from profile.toml.")
    parser.add_argument("--check", action="store_true", help="fail if README.md is out of date")
    parser.add_argument("--layout", choices=readme.LAYOUTS, default=None)
    parser.add_argument("--path", type=Path, default=Path("README.md"))
    args = parser.parse_args(argv)
    profile = validate(load_profile())
    base = readme.OUTPUT_BASE.format(handle=profile["person"]["handle"])
    expected = readme.compose(profile, base, args.layout)
    if args.check:
        current = args.path.read_text(encoding="utf-8") if args.path.exists() else ""
        if not current.startswith(readme.HEADER):
            print("README.md is not generated yet (hand-written); nothing to check.", file=sys.stderr)
            return 0
        if current != expected:
            print("README.md is out of date: run `python -m profile_pipeline readme`.", file=sys.stderr)
            return 1
        return 0
    args.path.write_text(expected, encoding="utf-8")
    print(f"wrote {args.path}", file=sys.stderr)
    return 0


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["readme"]:
        return readme_main(argv[1:])
    parser = argparse.ArgumentParser(prog="profile_pipeline", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", choices=["sample", "github"], default="sample")
    parser.add_argument("--login", default=None, help="GitHub login (defaults to profile.toml handle)")
    parser.add_argument("--out", type=Path, default=Path("dist"))
    parser.add_argument("--cache", type=Path, default=None, help="calendar.json from the previous run")
    parser.add_argument("--profile", type=Path, default=None)
    args = parser.parse_args(argv)

    profile = validate(load_profile(args.profile))
    login = args.login or profile["person"]["handle"]
    calendar = get_calendar(args.data, login, args.cache)
    meta = {
        "run": os.environ.get("GITHUB_RUN_NUMBER", "local"),
        "sha": os.environ.get("GITHUB_SHA", ""),
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "tests": os.environ.get("PROFILE_TESTS", "?"),
    }
    files = build(profile, calendar, args.out, meta)
    total = sum(f.stat().st_size for f in files)
    print(f"{len(files)} SVGs · {total / 1024:.0f} KiB · calendar={calendar.source} "
          f"({calendar.total} contributions, {len(calendar.days)} days)", file=sys.stderr)
    return 0
