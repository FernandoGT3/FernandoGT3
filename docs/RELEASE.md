# Release and rollback

## History

| Change | Pull request | Commit on `main` |
|:--|:--|:--|
| Profile redesign (Profile as Code, layout D2) | #1 | `048ee6d` |
| One `<picture>` per image (theme variants were duplicated) | #2 | `2426bd4` |
| Theme query only (compact layout showed on desktop) | #3 | `ae0a8d1` |
| Phase 0 hardening (pipefail, calendar validation, cache label, alt text, no compact artifacts, opt-in previews) | #4 | `41faac7` |
| Curation: *Research & selected work* as grouped cards | #5 | `a48745d` |

Safety references created before the first release:

* branch `profile-legacy`: `main` before the redesign (`74d8b14`);
* branch `output-legacy`: the images of the old profile (old snake).

Branches cannot be tagged from the automation environment; create a tag from
`profile-legacy` if one is wanted.

## Releasing a change

1. Work on a branch. Every push runs **ci** and builds the images with real data
   (artifact `profile-dist` in the run); nothing is published.
2. Optional visual check on GitHub: *Actions → profile → Run workflow* on the
   branch publishes to `output-preview`; generate a README that points there
   with `python -m profile_pipeline readme --branch output-preview --path preview/README.md`,
   push it, look, then delete `preview/` and the `output-preview` branch.
3. Open a pull request and use **Squash and merge**. The push to `main`
   republishes `output` in about two minutes.

To avoid broken images when a release adds or renames image files, publish
them to `output` before merging (copy the artifact or the `output-preview`
build into `output`, keeping the files the current README uses).

## Rollback

| Situation | Action |
|:--|:--|
| Wrong text or tool | Edit `profile.toml`, run `python -m profile_pipeline readme`, push |
| Broken image or failed build | `output` keeps the last good build (a failed run publishes nothing); fix and push, or re-run **profile** |
| Undo one release | `git revert <commit>` of that squash merge, push |
| Back to the profile before the redesign | `git revert --no-edit 048ee6d^..origin/main` (reverts every commit since the redesign, newest first), push; then `git push -f origin origin/output-legacy:refs/heads/output` to restore the old images |
| README only, keep the automation | `git checkout origin/profile-legacy -- README.md`, commit, push |

The old profile had its own problems (empty snake, external stats cards,
e-mail addresses in plain text): it is a fallback, not a target.
