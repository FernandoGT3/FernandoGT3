import re
import unittest
import xml.etree.ElementTree as ET
from datetime import date

from profile_pipeline.build import SPECS
from profile_pipeline.components import calendars, story
from profile_pipeline.data import Calendar, Day, load_profile, sample_calendar
from profile_pipeline.theme import THEMES

NS = "{http://www.w3.org/2000/svg}"
BUDGET = {"life": 260_000, "life-rainbow": 260_000}  # bytes; everything else 120 kB


class RenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        profile, cal = load_profile(), sample_calendar()
        cls.svgs = {f"{s.name}-{t.mode}": s.render(profile, cal, t) for s in SPECS for t in THEMES}
        cls.svgs.update({f"colophon-{t.mode}": story.colophon({"run": 1, "date": "2026-12-14"}, t) for t in THEMES})

    def test_well_formed_and_accessible(self):
        for name, svg in self.svgs.items():
            root = ET.fromstring(svg)
            self.assertEqual(root.tag, f"{NS}svg", name)
            self.assertTrue((root.find(f"{NS}title").text or "").strip(), name)
            self.assertTrue((root.find(f"{NS}desc").text or "").strip(), name)
            self.assertEqual(root.get("role"), "img", name)

    def test_safe_and_self_contained(self):
        for name, svg in self.svgs.items():
            self.assertNotIn("<script", svg, name)
            self.assertNotRegex(svg, r"\son\w+=", name)  # no event handlers
            self.assertNotRegex(svg, r'(href|src)="https?://', name)  # no external resources
            self.assertNotRegex(svg, r"url\(https?:", name)

    def test_motion_respects_user_preference(self):
        for name, svg in self.svgs.items():
            if "animation" in svg:
                self.assertIn("prefers-reduced-motion:reduce", svg, name)

    def test_first_frame_is_never_blank(self):
        # Entrance animations must not hide content at t=0 (frozen or off-screen images).
        for name, svg in self.svgs.items():
            self.assertNotIn("both}", svg, name)
            self.assertNotRegex(svg, r"animation:[^;}]*backwards[^;}]*}@keyframes \w+\{0%\{opacity:0", name)

    def test_minimum_type_size(self):
        for name, svg in self.svgs.items():
            for size in re.findall(r"font-size[:=]\"?([0-9.]+)", svg):
                self.assertGreaterEqual(float(size), 12, f"{name}: {size}px")

    def test_size_budget(self):
        for name, svg in self.svgs.items():
            base = name.rsplit("-", 1)[0]
            self.assertLess(len(svg.encode()), BUDGET.get(base, 120_000), name)

    def test_light_and_dark_differ_only_in_colour(self):
        for spec in SPECS:
            light, dark = self.svgs[f"{spec.name}-light"], self.svgs[f"{spec.name}-dark"]
            strip = lambda s: re.sub(r"#[0-9a-f]{6}|base64,[^)]*|opacity:[.0-9]+", "", s)  # noqa: E731
            self.assertEqual(len(re.findall("<rect", light)), len(re.findall("<rect", dark)), spec.name)
            self.assertEqual(strip(light).count("<text"), strip(dark).count("<text"), spec.name)


class LifeTests(unittest.TestCase):
    @staticmethod
    def _board(alive: set[tuple[int, int]], cols: int = 6) -> Calendar:
        start = date(2026, 1, 4)  # a Sunday
        weeks = []
        for c in range(cols):
            weeks.append([Day(date.fromordinal(start.toordinal() + c * 7 + r), int((r, c) in alive),
                              int((r, c) in alive)) for r in range(7)])
        return Calendar(weeks, "sample")

    def test_blinker_oscillates(self):
        cal = self._board({(2, 2), (3, 2), (4, 2)})
        frames = calendars.life_frames(cal, generations=3, inject_level=9)
        self.assertEqual([c for c in range(6) if frames[1][3][c]], [1, 2, 3])
        self.assertEqual(frames[2], frames[0])

    def test_block_is_still_life(self):
        cal = self._board({(2, 2), (2, 3), (3, 2), (3, 3)})
        frames = calendars.life_frames(cal, generations=4, inject_level=9)
        self.assertTrue(all(f == frames[0] for f in frames))

    def test_streaming_keeps_the_board_alive(self):
        frames = calendars.life_frames(sample_calendar(), generations=53)
        self.assertTrue(all(sum(map(sum, f)) > 0 for f in frames))


if __name__ == "__main__":
    unittest.main()


class PageWeightTests(unittest.TestCase):
    def test_readme_weight_budget(self):
        import os
        import re as _re
        from profile_pipeline import readme
        profile, cal = load_profile(), sample_calendar()
        md = readme.compose(profile, "B/", "L/")
        names = _re.findall(r'src="B/([a-z0-9-]+)-light\.svg"', md)  # one variant per <picture>
        specs = {s.name: s for s in SPECS}
        total = 0
        for n in names:
            if n in specs:
                total += len(specs[n].render(profile, cal, THEMES[1]).encode())
        total += 100_000  # snake (Platane/snk) is generated in the workflow; ~94 kB
        # Worst case: the sample calendar is denser than the real one (Life ~185 kB vs ~100 kB).
        self.assertLess(total, 600_000, f"{total / 1024:.0f} KiB")


class CompactLayoutTests(unittest.TestCase):
    """Compact layouts are not published (GitHub's profile page cannot serve them
    by width) but stay in the code; keep them valid so they can be reused."""

    def test_compact_layouts_still_render(self):
        from profile_pipeline.components import calendars, career, hero, story, toolbox
        profile, cal = load_profile(), sample_calendar()
        for theme in THEMES:
            for svg in (hero.hero_compact(profile, theme), toolbox.toolbox_compact(profile, theme),
                        career.gitgraph_compact(profile, theme), career.aries_compact(profile, theme),
                        calendars.life(cal, theme, compact=True), story.colophon({}, theme, compact=True)):
                root = ET.fromstring(svg)
                self.assertEqual(root.get("width"), "480")
