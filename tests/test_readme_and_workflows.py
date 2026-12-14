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
        refs = set(re.findall(r'(?:src|srcset)="B/([^"]+)"', self.md))
        self.assertTrue(refs)
        self.assertLessEqual(refs, built, refs - built)

    def test_exactly_one_image_per_picture(self):
        # Never two <img> for the same visual: that duplicated panels on the profile page.
        self.assertNotIn("mode-only", self.md)
        self.assertEqual(self.md.count("<img "), self.md.count("<picture>"))
        self.assertNotIn('alt=""', self.md)
        for pic in re.findall(r"<picture>.*?</picture>", self.md, flags=re.S):
            self.assertEqual(pic.count("<img "), 1)
            self.assertIn('media="(prefers-color-scheme: dark)"', pic)
            # Only the theme query: GitHub's profile page rewrites it wholesale, which
            # dropped width conditions and showed compact layouts on desktop.
            self.assertEqual(re.findall(r'media="([^"]+)"', pic), ["(prefers-color-scheme: dark)"])

    def test_sections_are_native_headings(self):
        headings = re.findall(r"^## .*> ([^<>\n]+)$", self.md, flags=re.M)
        self.assertEqual(headings, ["About", "Toolbox & trajectory", "Research & selected work", "Activity", "Behind this page"])

    def test_intro_is_text_not_image(self):
        for paragraph in load_profile()["readme"]["intro"]:
            self.assertIn(paragraph, self.md)

    def test_unconfirmed_projects_are_never_published(self):
        profile = load_profile()
        hidden = [p["name"] for p in profile["projects"] if not p.get("confirmed", True)]
        shown = [p["name"] for p in profile["projects"] if p.get("confirmed", True)]
        for name in hidden:
            self.assertNotIn(name, self.md)
        for name in shown:
            self.assertIn(name, self.md)

    def test_no_corporate_project_descriptions_in_public_config(self):
        # profile.toml is public: confirmed=false hides an entry from the README, not from the repo.
        text = (ROOT / "profile.toml").read_text(encoding="utf-8").lower()
        for term in ('group = "professional', "telecom", "ticket", "triage", "ingestion into bigquery", "cloud run"):
            self.assertNotIn(term, text)

    def test_private_projects_have_no_link(self):
        for p in load_profile()["projects"]:
            if "private" in p["tag"].lower():
                self.assertNotIn("repo", p, p["name"])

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

    def test_shell_uses_pipefail(self):
        # Without an explicit shell, GitHub runs `bash -e`, and `cmd | tee log` hides failures.
        for wf in (self.profile, self.ci):
            self.assertIn("defaults:\n  run:\n    shell: bash", wf)

    def test_checkouts_do_not_persist_credentials(self):
        for wf in (self.profile, self.ci):
            for block in wf.split("- uses: actions/checkout@")[1:]:
                self.assertIn("persist-credentials: false", block.split("- ")[0] + block[:200])

    def test_branch_pushes_never_publish(self):
        publish = self.profile[self.profile.index("  publish:"):]
        self.assertIn("if: github.ref == 'refs/heads/main' || github.event_name == 'workflow_dispatch'", publish)

    def test_output_check_covers_readme_references(self):
        check = self.profile[self.profile.index("name: Check the output"):]
        self.assertIn("README references missing images", check)
        self.assertNotRegex(check.split("upload-artifact")[0], r"-ge \d+")  # no magic file counts

    def test_cron_runs_once_a_day(self):
        cron = re.search(r'cron:\s*"([^"]+)"', self.profile).group(1).split()
        self.assertTrue(cron[0].isdigit() and cron[1].isdigit(), cron)


if __name__ == "__main__":
    unittest.main()
