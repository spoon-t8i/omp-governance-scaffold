# perm-record - omp-governance-scaffold (GitHub Pages site)
**Status:** CLOSED 2026-12-25 · the site publishes the governance record, the two SETI write-ups,
the Milky Way 21 cm rotation-curve audit, the Galaxy Morphology Grad-CAM vision audit and the SETI
broadband / pulse-train FAR-locked bake-off audit and the pointing-aware commensal RFI ranking
audit and its unseen-band 7.5 GHz generalization follow-up (plain-English + engineering; the four figure-bearing audits carry three pinned figures each, the generalization pages are receipt-and-table driven with none) with a docs gate that fails closed; every published page is remote-only and every internal link resolves.

Commits: @42ca6e2 +@c5144ba +@67fbef1 +@c540463 +@de9584b +@251909d +@d7b690e +@34f92e9 +@270c720 +@f09fbe6 +@d1573a3 +@1fb0445 (Milky Way 21 cm rotation-curve dual-track re-publication with the Sofue 2019 cross-check, superseding the @d7b690e pages; this record updated) +@087c570 (unseen-band commensal RFI generalization dual-track pages, this record updated);
pushed through the `pre-push` hook that runs the gate below (`1d68f3a..d1573a3`), the hook run reading
268 pass / 0 fail with the live arm honestly printing INFO "Pages build is behind HEAD", and 269/0 once
Pages served HEAD (the extra row is that live arm grading green). Before the commit the gate read 269
checks / 268 pass / 1 fail: the failing row is the sync-write-set row that refuses to call vendored
output current while it is still untracked, and it stops registering once the output is committed.

@087c570 and the record commit @0206071 went through the same hook (`6d57c0d..087c570`, then `087c570..0206071`), each hook run reading 283 pass / 0 fail with the live arm honestly printing INFO "Pages build is behind HEAD", and 284 pass / 0 fail once Pages served HEAD (the extra row is that live arm grading green).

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
| The docs gate (283 checks, 0 fail; 284 once Pages serves HEAD) | `harness/docs_gate.sh` @087c570, run `bash harness/docs_gate.sh` |
| Remote-only / image / index / link checker | `src/tools/check_docs_assets.py` @de9584b (6 synthetic-site arms: good passes, each defect class fails) |
| Printed-form guard (paper text vs extraction) | `src/tools/printed_form_check.py` |
| Pilot #7 ERRATUM page | `docs/engineering/seti-plasma.md`, `docs/plain-english/seti-plasma.md` @67fbef1 |
| Exo-IPM Phase 2 pages + gain figure | `docs/engineering/seti-exoipm-opendata.md`, `docs/plain-english/seti-exoipm-opendata.md`, `docs/assets/pilots/fig_exoipm_gain_vs_r.png` @415e995 +@67fbef1, generator `src/make_exoipm_figure.py` |
| Milky Way 21 cm audit pages + three served figures | `docs/plain-english/milkyway-21cm.md`, `docs/engineering/milkyway-21cm.md`, `docs/assets/pilots/fig{1,2,3}_*.png` @d7b690e |
| 21 cm vendor snapshot + figure/pin/data verifier | `harness/vendor/milkyway_21cm/` (7 files, snapshot digest `2f820448…`), `src/tools/milkyway_21cm_vendor.py` (`--sync-vendor` \| `--verify-vendor` \| `--check`) @d7b690e |
| The 21 cm source audit (local-only, **no git remote**) | `~/Projects/milkyway-21cm-rotation-audit` @41eac90, re-pin path `bash harness/docs_gate.sh --sync-milkyway` or `MILKYWAY_SRC=…` |
| Galaxy Grad-CAM audit pages + three served figures | `docs/plain-english/galaxy-morphology-gradcam.md`, `docs/engineering/galaxy-morphology-gradcam.md`, `docs/assets/pilots/fig{1,2,3}_*.png` @34f92e9 |
| Grad-CAM vendor snapshot + figure/pin/data verifier | `harness/vendor/galaxy_gradcam/` (6 receipt files, snapshot digest `f00aba57…`), `src/tools/galaxy_gradcam_vendor.py` (`--sync-vendor` \| `--verify-vendor` \| `--check`) @34f92e9 |
| The Grad-CAM source audit (local-only, **no git remote**) | `~/Projects/galaxy-morphology-gradcam-audit` @04b23e9, re-pin path `bash harness/docs_gate.sh --sync-galaxy` or `GALAXY_SRC=…` |
| Commensal pointing-RFI audit pages + three served figures | `docs/plain-english/commensal-pointing-rfi-ranker.md`, `docs/engineering/commensal-pointing-rfi-ranker.md`, `docs/assets/pilots/fig{1,2,3}_*.png` @d1573a3 |
| Commensal vendor snapshot + figure/pin/data verifier | `harness/vendor/commensal_pointing/` (20 pinned files, snapshot digest `b864459f…`), `src/tools/commensal_pointing_vendor.py` (`--sync-vendor` \| `--verify-vendor` \| `--check`) @d1573a3 |
| The commensal pointing source audit (local-only, **no git remote**) | `~/Projects/commensal-pointing-rfi-audit` @abfa555, re-pin path `bash harness/docs_gate.sh --sync-commensal` or `COMMENSAL_POINTING_SRC=…` |
| Commensal generalization audit pages (no figures, by design) | `docs/plain-english/commensal-pointing-rfi-generalization.md`, `docs/engineering/commensal-pointing-rfi-generalization.md` @087c570 |
| Generalization vendor snapshot + receipt/pin/contract/fact verifier | `harness/vendor/commensal_gen/` (8 pinned artifacts, `pin.json` 26 pins, derived `contract_manifest.json`), `src/tools/commensal_gen_vendor.py` (`--sync-vendor` \| `--verify-vendor` \| `--check` \| `--facts`) @087c570 |
| The generalization source audit (local-only, **no git remote**) | `~/Projects/commensal-pointing-rfi-generalization` @0b00a27, re-pin path `bash harness/docs_gate.sh --sync-commensal-gen` or `COMMENSAL_GEN_SRC=…` |
| Global nav resolution | `docs/_layouts/default.html` + `docs/_config.yml` @de9584b |
| kramdown table-boundary law | whole-row `w()` calls + fence-aware `norm_tables()` in the page generators (`src/make_*_page.py`) |
| Root README pilot surfacing | `README.md` "Published Science Audits" table @270c720 (root README carried no pilot links before it) |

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

