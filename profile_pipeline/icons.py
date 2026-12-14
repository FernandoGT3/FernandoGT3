"""Brand icons (simple-icons, CC0) and monogram fallbacks."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from .svg import esc, fmt


@lru_cache(maxsize=1)
def _icons() -> dict:
    return json.loads((Path(__file__).with_name("icons.json")).read_text(encoding="utf-8"))


def icon(key: str | None, x: float, y: float, size: float, color: str, label: str = "") -> str:
    """Icon centred at (x, y). Falls back to a monogram when the key is unknown."""
    data = _icons().get(key or "")
    if isinstance(data, dict):
        scale = size / 24
        return (
            f'<path transform="translate({fmt(x - size / 2)} {fmt(y - size / 2)}) scale({fmt(scale)})" '
            f'd="{data["path"]}" fill="{color}"/>'
        )
    letters = "".join(w[0] for w in label.replace("/", " ").split()[:2]).upper() or "?"
    return (
        f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="{fmt(size / 2)}" fill="none" stroke="{color}" stroke-width="1.4"/>'
        f'<text x="{fmt(x)}" y="{fmt(y + size * 0.17)}" text-anchor="middle" class="mono" '
        f'font-size="{fmt(size * 0.42)}" fill="{color}">{esc(letters)}</text>'
    )
