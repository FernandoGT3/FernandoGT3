"""Extract step: profile content (profile.toml) and contribution calendar.

The calendar comes from GitHub's GraphQL API (works with the workflow's
GITHUB_TOKEN) or, for local previews and tests, from a deterministic sample.
Only the standard library is used here.
"""

from __future__ import annotations

import json
import os
import random
import tomllib
import urllib.request
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Day:
    date: date
    count: int
    level: int  # 0..4, same scale GitHub uses


@dataclass(frozen=True)
class Calendar:
    weeks: list[list[Day]]  # Sunday-first columns, like GitHub
    source: str  # "github" (live API) | "cache" (previous run, API unavailable) | "sample"
    private: int = 0  # anonymized private contributions (only if enabled on the profile)

    @property
    def source_label(self) -> str:
        return {"github": "GitHub GraphQL", "cache": "cached GraphQL", "sample": "sample data"}.get(self.source, self.source)

    @property
    def days(self) -> list[Day]:
        return [d for w in self.weeks for d in w]

    @property
    def total(self) -> int:
        return sum(d.count for d in self.days)

    @property
    def active_days(self) -> int:
        return sum(1 for d in self.days if d.count)

    @property
    def longest_streak(self) -> int:
        best = run = 0
        for d in self.days:
            run = run + 1 if d.count else 0
            best = max(best, run)
        return best

    @property
    def busiest_weekday(self) -> str:
        totals = [0] * 7
        for d in self.days:
            totals[(d.date.weekday() + 1) % 7] += d.count
        names = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
        return names[max(range(7), key=totals.__getitem__)]

    def weekly_totals(self) -> list[int]:
        return [sum(d.count for d in w) for w in self.weeks]


def load_profile(path: Path | None = None) -> dict:
    with open(path or ROOT / "profile.toml", "rb") as handle:
        return tomllib.load(handle)


def _levels(counts: list[int]) -> list[int]:
    """Quartile levels over non-zero days, close to GitHub's own scale."""
    nonzero = sorted(c for c in counts if c)
    if not nonzero:
        return [0] * len(counts)
    q = [nonzero[int(len(nonzero) * f) - 1 if int(len(nonzero) * f) else 0] for f in (0.25, 0.5, 0.75)]
    out = []
    for c in counts:
        if c == 0:
            out.append(0)
        elif c <= q[0]:
            out.append(1)
        elif c <= q[1]:
            out.append(2)
        elif c <= q[2]:
            out.append(3)
        else:
            out.append(4)
    return out


def _to_weeks(pairs: list[tuple[date, int]], levels: list[int] | None = None) -> list[list[Day]]:
    levels = levels or _levels([c for _, c in pairs])
    weeks: list[list[Day]] = []
    for (day, count), level in zip(pairs, levels):
        if not weeks or (day.weekday() + 1) % 7 == 0:
            weeks.append([])
        weeks[-1].append(Day(day, count, level))
    return weeks


def sample_calendar(end: date = date(2026, 12, 14), seed: int = 3) -> Calendar:
    """Plausible, deterministic data for previews and tests (never published as real)."""
    rng = random.Random(seed)
    start = end - timedelta(days=364)
    start -= timedelta(days=(start.weekday() + 1) % 7)  # back to Sunday
    pairs = []
    day = start
    # A few "project bursts" make the year look like real work.
    bursts = [rng.randrange(0, 360) for _ in range(6)]
    while day <= end:
        offset = (day - start).days
        weekday = day.weekday()
        base = 0.55 if weekday < 5 else 0.18
        if any(0 <= offset - b < 18 for b in bursts):
            base += 0.35
        count = 0
        if rng.random() < base:
            count = max(1, int(rng.expovariate(1 / (4 if base > 0.6 else 2.2))))
        pairs.append((day, count))
        day += timedelta(days=1)
    return Calendar(_to_weeks(pairs), "sample")


QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      restrictedContributionsCount
      contributionCalendar {
        weeks { contributionDays { date contributionCount contributionLevel } }
      }
    }
  }
}
"""

_LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}


def fetch_calendar(login: str, token: str | None = None, timeout: float = 30) -> Calendar:
    token = token or os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        raise RuntimeError("GITHUB_TOKEN is required to read the contribution calendar")
    payload = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "profile-pipeline"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310 - fixed https URL
        body = json.load(response)
    if body.get("errors"):
        raise RuntimeError(f"GraphQL error: {body['errors']}")
    return parse_calendar(body)


def parse_calendar(body: dict) -> Calendar:
    collection = body["data"]["user"]["contributionsCollection"]
    weeks_raw = collection["contributionCalendar"]["weeks"]
    pairs, levels = [], []
    for week in weeks_raw:
        for d in week["contributionDays"]:
            pairs.append((date.fromisoformat(d["date"]), int(d["contributionCount"])))
            levels.append(_LEVELS.get(d.get("contributionLevel", "NONE"), 0))
    return Calendar(_to_weeks(pairs, levels), "github", int(collection.get("restrictedContributionsCount") or 0))


def calendar_to_json(cal: Calendar) -> dict:
    return {"source": cal.source, "private": cal.private,
            "days": [[d.date.isoformat(), d.count, d.level] for d in cal.days]}


def calendar_from_json(data: dict) -> Calendar:
    pairs = [(date.fromisoformat(d), int(c)) for d, c, _ in data["days"]]
    levels = [int(lv) for _, _, lv in data["days"]]
    return Calendar(_to_weeks(pairs, levels), "cache", int(data.get("private", 0)))


class CalendarError(ValueError):
    pass


def validate_calendar(cal: Calendar, today: date | None = None, max_age_days: int = 3,
                      min_days: int = 300) -> Calendar:
    """Reject calendars that would publish a wrong picture.

    Checks: length, consecutive dates (no gaps, no duplicates), Sunday-first
    weeks of seven days, non-negative counts, levels 0..4 with level 0 exactly
    for empty days, a plausible private count, and freshness (the last day must
    be within `max_age_days` of today and not in the future).
    """
    today = today or date.today()
    days, errors = cal.days, []
    if len(days) < min_days:
        errors.append(f"only {len(days)} days (expected at least {min_days})")
    for prev, cur in zip(days, days[1:]):
        if (cur.date - prev.date).days != 1:
            errors.append(f"dates not consecutive: {prev.date} -> {cur.date}")
            break
    for i, week in enumerate(cal.weeks):
        if (week[0].date.weekday() + 1) % 7 != 0 and i:
            errors.append(f"week {i} does not start on a Sunday")
            break
        if len(week) > 7 or (len(week) < 7 and i not in (0, len(cal.weeks) - 1)):
            errors.append(f"week {i} has {len(week)} days")
            break
    for d in days:
        if d.count < 0 or not 0 <= d.level <= 4 or (d.count == 0) != (d.level == 0):
            errors.append(f"{d.date}: count={d.count} level={d.level} is inconsistent")
            break
    if not 0 <= cal.private <= cal.total:
        errors.append(f"private={cal.private} outside 0..total={cal.total}")
    if days:
        age = (today - days[-1].date).days
        if age < -1:
            errors.append(f"last day {days[-1].date} is in the future")
        elif age > max_age_days:
            errors.append(f"last day {days[-1].date} is {age} days old")
    if errors:
        raise CalendarError(f"{cal.source} calendar rejected: " + "; ".join(errors))
    return cal
