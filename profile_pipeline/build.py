"""Extract → validate → transform → render → publish-ready directory.

    python -m profile_pipeline --data sample --out dist          # local preview
    python -m profile_pipeline --data github --out dist \\
        --cache dist/calendar.json                               # in GitHub Actions

Output names: <component>-<light|dark>.svg,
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
from .data import (Calendar, calendar_from_json, calendar_to_json, fetch_calendar, load_profile,
                   sample_calendar, validate_calendar)
from .schema import validate
from .theme import THEMES, Theme


@dataclass(frozen=True)
class Spec:
    name: str
    render: Callable[[dict, Calendar, Theme], str]


SPECS: list[Spec] = [
    Spec("hero", lambda p, c, t: hero.hero(p, t)),
    Spec("toolbox", lambda p, c, t: toolbox.toolbox(p, t)),
    Spec("path", lambda p, c, t: career.gitgraph(p, t)),
    Spec("aries", lambda p, c, t: career.aries(p, t)),
    Spec("life", lambda p, c, t: calendars.life(c, t)),
    Spec("life-rainbow", lambda p, c, t: calendars.life(c, t, variant="rainbow")),
    Spec("dag", lambda p, c, t: calendars.dag_grid(c, t)),
    Spec("linkedin", lambda p, c, t: links.linkedin(p, t)),
] + [
    Spec(f"stage-{s}", (lambda s, i: lambda p, c, t: story.stage_badge(s, i, t))(s, i))
    for i, s in enumerate(story.STAGES, 1)
]

MAX_CACHE_AGE = 14  # days; an older fallback is worse than a failed (visible) run


def get_calendar(mode: str, login: str, cache: Path | None) -> Calendar:
    """Live calendar, validated; on any failure the previous run's calendar,
    validated as well. Never publishes an unvalidated calendar."""
    if mode == "sample":
        return sample_calendar()
    try:
        return validate_calendar(fetch_calendar(login))
    except Exception as exc:  # network, auth, API change or invalid data
        if not (cache and cache.exists()):
            raise
        print(f"warning: live calendar unavailable ({exc}); using the cached one", file=sys.stderr)
        cached = calendar_from_json(json.loads(cache.read_text(encoding="utf-8")))
        return validate_calendar(cached, max_age_days=MAX_CACHE_AGE)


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
    kinds = {s.name.split("-")[0] for s in SPECS} | {"colophon", "snake"}
    meta.setdefault("components", len(kinds))
    meta.setdefault("svgs", len(written) + 2 + 2)  # + colophon (light, dark) + snake
    meta.setdefault("source", {"github": "GraphQL", "cache": "cache"}.get(calendar.source, "sample"))
    for theme in THEMES:
        path = out / f"colophon-{theme.mode}.svg"
        _write(path, story.colophon(meta, theme))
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
    parser.add_argument("--check", action="store_true", help="fail if the file is out of date")
    parser.add_argument("--branch", default="output", help="branch that hosts the images (default: output)")
    parser.add_argument("--path", type=Path, default=Path("README.md"))
    args = parser.parse_args(argv)
    profile = validate(load_profile())
    expected = readme.compose(profile, *readme.bases(profile, args.branch))
    if args.check:
        current = args.path.read_text(encoding="utf-8") if args.path.exists() else ""
        if current != expected:
            print(f"{args.path} is out of date: run `python -m profile_pipeline readme"
                  f"{'' if args.branch == 'output' else ' --branch ' + args.branch} --path {args.path}`.", file=sys.stderr)
            return 1
        return 0
    args.path.parent.mkdir(parents=True, exist_ok=True)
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
