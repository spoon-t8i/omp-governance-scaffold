# perm-record - omp-governance-scaffold (GitHub Pages site)
**Status:** CLOSED 2026-12-23 · the site publishes the governance record, the two SETI write-ups and
the Milky Way 21 cm rotation-curve audit (plain-English + engineering, three pinned figures) with a
docs gate that fails closed; every published page is remote-only and every internal link resolves.

Commits: @42ca6e2 +@c5144ba +@67fbef1 +@c540463 +@de9584b +@251909d +@d7b690e (this record updated);
`main` == `origin/main`, every one pushed through the `pre-push` hook that runs the gate below.

Paths are repo-relative; the site is published under a project path, not the host root.

## Scope
`docs/` is the Pages source. 23 published pages (the checker's count) + one layout-less committed
`docs/index.html`, one
`_layouts/default.html`, generated `llms.txt`/`llms-full.txt`. Nothing under `docs/` is hand-typed:
pages come from `src/make_*_page.py` generators, so a published number traces to a receipt generator,
not to a sentence someone liked.

## Referents (coordinates, not copies)
| what | where |
|---|---|
| The docs gate (225 checks, 0 fail) | `harness/docs_gate.sh` @d7b690e, run `bash harness/docs_gate.sh` |
| Remote-only / image / index / link checker | `src/tools/check_docs_assets.py` @de9584b (6 synthetic-site arms: good passes, each defect class fails) |
| Printed-form guard (paper text vs extraction) | `src/tools/printed_form_check.py` |
| Pilot #7 ERRATUM page | `docs/engineering/seti-plasma.md`, `docs/plain-english/seti-plasma.md` @67fbef1 |
| Exo-IPM Phase 2 pages + gain figure | `docs/engineering/seti-exoipm-opendata.md`, `docs/plain-english/seti-exoipm-opendata.md`, `docs/assets/pilots/fig_exoipm_gain_vs_r.png` @415e995 +@67fbef1, generator `src/make_exoipm_figure.py` |
| Milky Way 21 cm audit pages + three served figures | `docs/plain-english/milkyway-21cm.md`, `docs/engineering/milkyway-21cm.md`, `docs/assets/pilots/fig{1,2,3}_*.png` @d7b690e |
| 21 cm vendor snapshot + figure/pin/data verifier | `harness/vendor/milkyway_21cm/` (7 files, snapshot digest `2f820448…`), `src/tools/milkyway_21cm_vendor.py` (`--sync-vendor` \| `--verify-vendor` \| `--check`) @d7b690e |
| The 21 cm source audit (local-only, **no git remote**) | `~/Projects/milkyway-21cm-rotation-audit` @41eac90, re-pin path `bash harness/docs_gate.sh --sync-milkyway` or `MILKYWAY_SRC=…` |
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
5. **A fixture built inside a command substitution cannot outlive its own `EXIT` trap.** Building the
   21 cm mutant fixture as `root="$(mwdir)"` registered the cleanup trap in the substitution subshell,
   so the tree was deleted the instant the arm asked for it: the mutant row "failed" for the wrong
   reason and the arm exited 0 - a mutant arm that exits 0 reads as "the check is asleep". `mwdir` is
   called as a plain statement and exports `MWR` instead.
6. **A figure pin that seals pixels only cannot catch a wrong number drawn into the figure.**
   `fig_manifest.json` therefore seals both the served PNG bytes and a `data_sha256` over the receipt
   slices that drew them (G2 cube shape and velocity axis, G3 medians and summary, ingest total and
   pin count, M3 symmetry flip), plus the G4 per-figure binding. `--check` re-derives the PNG text
   chunks from the vendored receipts, so a re-sampled figure or a stale pin fails open-eyed rather
   than keeping a caption that no longer matches its own plot.

## Verification at closeout
- `bash harness/docs_gate.sh` -> 225 checks, 0 fail (199 -> 209 figure/nav rows -> 211 path-scrub rows
  -> 225 = 211 + 4 21 cm positive rows + 10 21 cm mutant-registration rows); green through the
  `pre-push` hook on @67fbef1, @c540463, @de9584b, @251909d, @d7b690e and on the commit that edits
  these lines.
- 21 cm arms @d7b690e: `--verify-vendor` -> `VERIFY-OK files=7`; `--check` -> `CHECK-OK figures=3`;
  served PNGs `cmp`-identical to the audit `figs/` at 601740 / 154681 / 123258 B; the vendored
  `run/preflight/SHA256SUMS` carries 18 lines summing to 311626512 B (297.2 MiB). Mutant arms
  `--mutant-{figure-byte,figure-data,pin-stale,fact-drift,g4-cross}-milkyway` each exit rc=1 with
  their control row green (2 pass / 0 fail), and the re-typed `232.9 -> 233.0` page drift fails the
  fact row, so no published numeral is transcribed by hand.
- Live @d7b690e: `/plain-english/milkyway-21cm.html` (15918 B) and `/engineering/milkyway-21cm.html`
  (31634 B) 200, 3 `<img>` each, all three PNGs 200 at exactly their pinned byte counts, the two
  switcher hrefs resolve, served HTML 0 leak hits; `llms.txt` carries both links, `llms-full.txt`
  (442118 B, `bundle_docs.py --check` = current) carries both page titles, `index.html` carries the
  nav entry and both project cards.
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