7. **A verifier that re-states the leak patterns is caught by the leak scan it ships in.** The
   Grad-CAM gate row first re-typed the home-path grep and the vendor tool carried its own byte
   literals for it, so the site's own rule - zero hits in any changed file - flagged the detectors
   instead of the data. Both now call the one rule set: `vendor_scrub.py --check` in the gate and
   `scrub_str` in the tool, which also scans the latin-1-decoded pixel bytes, so a PNG that
   carries a host path is refused at sync (`SYNC-REFUSED`, rc=2) rather than rewritten - the
   figure pins demand byte identity.
8. **The brief's numerals are not truth; the receipts are.** The sync brief demanded "60 duplicate
   groups" on the Grad-CAM pages; the vendored `G2_dataset_splits.json` binds `duplicate_exclusion`
   = 59 across three corroborating fields (+ 3 uniform frames = 62 excluded -> 17,674 usable), and
   the fact-drift mutant arm re-derives the numeral from the receipt bytes. The wrong 60 was
   refused and the published 59 kept: a receipt-bound page cannot be re-typed by a request that
   misremembers it.
9. **An index sync that only reaches `docs/` misses the repo's front door.** `README.md` advertised
   the CFS-G4/G5/G6 saga for weeks while carrying zero links to the published two-tier pilots;
   `check_docs_assets.py` grades the Pages tree by design, so a reader arriving through the GitHub
   repo page could not find Grad-CAM, 21 cm, or Exo-IPM. Fixed by a README table whose numerals
   also trace to the receipts, not to the prose it links.

10. **A mode block inserted after another mode's `if ... then` line is nested, not appended.** The
    commensal rows first landed one line late, inside the `sixpage` arm's body; `bash -n` still passed
    and the arms printed `passed: 0 failed: 0 / checks: 0`, which is what a dead code path looks like
    from the outside. The insertion helper now anchors *before* the following block, asserts the anchor
    is unique, and an arm that registers zero rows is read as a broken arm, not a clean one.
11. **A `bytes` label on a `len(str)` is a false STALE alarm waiting for a non-ASCII page.**
    `bundle_docs.py` measures the rebuild and the on-disk bundle in characters, so the commensal bundle
    reads `current (533264 bytes)` while `wc -c` says 534246 - the 982-byte gap is 982 multi-byte
    characters, not drift. The load-bearing check stays `cmp` of the served `llms-full.txt` against the
    committed one (identical), not a size quoted by the generator.

12. **A mutant MODE missing from the tail allow-list exits 0 on a caught fault.** The gate's arms
    exit 1 only when the control fired *and* the MODE is listed in the allow-list before the final
    tally (`harness/docs_gate.sh` tail); the generalization arms caught their tokens and still
    returned rc=0, so the self-check reported "rejects (rc=1): want 1 got 0" for exactly the two
    MODEs whose checks it graded. A new arm registers in two places - the MODE dispatch and that
    allow-list - or it is a silent arm.
13. **An arm whose fixture patch raises exits 1 for the wrong reason.** The generalization pin arm
    perturbed `dataset.bytes` (the scrubbed `G3_evaluation.json` carries no such key; the byte total
    lives in `download_receipts.json`) and the fact arm perturbed `86.1%` (the engineering page
    prints `0.861`); each `KeyError`/`AssertionError` made the mutant row FAIL, rc came out 1, and
    the arm looked like a caught sabotage while the real field was untouched. Every fixture patch
    now asserts the exact field or string it perturbs exists before writing, and an arm is graded on
    its dedicated token plus a green control row, never on `rc` alone.

## Verification at closeout
- Commensal generalization pilot @087c570 (source audit local-only @0b00a27, **no git remote**):
  `python3 src/tools/commensal_gen_vendor.py --verify-vendor` -> `VERIFY-OK files=8 receipts=3
  pins=26 downloads=9 head=0b00a27`; `--check` -> `CHECK-OK contract=4189d3729bd8 dev_head=abfa555
  pins=11 outcome=supported prereg=pinned`; `--facts` -> `FACT-OK pages=2 facts=104`, so every
  published numeral is re-derived from the vendored bytes at gate time (104 values across the two
  pages, gate floor 25). `pin.json` pins 8 artifacts (3 `G*` receipts, `SHA256SUMS`,
  `download_receipts.json`, `frozen_contract.json`, `PREREGISTRATION.md`, `perm-record.md`) under
  26 SHA-256 pins; `contract_manifest.json` is derived at sync and deliberately excluded from the
  pinned set so a manifest tamper dies on `CONTRACT-CROSS` rather than `PIN-MISMATCH`, and it binds
  the contract body digest (`4189d3729bd8`), `dev_source_head=abfa555` + its 11 pinned files, the
  `G3` recorded `contract_digest` with `outcome.class=supported`, and the download provenance
  (9 files, all HTTP 200, sum == `total_bytes` 662,703,468). `--check` also re-derives the unseen
  test set from `G2_preflight_pointings.json` against `G3.dataset` (9 scans, 4 pointings, separations
  4.5454-12.8548 deg, 0 scan/frequency/pointing overlap), so the two receipts cannot disagree.
  `bash harness/docs_gate.sh --sync-commensal-gen` re-vendors the live audit repo and prints 4 pass /
  0 fail with the working tree left clean (0 dirty files), so the snapshot is derived, not typed.
