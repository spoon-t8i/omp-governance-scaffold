# perm-record - omp-governance-scaffold (GitHub Pages site)
**Status:** CLOSED 2026-12-22 · the site publishes the governance record and the two SETI write-ups
with a docs gate that fails closed; every published page is remote-only and every internal link
resolves.

Commits: @42ca6e2 +@c5144ba +@67fbef1 +@c540463 +@de9584b +@251909d (this record); `main` ==
`origin/main`, every one pushed through the `pre-push` hook that runs the gate below.

Paths are repo-relative; the site is published under a project path, not the host root.

## Scope
`docs/` is the Pages source. 22 markdown pages + one layout-less committed `docs/index.html`, one
`_layouts/default.html`, generated `llms.txt`/`llms-full.txt`. Nothing under `docs/` is hand-typed:
pages come from `src/make_*_page.py` generators, so a published number traces to a receipt generator,
not to a sentence someone liked.

## Referents (coordinates, not copies)
| what | where |
|---|---|
| The docs gate (211 checks, 0 fail) | `harness/docs_gate.sh` @de9584b, run `bash harness/docs_gate.sh` |
| Remote-only / image / index / link checker | `src/tools/check_docs_assets.py` @de9584b (6 synthetic-site arms: good passes, each defect class fails) |
| Printed-form guard (paper text vs extraction) | `src/tools/printed_form_check.py` |
| Pilot #7 ERRATUM page | `docs/engineering/seti-plasma.md`, `docs/plain-english/seti-plasma.md` @67fbef1 |
| Exo-IPM Phase 2 pages + gain figure | `docs/engineering/seti-exoipm-opendata.md`, `docs/plain-english/seti-exoipm-opendata.md`, `docs/assets/pilots/fig_exoipm_gain_vs_r.png` @415e995 +@67fbef1, generator `src/make_exoipm_figure.py` |
| Global nav resolution | `docs/_layouts/default.html` + `docs/_config.yml` @de9584b |
| kramdown table-boundary law | whole-row `w()` calls + fence-aware `norm_tables()` in the page generators (`src/make_*_page.py`) |

## Durable findings
1. **A Pages project page cannot link the site root with a bare href.** `_layouts/default.html`
   shipped bare nav hrefs (`theory.html`, `llms.txt`, ...); on a page served at
   `/engineering/x.html` or `/plain-english/x.html` a bare href resolves inside that subdirectory, so
   all 14 nav links 404 on all 16 subdirectory pages while the root pages looked healthy. Fixed by
   routing every nav href through `relative_url` and pinning `baseurl` in `docs/_config.yml` instead
   of trusting whatever the builder happens to set.
2. **A checker that grades local refs only is blind to its own navigation.**
   `check_docs_assets.py` verifies images/page-links/index entries of markdown sources and skips
   remote by design, and the one committed HTML page has no layout, so the gate stayed green over
   224 broken links. The gate's coverage limit is stated in its docstring; live HTTP resolution is
   the only check that sees nav.
3. **The gate leaked local paths because its own source quoted them.** A scrub row that greps for
   `/home/` and `~/.omp` has to match the pattern without containing it, or the tool is the leak;
   first run of the rule reported 9 hits, 2 of them the gate and its harness.
4. **Absent is not verified.** `--verify-vendor` once returned `VENDOR-VERIFY PASS` on a host with no
   data root: an unavailable byte-match control must exit non-zero (`HOST-ABSENT`) or print an
   ungraded INFO row, never a pass.

## Verification at closeout
- `bash harness/docs_gate.sh` -> 211 checks, 0 fail (was 199 -> 209 figure/nav rows -> 211 path-scrub
  rows); run green through the `pre-push` hook on @67fbef1, @c540463, @de9584b, @251909d and on the
  commit that adds these two lines.
- `python3 src/tools/check_docs_assets.py` arms: synthetic good site passes; index-missing,
  page-missing, broken image, local-path, machine-path variants each fail.
- Live: both Phase 2 pages, the figure PNG, the index and root pages 200; 23/23 in-page anchors on
  the engineering page; served HTML contains the figure caption value `9.2178`; after the nav fix all
  21 resolved hrefs on `/engineering/seti-exoipm-opendata.html` are 200, dead=0 on six sampled pages
  (root layout page, root index, both Phase 2 pages, both Pilot #7 pages), and the unprefixed
  host-root URL 404s, which is the negative control proving the prefix is load-bearing.

## Environment at closeout
Python 3 with matplotlib (figure), curl for live checks; GitHub Pages classic builder, source `/docs`,
no local jekyll/ruby available, so Liquid output is verified against the served site, not locally.
