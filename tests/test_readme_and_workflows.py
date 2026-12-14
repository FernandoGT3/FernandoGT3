import re
import unittest
from pathlib import Path

from profile_pipeline import readme
from profile_pipeline.build import SPECS
from profile_pipeline.data import load_profile
from profile_pipeline.theme import DARK, LIGHT

ROOT = Path(__file__).resolve().parent.parent


class ReadmeTests(unittest.TestCase):
    md = readme.compose(load_profile(), "B/", "L/")

    def test_references_only_built_images(self):
        built = {f"{s.name}-{m}.svg" for s in SPECS for m in ("light", "dark")}
        built |= {f"colophon{c}-{m}.svg" for c in ("", "-compact") for m in ("light", "dark")}
        built |= {"snake-light.svg", "snake-dark.svg"}
        refs = set(re.findall(r'(?:src|srcset)="B/([^"#]+)#gh-(?:light|dark)-mode-only"', self.md))
        self.assertTrue(refs)
        self.assertLessEqual(refs, built, refs - built)

    def test_every_image_has_alt_text_and_both_themes(self):
        self.assertNotIn('alt=""', self.md)
        imgs = re.findall(r"<img [^>]*>", self.md)
        light = [i for i in imgs if "#gh-light-mode-only" in i]
        dark = [i for i in imgs if "#gh-dark-mode-only" in i]
        self.assertEqual(len(light) + len(dark), len(imgs))
        self.assertEqual(len(light), len(dark))
        self.assertNotIn("prefers-color-scheme", self.md)  # OS theme would override GitHub's

    def test_sources_match_their_image_theme(self):
        for pic in re.findall(r"<picture>.*?</picture>", self.md, flags=re.S):
            modes = set(re.findall(r"-(light|dark)(?:\.svg)", pic))
            self.assertEqual(len(modes), 1, pic)

    def test_sections_are_native_headings(self):
        headings = re.findall(r"^## .*> ([^<>\n]+)$", self.md, flags=re.M)
        self.assertEqual(headings, ["About", "Toolbox & trajectory", "Research & projects", "Activity", "Behind this page"])

    def test_intro_is_text_not_image(self):
        for paragraph in load_profile()["readme"]["intro"]:
            self.assertIn(paragraph, self.md)

    def test_contact_is_linkedin_only(self):
        self.assertNotRegex(self.md, r"[\w.+-]+@[\w-]+\.[\w.]+")
        self.assertNotIn("instagram", self.md.lower())

    def test_committed_readmes_are_up_to_date(self):
        profile = load_profile()
        for branch, path in (("output", "README.md"), ("output-preview", "preview/README.md")):
            if not (ROOT / path).exists():  # preview/ is removed at merge time
                continue
            expected = readme.compose(profile, *readme.bases(profile, branch))
            self.assertEqual((ROOT / path).read_text(encoding="utf-8"), expected, path)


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
        publish = self.profile[self.profile.index("  publish:"):]
        self.assertIn("contents: write", publish)  # write access lives only in the publish job
        self.assertNotIn("Platane/snk", publish)
        self.assertNotIn("actions/checkout", publish)
        self.assertNotIn("pip install", publish)

    def test_only_generated_branches_are_written(self):
        pushes = re.findall(r"git push[^\n]*", self.profile)
        self.assertEqual(len(pushes), 1)
        self.assertIn('"$TARGET"', pushes[0])
        self.assertIn("'output' || 'output-preview'", self.profile)

    def test_snake_colours_match_the_theme(self):
        for theme in (LIGHT, DARK):
            line = next(l for l in self.profile.splitlines() if f"snake-{theme.mode}.svg" in l)
            self.assertIn(f"color_snake={theme.accent}", line)
            self.assertIn("color_dots=" + ",".join(theme.levels), line)

    def test_dependencies_are_hash_pinned(self):
        for wf in (self.profile, self.ci):
            for line in re.findall(r"pip install[^\n]*", wf):
                self.assertIn("--require-hashes", line)
        lock = (ROOT / "requirements.txt").read_text()
        for name in re.findall(r"^([a-z0-9_.-]+)==", lock, flags=re.M):
            block = lock.split(f"{name}==", 1)[1].split("\n\n")[0]
            self.assertIn("--hash=sha256:", block, name)

    def test_cron_runs_once_a_day(self):
        cron = re.search(r'cron:\s*"([^"]+)"', self.profile).group(1).split()
        self.assertTrue(cron[0].isdigit() and cron[1].isdigit(), cron)


if __name__ == "__main__":
    unittest.main()