- Generalization arms @087c570: `--mutant-pin-stale-commensal-gen` -> `PIN-MISMATCH` (vendored
  `G3` channel count +1), `--mutant-contract-cross-commensal-gen` -> `CONTRACT-CROSS` (manifest
  `dev_source_head` flipped), `--mutant-fact-drift-commensal-gen` -> `FACT-DRIFT` (`0.861` ->
  `0.862` on the engineering page), `--mutant-prereg-stale-commensal-gen` -> `PREREG-DRIFT`
  (governance line appended to the vendored `PREREGISTRATION.md`); each exits rc=1 with its HEAD
  control green (2 pass / 0 fail). The fact rows also bind the two local-only disclosure lines and
  the `--sync-commensal-gen` re-pin path, so a page that stops calling the audit local-only fails.
  `python3 src/tools/vendor_scrub.py --check docs harness/vendor` -> CHECK-OK over 327 text files
  (0 hits), and `git show HEAD` added lines carry 0 hits for the home-path, `.omp` and temp-path
  patterns - the new gate code delegates all leak checks to the central scrubber.
  `bash harness/docs_gate.sh` -> 283 pass / 0 fail at the commit, 284 pass / 0 fail with the live row graded; `bundle_docs.py --check` current and
  `check_docs_assets.py` ok (23 pages, 0 unresolved).
- Live @087c570 (Pages served the new bytes within ~40 s):
  `/plain-english/commensal-pointing-rfi-generalization.html` (17,100 B) and
  `/engineering/commensal-pointing-rfi-generalization.html` (44,384 B) 200, **0 `<img>` on each** -
  the audit has no figures and none were fabricated, so the pages cross-link the companion
  `commensal-pointing-rfi-ranker` pages for the original S-band figures. All 19 hrefs on each page
  resolve 200 (38/38, dead=0), served HTML 0 leak hits; the engineering page prints
  `--sync-commensal-gen`, `FAR_real`, `M1-M6`, `0.861`, `20261226`, the plain-English page prints
  `86.1%`, `85.7%`, `90.5%`, `0.492`, `12.8548`, `4.5454`, `662,703,468`, `26/26`, and both print
  `local-only`, `0b00a27`, `abfa555`, `4189d37`. `llms.txt` indexes both pages, the served
  `llms-full.txt` (556,039 B) is `cmp`-identical to the committed bundle and carries both page
  titles, `index.html` carries the nav entry and both cards, and the unprefixed host-root URL still
  404s (the negative control that keeps the path prefix load-bearing).
- Milky Way 21 cm rotation-curve re-publication @1fb0445 (audit repo local-only @615c58e, no git
  remote): `python3 src/tools/milkyway_21cm_vendor.py --verify-vendor` -> `VERIFY-OK files=7
  receipts=4 pins=20 downloads=5`; `--check` -> `CHECK-OK figures=3 ihdr=pinned bytes=pinned`.
  `fig_manifest.json` is derived at sync and deliberately excluded from the pinned file set (a
  pinned manifest would die on `PIN-MISMATCH` before its data/G4 content checks could read it,
  blinding both content arms); it binds the three served PNG geometries (1170x720, 1050x990,
  1680x1200), a recomputable `data_sha256=5e7262dbfed86c29…` over the `G3_physics.json` values and
  a `g4_binding` cross-checked against `G4_figures.json`. Served figures `cmp`-identical to the
  audit `figs/` at 150512 / 120558 / 457024 B. All 40 page numerals (22 engineering + 18
  plain-English) are re-derived from the vendored receipts at gate time, never transcribed
  (`138.435`, `+155.951`, `53.4σ`, `r=0.8334`, `+35.757`, `20 pins`, `615c58e`, fig2 bytes/IHDR);
  a one-digit page drift fails the fact row. Mutant arms
  `--mutant-{figure-byte,figure-data,pin-stale,fact-drift,g4-cross}-milkyway` each exit rc=1 on
  their own token (`FIG-STALE-PIXELS`, `FIG-STALE-DATA`, `PIN-MISMATCH`, `FACT-DRIFT`,
  `FIG-RECEIPT-CROSS`) with the HEAD control green (2 pass / 0 fail each). The new gate code holds
  no `/home/` literals - the sync leak row delegates to central `vendor_scrub` (315 text files,
  0 hits). `bash harness/docs_gate.sh` -> 269 pass / 0 fail: the tally holds at 269 because the 5
  positive and 10 mutant-registration milkyway rows were re-pointed at the new pages, net zero;
  the 270 -> 269 pre/post-commit swing is the conditional `live published page == HEAD` row, an
  honest signal, not lost coverage.
- Live @1fb0445: `/plain-english/milkyway-21cm-rotation-curve.html` (11962 B) and
  `/engineering/milkyway-21cm-rotation-curve.html` (25344 B) 200, 3 `<img>` each, all three PNGs
  200 at exactly their pinned byte counts, the switcher href resolves, served HTML 0 leak hits;
  the served engineering page carries `138.435`, `0.8334`, `local-only` and `--sync-milkyway`;
  `llms.txt` carries both links, `llms-full.txt` (527782 B, `bundle_docs.py --check` = current)
  names the new pages 5x, `index.html` carries the nav entry and both cards; the superseded
  `milkyway-21cm.html` pages now 404. Pushed through the same `pre-push` hook
  (`f485943..1fb0445`, rc=0); Pages served HEAD within ~45 s.
- Commensal pointing pilot @d1573a3: `python3 src/tools/commensal_pointing_vendor.py --verify-vendor`
  -> `VERIFY-VENDOR: 19 vendored files + 3 served figures byte-identical to
  commensal-pointing-rfi-audit@abfa555405bf`; `--check` -> `CHECK-OK commensal_pointing_vendor.py:
  20 vendored files, 3 figure pins, data_sha256=cb5a20743029, source_head=abfa555405bf local-only`.
  `pin.json` pins 20 receipt files under tree digest `b864459f16933756…` and the vendored
  `SHA256SUMS` keeps its 30 lines; `fig_manifest.json` binds the served IHDR geometry (1642x660,
  1277x588, 1480x713), so the printed pixel sizes are a checked value. `--sync-commensal` against the
  live audit repo prints 3 pass / 0 fail and re-derives the committed snapshot unchanged.
  `--mutant-{figure-byte,figure-data,pin-stale,fact-drift,g4-cross}-commensal` each exit rc=1 with
  their control row green (2 pass / 0 fail); the fact probe binds `FACT-OK facts=102`, including the
  minimum pointing separation `1.119999` deg and the locked pointing threshold, so a page numeral
  cannot be re-typed.
