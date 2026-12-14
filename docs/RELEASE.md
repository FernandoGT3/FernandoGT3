# Release and rollback

> First release: December 2026. Safety branches `profile-legacy` (previous `main`) and
> `output-legacy` (previous images) were created before the merge.

Publishing the redesign means merging `claude/nice-mendel-qcox3s` into `main`.
Nothing below runs without the owner's approval.

## Before the merge

1. **Validate the preview** on GitHub: [VALIDATION.md](VALIDATION.md), section 2.
2. **Keep a way back.** Save the current profile and its images in two branches
   (a tag works too, where tags can be pushed):

   ```bash
   git fetch origin main output
   git push origin origin/main:refs/heads/profile-legacy
   git push origin origin/output:refs/heads/output-legacy
   ```

3. **Pre-publish the images** so the new README never shows broken images: copy the
   final `output-preview` build into `output`, **keeping** the old
   `github-contribution-grid-snake.svg`, so the current profile keeps working.
   Do it far from the old workflow's daily run (around 03:00 to 05:00 UTC), and merge right after.

   ```bash
   git fetch origin output-preview output-legacy
   git worktree add /tmp/out origin/output-preview --detach
   git -C /tmp/out show origin/output-legacy:github-contribution-grid-snake.svg > /tmp/out/github-contribution-grid-snake.svg
   git -C /tmp/out add -A && git -C /tmp/out commit -m "pre-publish profile images"
   git -C /tmp/out push -f origin HEAD:refs/heads/output
   ```

4. **Remove the temporary files** on the branch and let CI pass:

   ```bash
   git rm -r preview docs/STATUS.md
   git commit -m "chore: remove validation-only files"
   git push
   ```

   Nothing references them after the merge: `README.md` points only to the
   `output` branch, and CI and the tests skip `preview/README.md` when it is absent.

## Merge

Open a pull request from the branch to `main` and use **Squash and merge**:

* `main` gets one commit, so a rollback is a single `git revert`;
* the prototype images committed during the exploration (about 2 MB) stay in
  the branch history and never enter `main`.

## After the merge

1. The push to `main` starts **profile**, which republishes `output` from `main`
   in about two minutes. Because the images were pre-published, the page never shows broken images.
2. Open github.com/FernandoGT3 in both themes and on a phone.
3. Delete the `output-preview` branch. Keep or delete the feature branch.
4. From then on: a daily build at 06:17 UTC, Dependabot pull requests once a month,
   and updates by editing `profile.toml`, then running `python -m profile_pipeline readme`.

## Rollback

| Situation | Action |
|:--|:--|
| A wrong text or tool | Edit `profile.toml`, regenerate the README, push. The images rebuild on push. |
| A broken image or a failed build | `output` keeps the last good build, because a failed run publishes nothing. Fix it and push, or re-run **profile**. |
| Go back to the previous profile | `git revert <squash-commit>` on `main` and push. This restores the old README and `cobrinha.yml` and removes the new workflows. Then restore the old images with `git push -f origin origin/output-legacy:refs/heads/output`. |
| README only, keep the automation | `git checkout origin/profile-legacy -- README.md`, commit, push. |

The old profile had its own problems: an empty snake, external stats cards and
e-mail addresses in plain text. Use it as a fallback, not as the target.
