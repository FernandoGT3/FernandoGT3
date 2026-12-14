import unittest

from profile_pipeline.theme import THEMES, contrast


class ThemeTests(unittest.TestCase):
    def test_text_is_readable_on_every_surface(self):
        for t in THEMES:
            for fg in (t.text, t.muted):
                for bg in (t.bg, t.surface, t.raised):
                    self.assertGreaterEqual(contrast(fg, bg), 4.5, f"{t.mode}: {fg} on {bg}")

    def test_accents_are_distinguishable_from_the_surface(self):
        for t in THEMES:
            for accent in (t.accent, t.accent2, t.accent3):
                self.assertGreaterEqual(contrast(accent, t.surface), 3, f"{t.mode}: {accent}")

    def test_contribution_ramp_is_monotonic_in_contrast(self):
        for t in THEMES:
            steps = [contrast(c, t.surface) for c in t.levels[1:]]
            self.assertEqual(steps, sorted(steps), t.mode)


if __name__ == "__main__":
    unittest.main()
