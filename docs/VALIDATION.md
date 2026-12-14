# Validation on GitHub

Local previews use Chromium and sample data. These checks need GitHub itself.
Run them after pushing `claude/nice-mendel-qcox3s`; nothing here touches `main`.

## 1. Workflows on the branch

- [ ] **ci** run is green (tests + READMEs in sync).
- [ ] **profile** run on the branch is green: *build* succeeds and *publish* is skipped; the `profile-dist` artifact holds about 30 SVGs plus `calendar.json` and `manifest.json`.
- [ ] Optional: a manual run of **profile** on the branch publishes `output-preview` (one commit).
- [ ] `calendar.json` has 365+ days and `"source": "github"` (real data, not the sample).

## 2. Rendering (before merging: the optional preview described in RELEASE.md; after release: the profile page)

| Check | Desktop light | Desktop dark | Phone |
|:--|:--|:--|:--|
| All images load (no broken icons) | [ ] | [ ] | [ ] |
| Theme switch picks the matching images (GitHub settings → Appearance), **also when the OS theme is the opposite** | [ ] | [ ] | [ ] |
| Only one variant of each image is visible (no duplicated panels) | [ ] | [ ] | [ ] |
| Animations play: graph packets, Life, git log replay, colophon | [ ] | [ ] | [ ] |
| Headings show the stage badge and appear in the outline menu (☰) | [ ] | [ ] | [ ] |
| `<details>` opens and shows the Airflow grid and the snake | [ ] | [ ] | [ ] |
| "rainbow" link opens the rainbow Life | [ ] | [ ] | [ ] |

Each image is a single `<picture>` with only the theme query, so a panel can
never appear twice and desktop always gets the wide layout. On phones the wide
images are scaled down. Check that the profile page and the README file view
look the same.

Phone: test both the mobile browser and the GitHub app; they render READMEs
differently.

## 3. Data

- [ ] Totals in the Airflow grid match the profile's contribution graph.
- [ ] If *Include private contributions* is enabled, the grid says "incl. N private".
- [ ] The snake shows a populated grid (the old one did not).

## 4. Failure handling (optional)

- [ ] Re-run **profile**: publishing the same content again succeeds.
- [ ] Calendar validation and cache fallback are covered by unit tests (`tests/test_data.py`); a broken live response falls back to the cache, labelled "cached GraphQL" / "cache".

## 5. Performance

- [ ] Browser dev tools → Network → Img: ≈ 240 kB of SVG on desktop, ≈ 0.4 MB with the collapsed section open.

## 6. Release and rollback

See [RELEASE.md](RELEASE.md).
