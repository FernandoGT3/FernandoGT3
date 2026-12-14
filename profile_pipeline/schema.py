"""Validation of profile.toml, so a typo fails the build instead of the page."""

from __future__ import annotations

import json
from pathlib import Path

CTX = {"work", "research", "academic", "familiar"}
BRANCHES = {"career", "education", "research"}
COLORS = {"accent", "accent2", "accent3", "muted"}


class ProfileError(ValueError):
    pass


def _need(cond: bool, msg: str, errors: list[str]) -> None:
    if not cond:
        errors.append(msg)


def validate(profile: dict) -> dict:
    errors: list[str] = []
    icons = json.loads((Path(__file__).with_name("icons.json")).read_text(encoding="utf-8"))
    p = profile.get("person", {})
    for key in ("name", "initials", "handle", "kicker", "statement", "linkedin"):
        _need(key in p, f"person.{key} is required", errors)
    _need(str(p.get("linkedin", "")).startswith("https://www.linkedin.com/"), "person.linkedin must be a LinkedIn URL", errors)
    _need(1 <= len(profile.get("status", [])) <= 3, "status: 1 to 3 entries", errors)
    _need(len(profile.get("focus", [])) in range(5, 11), "focus: 5 to 10 areas", errors)
    for f in profile.get("focus", []):
        _need(isinstance(f, list) and len(f) == 2 and len(f[1]) <= 12, f"focus {f!r}: [long, short<=12]", errors)
    for b in profile.get("path", []):
        _need(b.get("branch") in BRANCHES, f"path.branch {b.get('branch')!r} unknown", errors)
        _need(bool(b.get("commits")), f"path {b.get('branch')!r} needs commits", errors)
    _need(bool(profile.get("readme", {}).get("intro")), "readme.intro is required", errors)
    _need(3 <= len(profile.get("groups", [])) <= 6, "groups: 3 to 6 domains", errors)
    for g in profile.get("groups", []):
        _need(g.get("color") in COLORS, f"group {g.get('name')!r}: color must be one of {sorted(COLORS)}", errors)
        _need(bool(g.get("tools")), f"group {g.get('name')!r} needs tools", errors)
        for t in g.get("tools", []):
            _need(t.get("ctx", "work") in CTX, f"{t.get('name')}: ctx must be one of {sorted(CTX)}", errors)
            if "icon" in t:
                _need(t["icon"] in icons, f"{t['name']}: icon {t['icon']!r} not in icons.json", errors)
    for pr in profile.get("projects", []):
        for key in ("group", "name", "tag", "blurb", "stack"):
            _need(key in pr, f"project {pr.get('name')!r}: {key} is required", errors)
        _need(isinstance(pr.get("confirmed", True), bool), f"project {pr.get('name')!r}: confirmed must be true/false", errors)
        for link in pr.get("links", []):
            _need({"label", "repo"} <= set(link), f"project {pr.get('name')!r}: links need label and repo", errors)
    _need("tag" in profile.get("research", {}), "research.tag is required", errors)
    r = profile.get("research", {})
    _need(len(r.get("stages", [])) == 3, "research.stages: exactly 3", errors)
    if errors:
        raise ProfileError("profile.toml is invalid:\n  - " + "\n  - ".join(errors))
    return profile