- Live @d1573a3 (Pages served the new bytes within ~40 s): `/engineering/commensal-pointing-rfi-ranker.html`
  (52,827 B) and `/plain-english/commensal-pointing-rfi-ranker.html` (26,683 B) 200, all three PNGs 200 at
  exactly their pinned byte counts (393,574 / 80,389 / 110,733) with live SHA-256 equal to the pinned
  digest (`c8d487d75c48…`, `7e8f2e697c54…`, `57a04701084c…`), `llms.txt` indexes both pages, the
  served `llms-full.txt` (534,246 B) `cmp`-identical to the committed bundle, `index.html` carrying the nav
  entry and both cards. `python3 src/tools/vendor_scrub.py --check docs harness/vendor` -> CHECK-OK over
  313 text files, rc 0.
- The commensal source repo carries no git remote, so its receipts are vendored rather than linked: both
  pages print `source_head abfa555405bf33f8aa8fee9fca1ff9311f975b15`, say the audit is local-only, and the
  engineering page names `./harness/docs_gate.sh --sync-commensal` as the re-pin path; a gate row fails
  closed if either page stops calling it local-only or the engineering page drops the re-pin path.
- Bake-off pilot @f09fbe6 +@d1560ba: `python3 src/tools/seti_far_vendor.py
  --verify-vendor` -> `CHECK-OK seti_far_vendor.py: 13 vendored files, 3 figure pins` (rc 0),
  `--check` -> 3 served figures on their pinned bytes (rc 0); served PNGs `cmp`-identical to the
  audit `figs/` at 123850 / 85447 / 121075 B. `pin.json` pins 13 receipt files under tree digest
  `c743e729b18607277124db0077943b4634d08cd0646177e0e4f354d0dc3094fa`; `fig_manifest.json` binds the
  served IHDR geometry (1470x1092, 1652x658, 1652x658), so the printed pixel sizes are a checked
  value, not a caption. `--mutant-{figure-byte,figure-data,pin-stale,fact-drift,g4-cross}-seti-far`
  each exit rc=1 with their control row green (2 pass / 0 fail). `sbf_fact_ok` binds 89 quoted
  values, including the exact cliff thresholds (`0.36064451932907104`, `41.75`,
  `14.708375930786133`) and the three pixel geometries, so a page numeral cannot be re-typed.
- Live @f09fbe6 (Pages served the new bytes within 32 s): `/plain-english/seti-broadband-far-bakeoff.html`
  (28,662 B) and `/engineering/seti-broadband-far-bakeoff.html` (56,078 B) 200, 3 `<img>` each, all six
  figure requests 200 at exactly their pinned byte counts (123,850 / 85,447 / 121,075), the switcher href
  resolves in both directions, `llms.txt` indexes both pages, `llms-full.txt` (497,891 B as served) carries
  both titles and `index.html` carries the nav entry and both cards. The only `/home/`, `.omp` and `/tmp/`
  occurrences in the served HTML are the ellipsis forms (`/home/…`) in the engineering page's own hygiene
  sentence, which quote the rule without a username; the negative control is real - appending one line
  containing a literal home path (`/home/<user>/…`) to a copy of that page makes
  `python3 src/tools/vendor_scrub.py --check docs harness/vendor` print `HOME-LEAK …:342` and exit rc 5.
- The bake-off source repo carries no git remote, so its receipts are vendored rather than linked:
  both pages print `source_head 67f23961e516b1924ecf1d9419e47c42ca2c15d8`, name
  `./harness/docs_gate.sh --sync-seti-far` as the re-pin path, and the engineering page says the
  snapshot is read-only and re-derives from the audit tree - no GitHub URL is quoted anywhere.
  `python3 src/tools/vendor_scrub.py --check docs harness/vendor` -> rc 0 over 290 text files, the
  24 vendored receipt lines carrying `/home/` kept as evidence under their own marker.
- `bash harness/docs_gate.sh` -> 253 checks, 0 fail (240 -> 253 = +14 bake-off rows: 4 positive
  (vendor verify, pinned pixels + IHDR geometry + drawn data, embed-on-both-pages, quoted FAR
  numerals), 1 hygiene row extended to the new vendor tree, 5 sabotage + 5 control arms,
  usage-line, sync-branch and bundle-current rows; `--sync-seti-far` with no live audit repo prints
  the skip and exits 0). `bundle_docs.py` 497,107 B, `--check` current; `check_docs_assets.py`
  23 pages / 0 unresolved.
- README/index surfacing @270c720 (pushed 20c66c7..270c720; Pages served the new bytes within 45 s):
  root README gained the three-audit two-tier table (Grad-CAM tracks headline the Milky Way 21 cm
  and Exo-IPM rows); plain-English page glossed `t-SNE`; `bundle_docs.py` regenerated
  (460,637 B, `--check` current); `galaxy_gradcam_vendor.py --verify-vendor` -> VERIFY-OK
  receipts=6, `--check` -> CHECK-OK figures=3; `check_docs_assets.py` 23 pages / 0 unresolved;
  the three served PNGs byte-identical (`git diff` over `docs/assets` empty). The gate read
  239/0 while the commit was unpushed - the live-pages arm prints INFO "Pages build is behind
  HEAD" by design - and 240/0 post-push with that arm grading green: the one-row difference is
  the honest signal, not a missing check.
- `bash harness/docs_gate.sh` -> 240 checks, 0 fail (225 at the 21 cm closeout -> 240 = +14 Grad-CAM
  rows: 4 positive (vendor verify, pinned pixels + drawn data, embed-on-both-pages, quoted
  numerals) + 10 mutant-registration; the conditional radio `--verify-live` row grades once the
  push is live, so an offline run honestly reads 239); green through the `pre-push` hook on
  @67fbef1, @c540463, @de9584b, @251909d, @d7b690e, @34f92e9 and on the commit that edits
  these lines.
