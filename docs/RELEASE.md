# Release and rollback

Publishing the redesign means merging `claude/nice-mendel-qcox3s` into `main`.
Nothing below runs without the owner's approval.

## Before the merge

1. **Validate the preview** on GitHub: [VALIDATION.md](VALIDATION.md), section 2.
2. **Keep a way back.** Tag the current profile and keep a copy of the old images:

   ```bash
   git fetch origin main output
   git tag profile-legacy origin/main
   git push origin profile-legacy
   git push origin origin/output:refs/heads/output-legacy
   ```

3. **Remove the temporary files** on the branch and let CI pass:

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

1. The push to `main` starts **profile**. It publishes the `output` branch in about
   two minutes. Until then the profile page shows broken images: check the Actions tab.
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
| README only, keep the automation | `git checkout profile-legacy -- README.md`, commit, push. |

The old profile had its own problems: an empty snake, external stats cards and
e-mail addresses in plain text. Use it as a fallback, not as the target.
