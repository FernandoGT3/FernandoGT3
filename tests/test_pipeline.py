import unittest
import xml.etree.ElementTree as ET
from datetime import date

from profile_pipeline.build import COMPONENTS
from profile_pipeline.components import calendars
from profile_pipeline.data import Calendar, Day, load_profile, parse_calendar, sample_calendar
from profile_pipeline.theme import PALETTES, contrast


class ThemeTests(unittest.TestCase):
    def test_text_contrast_is_accessible(self):
        for light, dark in PALETTES.values():
            for t in (light, dark):
                for fg in (t.text, t.muted):
                    for bg in (t.bg, t.surface):
                        self.assertGreaterEqual(contrast(fg, bg), 4.5, f"{t.slug}: {fg} on {bg}")


class DataTests(unittest.TestCase):
    def test_sample_is_deterministic_and_sunday_first(self):
        a, b = sample_calendar(), sample_calendar()
        self.assertEqual(a.total, b.total)
        self.assertEqual(a.weeks[0][0].date.weekday(), 6)  # Sunday
        self.assertTrue(all(len(w) == 7 for w in a.weeks[:-1]))

    def test_parse_graphql_payload(self):
        body = {"data": {"user": {"contributionsCollection": {"contributionCalendar": {"weeks": [
            {"contributionDays": [
                {"date": "2026-12-13", "contributionCount": 0, "contributionLevel": "NONE"},
                {"date": "2026-12-14", "contributionCount": 5, "contributionLevel": "FOURTH_QUARTILE"},
            ]}]}}}}}
        cal = parse_calendar(body)
        self.assertEqual(cal.total, 5)
        self.assertEqual(cal.days[1].level, 4)
        self.assertEqual(cal.longest_streak, 1)


class LifeTests(unittest.TestCase):
    def test_blinker_oscillates(self):
        # 7 rows x 5 cols board with a vertical blinker in the middle column.
        weeks = []
        start = date(2026, 1, 4)  # Sunday
        for c in range(5):
            week = []
            for r in range(7):
                alive = c == 2 and r in (2, 3, 4)
                week.append(Day(date.fromordinal(start.toordinal() + c * 7 + r), 1 if alive else 0, 1 if alive else 0))
            weeks.append(week)
        frames = calendars.life_frames(Calendar(weeks, "sample"), generations=3, inject_level=9)
        horizontal = [[frames[1][r][c] for c in range(5)] for r in range(7)]
        self.assertEqual([c for c in range(5) if horizontal[3][c]], [1, 2, 3])
        self.assertEqual(frames[2], frames[0])


class RenderTests(unittest.TestCase):
    def test_every_component_renders_valid_accessible_svg(self):
        profile, cal = load_profile(), sample_calendar()
        for name, (fn, needs_cal) in COMPONENTS.items():
            for theme in PALETTES["data"]:
                svg = fn(cal, theme) if needs_cal else fn(profile, theme)
                root = ET.fromstring(svg)
                ns = "{http://www.w3.org/2000/svg}"
                self.assertEqual(root.tag, f"{ns}svg", name)
                self.assertTrue(root.find(f"{ns}title").text, name)
                self.assertIn("prefers-reduced-motion", svg, name)
                self.assertNotIn("<script", svg, name)
                self.assertLess(len(svg), 400_000, name)


if __name__ == "__main__":
    unittest.main()
