import re
import unittest
from pathlib import Path

from profile_pipeline import readme
from profile_pipeline.build import SPECS
from profile_pipeline.data import load_profile
from profile_pipeline.theme import DARK, LIGHT

ROOT = Path(__file__).resolve().parent.parent


class ReadmeTests(unittest.TestCase):
    def test_every_layout_references_only_built_images(self):
        built = {f"{s.name}-{m}.svg" for s in SPECS for m in ("light", "dark")}
        built |= {f"colophon{c}-{m}.svg" for c in ("", "-compact") for m in ("light", "dark")}
        built |= {"snake-light.svg", "snake-dark.svg"}
        for layout in readme.LAYOUTS:
            md = readme.compose(load_profile(), "B/", layout)
            refs = set(re.findall(r'(?:src|srcset)="B/([^"]+)"', md))
            self.assertTrue(refs, layout)
            self.assertLessEqual(refs, built, f"{layout}: {refs - built}")

    def test_every_image_has_alt_text_and_a_dark_source(self):
        md = readme.compose(load_profile(), "B/")
        self.assertNotIn('alt=""', md)
        self.assertEqual(md.count("<picture>"), md.count('media="(prefers-color-scheme: dark)"'))

    def test_contact_is_linkedin_only(self):
        md = readme.compose(load_profile(), "B/")
        self.assertNotRegex(md, r"[\w.+-]+@[\w-]+\.[\w.]+")  # no e-mail addresses
        self.assertNotIn("instagram", md.lower())


class WorkflowTests(unittest.TestCase):
    profile = (ROOT / ".github/workflows/profile.yml").read_text()
    ci = (ROOT / ".github/workflows/ci.yml").read_text()

    def test_actions_are_pinned_to_commits(self):
        for wf in (self.profile, self.ci):
            for ref in re.findall(r"uses:\s*([^\s#]+)", wf):
                self.assertRegex(ref, r"@[0-9a-f]{40}$", ref)

    def test_permissions_are_minimal(self):
        self.assertIn("permissions:\n  contents: read", self.profile)
        self.assertIn("permissions:\n  contents: read", self.ci)
        self.assertNotIn("contents: write", self.ci)
        self.assertEqual(self.profile.count("contents: write"), 1)

    def test_snake_colours_match_the_theme(self):
        for theme in (LIGHT, DARK):
            line = next(l for l in self.profile.splitlines() if f"snake-{theme.mode}.svg" in l)
            self.assertIn(f"color_snake={theme.accent}", line)
            self.assertIn("color_dots=" + ",".join(theme.levels), line)

    def test_cron_runs_once_a_day(self):
        cron = re.search(r'cron:\s*"([^"]+)"', self.profile).group(1).split()
        self.assertTrue(cron[0].isdigit() and cron[1].isdigit(), cron)


if __name__ == "__main__":
    unittest.main()