- 21 cm arms @d7b690e: `--verify-vendor` -> `VERIFY-OK files=7`; `--check` -> `CHECK-OK figures=3`;
  served PNGs `cmp`-identical to the audit `figs/` at 601740 / 154681 / 123258 B; the vendored
  `run/preflight/SHA256SUMS` carries 18 lines summing to 311626512 B (297.2 MiB). Mutant arms
  `--mutant-{figure-byte,figure-data,pin-stale,fact-drift,g4-cross}-milkyway` each exit rc=1 with
  their control row green (2 pass / 0 fail), and the re-typed `232.9 -> 233.0` page drift fails the
  fact row, so no published numeral is transcribed by hand.
- Grad-CAM arms @34f92e9: `--verify-vendor` -> `VERIFY-OK receipts=6`; `--check` -> `CHECK-OK
  figures=3`; served PNGs `cmp`-identical to the audit `figs/` at 4359643 / 82053 / 206701 B.
  Mutant arms `--mutant-{figure-byte,figure-data,pin-stale,fact-drift,g4-cross}-galaxy` each exit
  rc=1 with their control green (2 pass / 0 fail), and a clean re-sync reproduces the committed
  snapshot byte-for-byte (only `pin.json`'s `source_head` differs, absent in a git-less fixture),
  so the snapshot is derived, not typed.
- Live @34f92e9: `/plain-english/galaxy-morphology-gradcam.html` and
  `/engineering/galaxy-morphology-gradcam.html` 200, 3 `<img>` each, all three Grad-CAM PNGs 200
  at exactly their pinned byte counts, the switcher hrefs resolve, served HTML 0 leak hits.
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

## Closeout 2026-12-26: CHIME/FRB Catalog 2 (Modules 1-4) dual-track pages
**Status:** CLOSED 2026-12-26 · human-approved push; `main...origin/main` in sync at `18e66ea`.

The closed repeater audit publishes as two receipt-governed tracks -
`docs/plain-english/chime-frb-cat2-repeater-governance.md` (9,783 B) and
`docs/engineering/chime-frb-cat2-repeater-governance.md` (13,420 B) - wired into `docs/index.html`,
the `bundle_docs.py` ORDER, `docs/llms.txt` and `docs/llms-full.txt` (610,055 B,
sha256 `3adfc3cbb89988fd...`). Every rendered metric, McNemar p-value, candidate ID and commit SHA is
derived at generation time from vendored receipts, never from prose.

New tools: `src/tools/chime_vendor.py` (`--sync-vendor / --check / --facts / --site`) vendors the
audit's JSON and text artifacts under `harness/vendor/chime_frb_cat2/` (raw `.bin` score streams
stay behind), verifies all 56 pins of `run/preflight/SHA256SUMS`, and re-checks 0 source-ID/TNS/event/row
overlap, 10 bake-off cells, 20 review-packet entries with 4 triple-arm consensus IDs, 70 operating
points, 126 McNemar tables with 0/63 row-level marginal contradictions against operating-point
`test_tp_count`, plus the `PREREGISTRATION.md` / `perm-record.md` digests.
`src/tools/chime_docs_gen.py` renders both pages from those receipts, each numeral carrying a
`<!--fact:-->` digest.

### Durable findings
1. **Fresh-generation parity is blind to a generator that writes unrenderable bytes.** The first
   release passed `chime_docs_gen.py --check` (generator output == committed page) while Pages served
   10 glued tables as raw pipes: parity grades the generator against itself. Measured on the live
   site before the fix - plain 3 `<table>` / 124 raw pipes, engineering 3 `<table>` / 392 raw pipes;
   after - 3 / 0 and 10 / 0. A docs release therefore needs a check on the committed or served page,
   not only on emit. [A]
2. **The kramdown table-boundary law was already on record** (`notes/2026-12-20_kramdown-table-boundary-law.md`,
   scaffold `@c5144ba`): one blank line before the header row *and* after the last row, fenced code
   left alone. The CHIME track re-broke it because a new generator wrote its own half-law (no trailing
   separator, no fence exclusion); `18e66ea` replaces that helper with a faithful `norm_tables()` and
   the page bytes are unchanged (23,203 B across both), proving the committed pages were already canonical.
3. **The same rule caught an older fault outside this session's scope**: the hand-written Milky Way
   engineering page had 5 glued sites and published 137 raw pipes; separators inserted, now 10
   `<table>` with the 18 remaining pipes all inside `<code>` spans (`|sin l|` notation).
4. **A row classifier must tolerate a pinned-fact comment** (`<!--fact:key-->| col |`): without it
   `spherex-ice.md:77` reads as a fault, which is the scanner trap the 2026-12-20 note already records.

### Verification at closeout
* `bash harness/docs_gate.sh` rc=0, 331 checks / 331 pass / 0 fail (330 before the new arm row),
  0 `<img>` tags, 0 machine-local path or username leaks, `bundle_docs.py --check` current.
* New gate coverage: positive rows `chime_vendor.py --check / --facts / --site` and
  `chime_docs_gen.py --check`; sabotage arm `--mutant-table-glue-chime` exits rc=1 on the exact token
  `TABLE-GLUE` with a green committed-docs control, 3/3, registered in usage, case dispatch, runner
  loop and tail allow-list.
* Two-sided live control: both tracks serve 200, `<table>` counts 3 and 10, stripped-text raw-pipe
  count 0, and the receipt-derived numeral `0.7177` plus the `de0506f` shared-tau fix render on both.
* Commits: `466f47b` (vendor + pages) -> `f5c44f4` (separators, checker, arm) -> `18e66ea` (adopt the
  canonical law), each pushed through the `pre-push` hook that runs this gate. Read-only sources
  `../chime-frb-cat2-repeater-audit` and `../htru2-pulsar-governance-audit` were clean at closeout.


## Closeout 2026-12-27: TESS TOI x Gaia DR4 dual-outcome audit - dual-track publication
**Status:** CLOSED 2026-12-27 - human-approved push; `main...origin/main` in sync at `414aefe`.

