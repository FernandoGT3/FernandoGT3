# Validation on GitHub (before merging)

Local previews use Chromium and sample data. These checks need GitHub itself.
Run them after pushing `claude/nice-mendel-qcox3s`; nothing here touches `main`.

## 1. Workflows on the branch

- [ ] **ci** run is green (tests + READMEs in sync).
- [ ] **profile** run is green and its summary says *Published to `output-preview`*.
- [ ] Branch `output-preview` exists, holds one commit, about 40 SVGs plus `calendar.json` and `manifest.json`.
- [ ] `calendar.json` has 365+ days and `"source": "github"` (real data, not the sample).

## 2. Rendering (open `preview/README.md` on the branch)

| Check | Desktop light | Desktop dark | Phone |
|:--|:--|:--|:--|
| All images load (no broken icons) | [ ] | [ ] | [ ] |
| Theme switch picks the matching images (GitHub settings → Appearance), **also when the OS theme is the opposite** | [ ] | [ ] | [ ] |
| Only one variant of each image is visible (no duplicated panels) | [ ] | [ ] | [ ] |
| Animations play: graph packets, Life, git log replay, colophon | [ ] | [ ] | [ ] |
| Headings show the stage badge and appear in the outline menu (☰) | [ ] | [ ] | [ ] |
| `<details>` opens and shows the Airflow grid and the snake | [ ] | [ ] | [ ] |
| "rainbow" link opens the rainbow Life | [ ] | [ ] | [ ] |
| **Compact images are served** below 600 px (hero becomes vertical) | — | — | [ ] |

If both variants of an image appear, GitHub stopped honouring the
`#gh-*-mode-only` suffixes on that page: report it and fall back to a single
theme-neutral variant. If the compact images are not served (the app ignores
`media="(max-width: 600px)"`), nothing breaks: the wide image is shown.
Decide then whether the wide images are legible enough or whether the compact
layout should become the only layout for the text-heavy panels.

Phone: test both the mobile browser and the GitHub app; they render READMEs
differently.

## 3. Data

- [ ] Totals in the Airflow grid match the profile's contribution graph.
- [ ] If *Include private contributions* is enabled, the grid says "incl. N private".
- [ ] The snake shows a populated grid (the old one did not).

## 4. Failure handling (optional)

- [ ] Re-run **profile**: publishing the same content again succeeds.
- [ ] Temporary break: set `MIN_DAYS = 9999` in `build.py` on a scratch branch → the run fails and `output-preview` keeps the previous build.

## 5. Performance

- [ ] Browser dev tools → Network → Img: ≈ 480 kB of SVG on desktop (both theme variants are fetched), ≈ 0.7 MB in total.

## 6. Merge (only with the owner's approval)

1. Remove `preview/` and, after the merge, delete the `output-preview` branch.
2. Merge to `main`; the push triggers **profile**, which publishes `output`.
3. Check the profile page itself (github.com/FernandoGT3) in both themes and on a phone.
4. The daily schedule starts from the next 06:17 UTC.
