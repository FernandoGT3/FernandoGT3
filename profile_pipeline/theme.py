"""Colour palettes. Each identity ships a light and a dark variant.

GitHub picks the variant through <picture>/prefers-color-scheme, so every
component is rendered once per palette. Text colours keep a contrast ratio of
at least 4.5:1 against `bg` and `surface` (checked in tests/test_theme.py).
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Theme:
    name: str
    mode: str  # "light" | "dark"
    bg: str
    surface: str
    border: str
    text: str
    muted: str
    faint: str
    accent: str
    accent2: str
    accent3: str
    # Five contribution levels: 0 (none) .. 4 (busiest).
    levels: tuple[str, str, str, str, str] = field(default=("#eee", "#ccc", "#999", "#666", "#333"))

    @property
    def slug(self) -> str:
        return f"{self.name}-{self.mode}"


EDITORIAL_LIGHT = Theme(
    "editorial", "light",
    bg="#ffffff", surface="#f6f8fa", border="#d1d9e0",
    text="#1f2328", muted="#59636e", faint="#818b98",
    accent="#4338ca", accent2="#0e7490", accent3="#b45309",
    levels=("#eef0f3", "#c7d2fe", "#a5b4fc", "#6366f1", "#4338ca"),
)
EDITORIAL_DARK = Theme(
    "editorial", "dark",
    bg="#0d1117", surface="#151b23", border="#3d444d",
    text="#f0f6fc", muted="#9198a1", faint="#656c76",
    accent="#a5b4fc", accent2="#67e8f9", accent3="#fcd34d",
    levels=("#1c2129", "#312e81", "#4338ca", "#6366f1", "#a5b4fc"),
)

DATA_LIGHT = Theme(
    "data", "light",
    bg="#f8fafc", surface="#ffffff", border="#e2e8f0",
    text="#0f172a", muted="#475569", faint="#94a3b8",
    accent="#0e7490", accent2="#6d28d9", accent3="#b45309",
    levels=("#e2e8f0", "#a7f3d0", "#34d399", "#059669", "#065f46"),
)
DATA_DARK = Theme(
    "data", "dark",
    bg="#0b1120", surface="#0f172a", border="#1e293b",
    text="#e2e8f0", muted="#94a3b8", faint="#64748b",
    accent="#22d3ee", accent2="#a78bfa", accent3="#fbbf24",
    levels=("#1e293b", "#064e3b", "#047857", "#10b981", "#6ee7b7"),
)

CREATIVE_LIGHT = Theme(
    "creative", "light",
    bg="#fffbf5", surface="#ffffff", border="#e7e5e4",
    text="#1c1917", muted="#57534e", faint="#a8a29e",
    accent="#be185d", accent2="#0e7490", accent3="#4d7c0f",
    levels=("#f5f5f4", "#fbcfe8", "#f472b6", "#db2777", "#9d174d"),
)
CREATIVE_DARK = Theme(
    "creative", "dark",
    bg="#09090b", surface="#111114", border="#27272a",
    text="#fafafa", muted="#a1a1aa", faint="#52525b",
    accent="#f472b6", accent2="#67e8f9", accent3="#a3e635",
    levels=("#18181b", "#500724", "#9d174d", "#db2777", "#f9a8d4"),
)

PALETTES: dict[str, tuple[Theme, Theme]] = {
    "editorial": (EDITORIAL_LIGHT, EDITORIAL_DARK),
    "data": (DATA_LIGHT, DATA_DARK),
    "creative": (CREATIVE_LIGHT, CREATIVE_DARK),
}


def hex_to_rgb(value: str) -> tuple[float, float, float]:
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) / 255 for i in (0, 2, 4))  # type: ignore[return-value]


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
    return "#{:02x}{:02x}{:02x}".format(
        round((ra + (rb - ra) * t) * 255),
        round((ga + (gb - ga) * t) * 255),
        round((ba + (bb - ba) * t) * 255),
    )