The closed M1-M5 optical audit publishes as two receipt-governed tracks -
`docs/plain-english/tess-toi-gaia-dr4-governance.md` (12,633 B) and
`docs/engineering/tess-toi-gaia-dr4-governance.md` (15,060 B) - wired into `docs/index.html`,
`README.md`, `docs/llms.txt`, the `bundle_docs.py` ORDER and `docs/llms-full.txt` (652,745 B), with two
native figures under `docs/assets/tess/` (84,504 B sha `626d49383547`; 86,039 B sha `da78e9d1f6c0`;
1140x660 px at 150 dpi, `SOURCE_DATE_EPOCH=0`, null PNG metadata). Every numeral, ratio, shortlist row,
mutant count and commit SHA is derived at generation time from the vendored packet - never typed.
`harness/vendor/tess_toi_gaia_dr4/` carries `run/receipts/{final_review_packet.json,
m3_dilution_receipt.json, m4_astrometry_receipt.json, m3_dilution_pool.csv,
m5_top_audit_pc_shortlist.csv}` plus `pin.json` (source head `031e42e` of
`../tess-toi-gaia-dr4-audit`), `fig_points.csv` and `fig_manifest.json`.

New tools: `src/tools/tess_vendor.py` (`--sync-vendor / --verify / --facts / --site / --leaks`),
`src/tools/tess_plots_gen.py` (`--write / --check`, re-rendering both figures and grading served digests,
pixel dimensions and the points pin), `src/tools/tess_docs_gen.py` (`--write / --check`). Gate coverage:
`--mutant-table-glue-tess` (refuses `TABLE-GLUE-TESS`) and `--mutant-figure-digest-tess` (refuses
`FIGURE-DIGEST`), each with a green control, registered in usage, case dispatch, runner loop and the
tail allow-list.

### Durable findings
1. **The kramdown table-boundary law re-proved on a third figure family.** Fresh-generation parity was
   green while the Pages build rendered pipes as literal text - the false FAIL came from `0.0851`, which
   contains no letters, so the whole bolded cell was one unrenderable byte-run. Source bytes and
   rendered bytes are different claims; the canonical authority is
   `~/.omp/agent/notes/2026-12-20_kramdown-table-boundary-law.md`, adopted unchanged rather than
   re-derived.
2. **A mutant arm that stages a scratch tree can grade a proof out of nothing.** `mkdir -p "$TROOT/docs"`
   followed by `cp -a docs "$TROOT/docs"` copies *into* the existing leaf, producing
   `$TROOT/docs/docs`, so the sabotaged manifest was never the bytes under test - yet the arm still
   exited 1, because its untouched-tree control passed. Create only the parent (`mkdir -p
   "$TROOT/harness"`) and let `cp -a` make the leaf; keep the arm's own "the perturbation landed" row as
   the tripwire that a silent no-op cannot clear.
3. **A gate row speaks in verdict strings, not exit codes.** The figure-manifest-lists row signalled only
   through `SystemExit`, so the comparator saw `want yes got ` and failed a control that had graded
   correctly. Failure is the safe direction, but a control with no output contract is unauditable.
4. **Markdown is not evaluated inside an image `alt` attribute.** Backticked identifiers in caption
   strings reached the live site as literal backticks for a screen reader to read aloud, while every
   repo-side control stayed green (byte parity, 0 raw `<img>`, 0 broken links). The embed helper now
   scrubs backticks at the single choke point that emits the embed.
5. **The gate grades repository bytes; only an HTTP fetch grades the built artifact.** The closing control
   compares served PNG byte counts against the committed SHA-256 pins, which pins *which* build served
   them rather than that some page exists; build convergence took three polls (~60 s) after the push.

### Verification at closeout
* `tess_vendor.py --verify` -> `TESS-VENDOR-OK files=5 points_sha=ec1bdcc80594 cells=21 rates=3
  shortlist=25`; `--facts` re-derives 24 packet coordinates and both drift ratios; `--site` agrees with
  the 6 `upstream_verdicts` dispositions; `--leaks` reports `LEAKS-OK files=10`.
* `tess_plots_gen.py --check` -> `PLOT-OK figures=2 dpi=150`; `tess_docs_gen.py --check` -> `DOCS-OK`
  byte-parity; `bundle_docs.py --check` -> current; `check_docs_assets.py` -> `ok (23 pages, 0
  unresolved)`.
* `bash harness/docs_gate.sh` rc=0, **364 checks / 364 pass / 0 fail** (331 before this family), with
  `TABLE-GLUE-TESS`, `TABLE-GLUE-ASKAP`, `FIGURE-DIGEST-TESS` arms refusing at rc=1 with 0 FAIL rows and
  green controls, 0 raw `<img>` tags and 0 machine-local path or username leaks.
* Two-sided live control: both tracks serve 200 with `<table>` counts 8 and 3, stripped-text raw-pipe
  count 0, alt-attribute backtick count 0, and both figures served at exactly the committed byte sizes.
* Commits: `019b81b` (vendor + figures + pages + gates) -> `414aefe` (alt-text scrub), each pushed
  through the `pre-push` hook that runs this gate. Read-only source
  `../tess-toi-gaia-dr4-audit` was clean at `031e42e` throughout.

## Closeout 2026-12-27: Radio->optical governance transfer synthesis, Modules 1-4 - dual-track publication

**Status:** CLOSED 2026-12-27 · the cross-domain transfer synthesis (ASKAP radio audit -> TESS optical
audit) publishes on both tracks with two deterministic figures, every headline numeral pulled
programmatically from the pinned Module 1-3 receipts, behind S4G and a 376/0 docs gate; pushed @8a555d0
and live. Modules 1-3 (S1G inventory, S2G grading/cost/FPR/matched controls, S3G
receipt-write-through guard) were committed earlier; this closeout adds Module 4 (figures, pages, gate
enrollment).

### Durable findings

