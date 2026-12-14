"""Design tokens: one identity, two modes.

The identity is "graph": cool cyan (data) and violet (AI) over GitHub's own
neutrals, with amber reserved for a single highlight per component (HEAD,
best week, the running task). GitHub chooses the mode through
<picture>/prefers-color-scheme, so every component is rendered once per mode.

Rules enforced by tests/test_theme.py:
* `text` and `muted` keep >= 4.5:1 contrast on `bg`, `surface` and `raised`.
* `faint` is for decoration only (dots, rules, idle cells), never for words.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Theme:
    mode: str  # "light" | "dark"
    bg: str  # GitHub page background
    surface: str  # panel fill
    raised: str  # chips and cards inside a panel
    border: str
    text: str
    muted: str
    faint: str
    accent: str  # cyan: data
    accent2: str  # violet: AI
    accent3: str  # amber: the one highlight
    levels: tuple[str, str, str, str, str]  # contribution ramp, 0 = none

    name: str = "graph"

    @property
    def slug(self) -> str:
        return self.mode


LIGHT = Theme(
    mode="light",
    bg="#ffffff", surface="#f6f8fa", raised="#ffffff", border="#d8dee6",
    text="#1f2328", muted="#57606a", faint="#b6bfca",
    accent="#0e7490", accent2="#6d28d9", accent3="#b45309",
    levels=("#e6ebf0", "#a5f3fc", "#22d3ee", "#0891b2", "#155e75"),
)

DARK = Theme(
    mode="dark",
    bg="#0d1117", surface="#0f1622", raised="#141d2b", border="#243042",
    text="#e6edf3", muted="#9ba7b4", faint="#3a4658",
    accent="#22d3ee", accent2="#a78bfa", accent3="#fbbf24",
    levels=("#172030", "#0c4a5a", "#0e7490", "#06b6d4", "#67e8f9"),
)

THEMES: tuple[Theme, Theme] = (LIGHT, DARK)


def hex_to_rgb(value: str) -> tuple[float, float, float]:
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) / 255 for i in (0, 2, 4))  # type: ignore[return-value]


def rgb_to_hex(r: float, g: float, b: float) -> str:
    return "#{:02x}{:02x}{:02x}".format(*(max(0, min(255, round(c * 255))) for c in (r, g, b)))


def luminance(value: str) -> float:
    def channel(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (channel(c) for c in hex_to_rgb(value))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def mix(a: str, b: str, t: float) -> str:
    """Linear blend of two hex colours (t=0 -> a, t=1 -> b)."""
    ra, ga, ba = hex_to_rgb(a)
    rb, gb, bb = hex_to_rgb(b)
    return rgb_to_hex(ra + (rb - ra) * t, ga + (gb - ga) * t, ba + (bb - ba) * t)


def ramp(theme: Theme, t: float) -> str:
    """Identity gradient used along time: cyan (data) -> violet (AI)."""
    return mix(theme.accent, theme.accent2, max(0.0, min(1.0, t)))