1. **A page must never quote its own gate's verdict numerals.** S4G re-runs `--check` over the two
   transfer pages, so any S4G numeral printed inside them makes every gate run rewrite its own inputs
   and go stale on its own success. The S4G row cells are `&mdash;` with the reason stated in the page
   prose and a pointer to `s4g_verdict.json`; the pages quote only S1G/S2G/S3G verdicts, which S4G
   never rewrites.
2. **A gate runner that writes its own verdict into the authoritative tree is mutating, not verifying.**
   Running `gates_synthesis_m3.py --quiet` for verification rewrote `s3g_verdict.json` (the guard's live
   receipt count moved `231` -> `233` after Module 4 vendored two more files), and the pages - built
   against the pinned copy - then failed 6 S4G checks. Verification runs of such gates take
   `--json-out` to a path outside `harness/vendor/`; the drifted receipt was restored from HEAD.
3. **A crash inside a sabotage arm looks exactly like a silent non-refusal.** A stray
   `shutil.rmtree(snap_dir)` left in the shared arm path raised `NameError` before the arm could
   refuse, and the docs-gate rows read `want 1 got 0` - indistinguishable from a blind control. The
   paired untouched control (must grade green in the same call) is what separates "harness said no"
   from a proof.
4. `num()` backticks strings but not ints, so a table template that adds its own backticks double-ticks
   a string cell; one `bcell()` helper owns cell quoting.
5. Byte counts in prose need a unit suffix (`42,974,708 B`); float-formatted `42,974,708.000` is what
   the assets gate flags as an unexplained decimal numeral.
6. **Transfer result, all receipt-derived.** 29 hypotheses grade 3 `TRANSFERRED-UNCHANGED` /
   16 `TRANSFERRED-MODIFIED` / 8 `OPTICAL-SPECIFIC` / 2 `CONFLICT-UNRESOLVED`, with 12 downgrades and 7
   optical-label contradictions (incl. SCHEMA-DRIFT) reported rather than reconciled. The 1:1 matched
   `CP/FP` control (528 pairs on `mag` + `|b|`) collapses the dilution gap (`26.9x` -> `5.69x` at
   `21"`) while the `nss_*` binary-match gap survives intact (`34.55 pp` -> `36.17 pp`, `104.7%`
   retained): the quantitative ratio was selection bias, the binary label gap was not. `cal_test`
   `8.51%` CI `[4.94%, 14.29%]` contains the locked `9.37%` ceiling (two-proportion `p = 0.0151`), so
   the ceiling is not refuted on the calibration split. Governance LOC is `1.34x` science LOC in ASKAP
   and `1.73x` in TESS. The unexplained `0`-byte writer in the throwaway `pos`-mode clone stays an open
   `[E]` observation, unresolved, in both tracks.
7. Pages build latency, not path error: new Pages URLs return 404 for ~75 s after push; checking an
   older page at the same URL shape (200) separates build latency from a wrong path before any repair.

### Verification at closeout

* `synthesis_plots_gen.py --check` -> "2 figures match the pin and the re-render at 150 dpi":
  `transfer_taxonomy_and_matching.png` 141,200 B 1890x825
  sha256 `294a3b01e61a5475a603012e65c68dcf3b9d9fab3689de78bfe34de52826496f`;
  `governance_cost_and_drift.png` 142,718 B 1890x825
  sha256 `fc8d99992173572e03775b24a652d412884889cc68c55a86d0f4dd0f5e2b69d3`, both pinned in
  `harness/vendor/transfer_synthesis/fig_manifest.json` (`Agg`, 150 dpi, `SOURCE_DATE_EPOCH=0`,
  `Software`/`Creation Time` metadata stripped).
* `gates_synthesis_m4.py` (S4G) rc=0: 26 checks, 0 failed, 0 path leaks, `232` receipts verified, 4
  paired arms (`figure_digest`, `doc_parity`, `site_region`, `receipt_write_through`) each refusing at
  rc=1 with a green control, every edit applied through atomic `os.replace()` in a throwaway clone only;
  a fresh `--json-out` run reproduces the committed `s4g_verdict.json` byte-for-byte (`8902485e...`).
* `synthesis_docs_gen.py --check` -> byte parity for both pages, both site regions and `llms.txt`;
  `bundle_docs.py --check` -> current (711,810 B); `check_docs_assets.py` -> `ok (23 pages, 0
  unresolved)`; 2 markdown image embeds per page, 0 alt-text backticks, 0 raw `<img>` tags.
* `bash harness/docs_gate.sh` rc=0, **376 checks / 376 pass / 0 fail**, immutability-guard row `PASS`,
  0 machine-local path or username leaks; Module 4 enrollment is the whole-gate row plus
  `--mutant-figure-digest-synth` and `--mutant-doc-parity-synth` in the mutant sweep.
* Live control: both tracks, both PNGs and `llms-full.txt` serve 200; the live plain-English HTML
  carries 2 `assets/transfer_synthesis/*.png` references, `42,974,708 B`, the `= 0` intersection, the
  `231` protected-receipt count read from the S3G receipt, and the open `0-byte` writer observation.
* Commits: `8a555d0` (14 files, +3,270) pushed `685ccc2..8a555d0` through the `pre-push` hook, whose
  gate run read 376 pass / 0 fail. Read-only sources `../askap-racs-low2-stokesv-audit` @`60a4758` and
  `../tess-toi-gaia-dr4-audit` @`031e42e` stayed clean (0 modified) throughout.

## 2026-12-28 ASKAP RACS multi-band Stokes-V audit, Module 5: figures + dual-track pages + M5G

**Status:** CLOSED 2026-12-28 · human-approved push; `main...origin/main` in sync at `f6e7b82`
(site rows) with the perm-record closeout as the only later local commit; source repo
`../askap-racs-multiband-stokesv-audit` is LOCAL-ONLY (0 remotes) at `c69c893`, so its
Module 1-4 receipts are vendored, never linked.

* Published: 2 deterministic 150-dpi 1890x825 figures (`SOURCE_DATE_EPOCH=0`, digests pinned
  in `m5_fig_manifest.json`), dual-track pages built wholly from 6 vendored receipts + csv,
  M5G `pages-deterministic-bytes`/`figure-bytes-and-geometry-pinned`/`zero-path-leaks` etc.,
  `docs_gate.sh` 379 pass / 0 fail; live probes grade the PUBLISHED surface (both tracks,
  both PNGs, `llms-full.txt` serve 200; engineering carries 6 `<table>` and 0 raw table
  pipes, the 10 surviving `|` glyphs all math notation; plain-English 0 pipes).
* Durable law - determinism is not rendering-integrity: the first push shipped an unresolved
  `{GATE.rows}` placeholder inside the gate ledger, and `--check` byte-identity, numeral
  parity and the independent pagecheck ALL passed it, because the defect is regenerated
  byte-identically every run. Root cause: `render()` fills only `{{KEY}}` and the
  single-brace normalize prepass matches `[A-Z][A-Z0-9._]*`, so a key containing lowercase
  (`GATE.rows`) silently escaped substitution. Fix `GATEROWS` + new M5G check
  `pages-fully-rendered` positively asserting (a) zero unresolved `{token}` placeholders on
  either page and (b) every markdown table blank-line separated with a data row after its
  separator - the kramdown law's second half: header+separator with NO body row is not a
  table, it degrades to a paragraph and smart typography eats `---` into em-dashes, visible
  only on the published surface.
* Durable law - commit the whole sync write-set: regenerating a page rebuilds
  `llms-full.txt` too; a page-only commit fails the sync row `sync output reaches HEAD
  whole` (observed rc=1, fixed by amend), same class as the pointing-scrub row lesson.
* Frozen sources stayed clean throughout: `../askap-racs-low2-stokesv-audit` @`60a4758`
  (0 dirty, M5G `frozen-baseline-untouched`). Pushes ran through the `pre-push` hook
  (379 pass / 0 fail at `f6e7b82`).

## 2026-12-28 ASKAP x Gaia DR4 120 ly Earth-reference feasibility audit, Module 0p: published calibrated limits, Track C refused

**Status:** CLOSED 2026-12-28 · human-approved push; `main...origin/main` in sync at `f4c7047`
(both tracks + both PNGs + `llms.txt` serve 200). Source repo
`../askap-gaia-dr4-120ly-anomaly-audit` is LOCAL-ONLY (0 remotes) at `5a02d45`, so its Module 0
receipts are vendored, never linked; frozen `../askap-racs-multiband-stokesv-audit` @`c69c893`
stayed 0 dirty (M0PG `frozen-baseline-untouched`).

* Published a calibrated NEGATIVE limit: 2 deterministic 150-dpi 1890x825 figures
  (`SOURCE_DATE_EPOCH=1766633540`, digests in `m0p_fig_manifest.json`), dual-track pages built
  wholly from 3 vendored receipts (zero hand-typed numerals, headline table parity 36/36 cells),
  `M0PG` 27 checks / 0 fail, `docs_gate.sh` 385 pass / 0 fail (379 -> 385), re-run by the
  `pre-push` hook at `f4c7047`.
* Durable law - a null is publishable when the instrument cannot constrain: `STOP_PUBLISH_LIMITS`
  with no Track C is correct, because a null continuum cross-match cannot constrain Earth-equivalent
  leakage below the 1.2 mJy floor - every below-floor row stays `UNCONSTRAINED_BELOW_THRESHOLD` and a
  non-detection buys zero population leverage. The honest artifact is then the INVERSION
  (required EIRP 5.60e+16 W at 120 ly for 288 MHz duty 1; 3.73e+17 W for 20 MHz duty 0.15) plus the
  measured shortfall (aggregate 2.44 / 3.07 / 3.60 decades below floor at 10 / 65 / 120 ly, ratios
  277.7 / 11,731 / 39,982) - not a survey that cannot answer the question asked.
* Durable law - band overlap is a (class x epoch) predicate, never a class constant: the same class
  is out of band in 1950 and in band in 2000 (AVIATION False/True/True, BROADCAST_TV_FM
  True/True/False), so a single-epoch or any-era hull verdict mislabels it. Two exclusions are
  different kinds and must be reported separately: `never_in_band_any_era` (DEEP_SPACE_NETWORK,
  PLANETARY_RADAR - permanent) versus an epoch-hull that SPANS 744-1032 MHz with no active subband
  inside (AVIATION/1950 = `HULL_STRADDLE`, refused, not `IN_BAND`). Corollary tool law: a figure or
  gate must read the predicate the model published
  (`class_summary[*].epoch_band[epoch].in_band_subband_count`), never recompute it from diluted flux
  output - the first flux-vs-floor figure recomputed `288/bandwidth_mhz > 1` from the post-dilution
  rows (288/288 = 1) and drew 0 classes; a chart silently plotting fewer series than the receipt has
  is invisible to byte-determinism checks, so `m0p_figures.py` now pins class/epoch/bracket counts
  against the receipt and fails otherwise.
* Durable law - an external gate that validates `harness/vendor/` must be unable to write there:
  enroll it with `--json-out "$TMP/<verdict>.json"` plus a before/after digest pair over the vendor
  dir (immutability guard row). The cross-repo pin is directional: `PINNED_SCAFFOLD_HEAD` names the
  scaffold commit carrying its OWN publication, so the order is scaffold-publish -> re-pin source ->
  run gate -> amend source. A later HEAD-moving fix re-breaks that pin: the fix is another
  re-pin cycle, never an amend of the published commit.
* Durable law - a site-wiring check greps the SERVED href form: index/`llms.txt` wire
  `.../<page>.html`, so matching the `.md` source name fails a correct page (observed 1/380 FAIL).
  The graded artifact is the published HTML: final proof is HTTP 200 with PNG `size_download` equal
  to the committed bytes (193,066 / 112,021) and the headline numerals present in the served text.
* Sync write-set law recurred: regenerating pages rebuilds `llms.txt` + `llms-full.txt` too, and an
  untracked vendor dir fails `sync output reaches HEAD whole` (observed rc=1 at 379/1, fixed by
  committing the whole set before the gate row can pass).
