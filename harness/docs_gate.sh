#!/usr/bin/env bash
# spine-gate: --gate
# docs_gate.sh - the generated pages and the llms-full.txt bundle can never rot.
#
# Why: docs/cfs-gate4.md, docs/chemgym-v2.md and docs/omp-governance.md are the
# build artifact of src/tools/make_docs_pages.py over receipts snapshots, docs/cfs-g6.md
# is the build artifact of src/tools/g6_docs_gen.py over harness/vendor/guppi_gate6/run,
# index.html /
# projects.md /
# llms.txt carry regions that same generator rewrites, and docs/llms-full.txt is the
# build artifact of src/tools/bundle_docs.py over the pages. Every link rots silently:
# a numeral hand-edited into a generated page, a campaign re-run whose numbers never
# reached the page, a bundle still carrying an older body than the page it claims to
# contain. So this gate rebuilds into a scratch copy and refuses ANY difference -
# regenerating in place would overwrite the rot and certify nothing.
#
# Self-containment: the receipts documents and the stale-pre-patch manifest the
# generator reads are vendored under harness/vendor/ (hashes pinned in
# harness/vendor/SHA256SUMS, harness/vendor/chemgym-v2/SHA256SUMS and
# harness/vendor/guppi_gate5/SHA256SUMS and harness/vendor/guppi_gate6/SHA256SUMS), so the
# gate
# runs with no ~/tmp or ~/Projects at all. When a live campaign repo IS on disk the
# gate additionally asserts byte parity with it and proves it wrote nothing there -
# guppi_gate4, guppi_gate5, guppi_gate6 and chemgym-v2 are read-only to this gate,
# always.
#
# Arms (causal exit contract, same as the guppi gates)
#   positive / --gate (rc=0)  : every check below passes and every mutant arm exits 1.
#   --mutant-stale-numeral (rc=1): perturb a generated numeral in each generated
#       campaign page in a scratch copy; the
#       arm exits 1 only if the perturbation landed AND fresh-generation parity
#       rejects it AND the reference regeneration itself matches the committed page
#       (so the rejection is attributable to the perturbation, not to a broken
#       reference). A blind control exits 0, which the positive arm reads as failure.
#   --mutant-stale-bundle (rc=1) : append a line to theory.md - a bundled page the
#       generator never writes, so only the bundle check can see it - and require
#       bundle_docs.py --check to reject it with STALE.
#   --mutant-missing-asset (rc=1): delete an image a page references - no generator
#       writes or reads image bytes, so no parity check above can see it - and require
#       the asset check to reject it.
#   --mutant-dead-page-href (rc=1): regress one page href in a copy from the published
#       .html form back to its markdown source - a link that resolves on disk and 404s for
#       the reader, so parity and the bundle check above both pass it - and require the
#       link check to reject it by name.
#   --mutant-missing-index-entry (rc=1): delete llms.txt's line for one published page in a
#       copy. The index is graded two-sided, so the hole is a page the agent index never
#       mentions rather than a target that fails to exist; require the index check to name
#       the missing page and to still accept the committed index.
#   --mutant-stale-radio (rc=1): perturb a numeral inside the generated band-atlas region of
#       the hand-written radio page and require radio_docs_check.py --check to reject it with
#       STALE while it still accepts the committed page (the derived region is the only part
#       of that page a machine can grade; prose is explicitly out of scope).
#   --mutant-stale-live (rc=1)  : grade a perturbed copy of the radio page AS the served page
#       (radio_docs_check.py --verify-live --live-file) and require LIVE-DRIFT while it still
#       accepts the committed page. A receipt on disk is not a published fact: the source blob
#       can lag HEAD and the built page can lag the source, and no offline check sees either.
#   --mutant-live-render (rc=1) : serve the committed page's derived numerals as a markdown pipe
#       paragraph instead of the generated <table> - the form the page actually shipped in - and
#       require --verify-live to report LIVE-DRIFT on "no table rows", while the real render of
#       the same page is accepted. Every numeral is present in that served page and every
#       offline check is green: only the render tells the two apart.
#   --mutant-glued-marker (rc=1) : delete a blank line around the BEGIN/END GENERATED markers, so
#       the bytes between the markers stay identical and every numeral check stays green, and
#       require --check to refuse the spacing: the block is raw HTML, and raw HTML glued to a
#       marker or a prose line is not promised its own block. That is the defect this leg was
#       written for.
#   The gate refetches the live page (row 7f): radio_docs_check.py --verify-live fetches the
#   published ref, HEAD's source blob at that ref, the rendered band-atlas table rows and both
#   served figure digests, and a DRIFT fails the gate. rc=3 means "not graded" (no network, or
#   the published ref is not HEAD yet): that prints INFO and is never a FAIL, so the gate stays
#   runnable offline and a push still in flight is not called drift.
#   --sync-radio                : refresh harness/vendor/radio_guppi/ (receipts + figures)
#       from the live campaign repo, splice the re-derived table into the page, re-pin
#       SHA256SUMS and SHA256SUMS.assets. The only arm that writes docs/radio-guppi.md.
#   --mutant-stale-rrat (rc=1)  : perturb a numeral inside the RRAT pilot page's generated region
#       and require rrat_docs_gen --check to refuse it, with the committed page still accepted.
#   --mutant-stale-rrat-region / --mutant-stale-rrat-llms (rc=1) : the same rot class on the other
#       two derived artifacts -- the docs/projects.md region and the docs/llms.txt index line. All
#       three come off one receipt set, so all three must rot loudly.
#   --mutant-vendor-drift-rrat (rc=1) : change one vendored receipt byte in a copy and require
#       --verify-vendor to refuse the snapshot before it reads a single value from it.
#   --mutant-pin-stale-rrat (rc=1) : rewrite the vendored pin, sums re-pinned inside the copy so
#       only a pin guard can fire, and require --verify-vendor to refuse a run-tree digest the
#       snapshot contradicts, and --live-rrat to refuse a commit the campaign no longer heads.
#   --mutant-fact-drift-rrat (rc=1) : change one rendered data-fact value in a copy of the page and
#       require --live-file to name that fact id (FACT-DRIFT).
#   --sync-rrat                 : refresh harness/vendor/rrat_pilot/ (sealed receipts, the closure
#       ledger, the shipped generator, pin.json) from the live campaigns, re-pin SHA256SUMS and
#       re-splice the three derived artifacts. The only arm that writes them.
#   --mutant-stale-mdwarf (rc=1) : perturb a numeral inside the UV Ceti pilot page and require
#       mdwarf_docs_gen --check to refuse it, with the committed page still accepted.
#   --mutant-stale-mdwarf-region / --mutant-stale-mdwarf-llms (rc=1) : the same rot class on the
#       other two artifacts derived from that one receipt set -- the docs/projects.md region and the
#       docs/llms.txt index line. All three come off the same receipt, so all three must rot loudly.
#   --mutant-vendor-drift-mdwarf (rc=1) : change one vendored receipt byte in a copy and require
#       --verify-vendor to refuse the snapshot on its pinned digest before it reads a value from it.
#   --mutant-pin-stale-mdwarf (rc=1) : rewrite the vendored pin in a copy and require --verify-vendor
#       to refuse a snapshot digest the pin contradicts, then a scaffold commit this repository does
#       not hold.
#   --mutant-fact-drift-mdwarf (rc=1) : change one rendered data-fact value in a copy of the page and
#       require --live-file to name that fact id (FACT-DRIFT).
#   --mutant-blind-mdwarf-page (rc=1) : strip the data-fact attributes from a copy of the page, so
#       every numeral stays byte-identical but nothing says which of them the receipts own, and
#       require --live-file to refuse a page whose fact rows it cannot enumerate.
#   --mutant-stripped-mdwarf-marker (rc=1) : delete the BEGIN/END marker pair around the projects.md
#       region, leaving its numerals intact, and require --check to refuse a region it can no longer
#       locate.
#   --sync-mdwarf               : refresh harness/vendor/mdwarf_flares/ (sealed pilot receipt, the
#       harness log, the analysis scripts, pin.json) from the live campaign, re-pin SHA256SUMS and
#       re-splice the three derived artifacts. The only arm that writes them.
#   --mutant-*-scint (rc=1) : docs/radio-scint.md, its projects.md region, its llms.txt line and
#       its three real-data figures all re-derive from harness/vendor/scint_arcs_pilot/ (sealed
#       scintillation pilot receipt, per-epoch Leg 1/Leg 2 receipts, harness and preflight-gate
#       logs, sealed scripts, figure digests, pin.json). stale-scint bumps a published fact
#       numeral; fact-drift-scint re-pins a table fact; blind-scint-page strips the fact spans;
#       stale-scint-region and stale-scint-llms drift the derived artifacts; stripped-scint-marker
#       deletes the region markers; vendor-drift-scint flips a vendored receipt byte;
#       pin-stale-scint rewrites the pin tree digest; figure-digest-scint rewrites a pinned figure
#       digest. Each requires the matching refusal, and each keeps its untouched control green.
#   --sync-scint              : refresh harness/vendor/scint_arcs_pilot/ from the live pilot and
#       its log dir, re-pin SHA256SUMS and re-splice the three derived artifacts. Writes only
#       with a live campaign present.
#   --mutant-*-euclid (rc=1) : docs/euclid-lenses.md, its projects.md region and its llms.txt line
#       all re-derive from harness/vendor/euclid_lenses_pilot/ (sealed Euclid pilot receipt, budget
#       ledger, L2-15 artifact receipt, gate/harness/mutant logs, sealed scripts, pin.json).
#       stale-euclid bumps a published fact numeral; fact-drift-euclid re-pins a table fact;
#       blind-euclid-page strips the fact spans; stale-euclid-region and stale-euclid-llms drift
#       the derived artifacts; stripped-euclid-marker deletes the region markers;
#       vendor-drift-euclid flips a vendored receipt numeral; pin-stale-euclid rewrites the pin
#       tree digest; figure-digest-euclid rewrites a pinned figure digest while SHA256SUMS stay
#       true; array-byte-euclid flips one byte inside a sealed .npy under an intact checksum.
#       Each requires the matching refusal, and each keeps its untouched control green.
#   --sync-htru2              : refresh harness/vendor/htru2/ from the local-only HTRU2 audit repo
#       (HTRU2_SRC), re-derive both served pages and rebuild llms-full.txt. Writes only with a live
#       audit repo present; the audit repo has 0 git remotes, so this snapshot is the only link from
#       a published numeral to the bytes that earned it.
#   --mutant-*-htru2 (rc=1)   : both HTRU2 pulsar pages, the index card, the README row and the
#       llms.txt entry re-derive from harness/vendor/htru2/ (Module 1, 2 and 4 receipts, frozen
#       pre-registration, 44 pinned preflight digests, the float64 score streams the false-alarm
#       lock is recomputed from, six planted-sabotage receipts and the pin naming the audit HEAD).
#       scores-cross-htru2 edits one vendored split-definition byte the duplicate audit contradicts;
#       manifest-cross-htru2 rewrites the audit verdict under an intact pin; fact-drift-htru2 moves a
#       published recall on both occurrences; prereg-stale-htru2 appends governance text after the
#       pinned pre-registration, so the manifest fields stop re-deriving; mutant-cross-htru2 lowers
#       the declared collapse cap under the shuffled draws; leak-cross-htru2 makes the injected arm
#       claim the pinned csv digest, which cancels the out-of-band file the leak needs;
#       site-drift-htru2 moves the headline numeral the index card quotes. Every arm is graded on its exact failure token plus
#       its untouched green control row, and every MODE is registered in the tail allow-list, so a
#       caught fault exits 1 instead of silently exiting 0.
#   --sync-vf                 : refresh harness/vendor/omp_vf_eval/ from the local study directories
#                               (absent by default, so CI never touches them; override VF_EVAL01_SRC /
#                               VF_EVAL02_SRC). Re-derives the manifest, rebuilds both generated pages,
#                               re-bundles docs and re-checks the site surface. Commit the write-set.
#   --sync-euclid             : refresh harness/vendor/euclid_lenses_pilot/ from the live pilot
#       and its log dir, re-pin SHA256SUMS and re-splice the three derived artifacts. Writes only
#       with a live campaign present.
# The CHIME/FRB Catalog 2 arms bind the vendored hidden-repeater audit
# (harness/vendor/chime_frb_cat2, source HEAD f3e2af7) to both CHIME pages and the three site
# files. --sync-chime re-vendors from the local-only audit repo, re-splices both pages, rebuilds
# docs/llms-full.txt and re-verifies the seam metrics, both FPR sweeps, the review packet, the
# paired McNemar marginals and the shared-tau bug record; it never commits.
#   --sync-chime                         : re-vendor, re-splice and re-verify CHIME/FRB
#   --mutant-scores-data-cross-chime (rc=1): the vendored module 2 bake-off recall contradicts the
#                                       module 4 sweep operating point it must match (OP-DRIFT)
#   --mutant-marginal-cross-chime (rc=1): a vendored row-level McNemar marginal contradicts the
#                                       operating-point test_tp_count it must equal (MARGINAL-CROSS)
#   --mutant-fact-drift-chime (rc=1)    : a CHIME page quotes a numeral the receipts do not yield
#   --mutant-prereg-stale-chime (rc=1)  : the vendored rulebook drifted from its sealed digest
#   --mutant-figure-digest-askap (rc=1): a served ASKAP figure pin was rewritten while
#                                        the PNG bytes and receipts stayed untouched, so
#                                        nothing vouches for the pixels the page shows
#   --mutant-table-glue-askap (rc=1)   : a published ASKAP table lost the blank line that opens
#                                        its block, so the Pages build renders raw pipes
#   --mutant-table-glue-tess (rc=1)    : a published TESS table lost that same blank line, so the
#                                        Pages build renders raw pipes on the optical pair
#   --mutant-figure-digest-tess (rc=1) : a served TESS figure pin was rewritten while the PNG
#   --mutant-figure-digest-synth (rc=1) : a digit of a served transfer figure digest was
#       replaced through os.replace() inside a clone; synthesis_plots_gen.py must refuse it and
#       the untouched twin clone must still grade green.
#   --mutant-doc-parity-synth (rc=1)    : one numeral of the served plain-English transfer page
#       was edited; synthesis_docs_gen.py must refuse the page and the twin copy must stay green.
#                                        bytes and the receipts stayed untouched, so nothing
#                                        vouches for the pixels the optical pages show
#   --mutant-table-glue-chime (rc=1)   : a published CHIME table lost the blank line that opens
#                                        its block, so the Pages build renders raw pipes
#   --mutant-site-drift-chime (rc=1)    : index.html, README.md or docs/llms.txt quotes a CHIME
#                                       numeral the vendored receipts do not support
# #   --mutant-*-spherex (rc=1) : docs/spherex-ice.md, its projects.md region, its llms.txt line,
#       its three real-data figures and its five sealed derivation arrays all re-derive from
#       harness/vendor/spherex_ice_pilot/ (sealed SPHEREx ice pilot receipt, budget ledger,
#       detector/null/injection verdicts, preflight-gate and harness logs, sealed scripts, figure
#       and array digests, pin.json). stale-spherex bumps a published fact numeral;
#       fact-drift-spherex re-pins a table fact; blind-spherex-page strips the fact spans;
#       stale-spherex-region and stale-spherex-llms drift the derived artifacts;
#       stripped-spherex-marker deletes the region markers; vendor-drift-spherex flips a vendored
#       null-gate numeral; pin-stale-spherex rewrites the pin tree digest;
#       figure-digest-spherex rewrites a pinned figure digest while SHA256SUMS stay true;
#       array-byte-spherex flips one byte inside a sealed derivation array under an intact
#       SHA256SUMS line; unembedded-spherex-figure strips a served figure's embed from the page
#       template while the PNG stays shipped, the form the page would ship with a dead panel.
#       Each requires the matching refusal, and each keeps its untouched control green.
#   --sync-spherex            : refresh harness/vendor/spherex_ice_pilot/ from the live pilot
#       and its log dir, re-pin SHA256SUMS and re-splice the three derived artifacts. Writes only
#       with a live campaign present.
#   --sync-milkyway             : refresh harness/vendor/milkyway_21cm/ and the three served 21 cm
#                                 figures from the live audit repo ($MILKYWAY_SRC); that repo is
#                                 local-only (no git remote), so the vendored snapshot is the copy
#                                 this site can grade at all
#   --mutant-figure-byte-milkyway (rc=1) : a served 21 cm PNG off its pinned bytes
#   --mutant-figure-data-milkyway (rc=1) : the figure manifest pinned to different rotation bytes
#   --mutant-pin-stale-milkyway   (rc=1) : a vendored 21 cm receipt off its pinned digest
#   --mutant-fact-drift-milkyway  (rc=1) : a quoted 21 cm rotation numeral the receipt no longer yields
#   --mutant-g4-cross-milkyway    (rc=1) : a manifest G4 binding G4 itself denies
#   --sync-galaxy : refresh harness/vendor/galaxy_gradcam/ and the three served Grad-CAM
# figures from the live audit repo ($GALAXY_SRC); that repo is local-only
# (no git remote), so the vendored snapshot is the copy this site can grade at all
#   --mutant-figure-byte-galaxy (rc=1) : a served Grad-CAM PNG off its pinned bytes
#   --mutant-figure-data-galaxy (rc=1) : the figure manifest pinned to different eval receipt bytes
#   --mutant-pin-stale-galaxy   (rc=1) : a vendored vision receipt off its pinned digest
#   --mutant-fact-drift-galaxy  (rc=1) : a quoted vision numeral the receipt no longer yields
#   --mutant-g4-cross-galaxy    (rc=1) : a manifest G4 binding G4 itself denies
#   --sync-seti-far : refresh harness/vendor/seti_far/ and the three served SETI broadband
# figures from the live audit repo ($SETI_FAR_SRC); that repo is local-only
# (no git remote), so the vendored snapshot is the copy this site can grade at all
#   --mutant-figure-byte-seti-far (rc=1) : a served SETI broadband PNG off its pinned bytes
#   --mutant-figure-data-seti-far (rc=1) : the figure manifest pinned to different bake-off receipt bytes
#   --mutant-pin-stale-seti-far   (rc=1) : a vendored FAR receipt off its pinned digest
#   --mutant-fact-drift-a1        (rc=1) : an A1-PREFLIGHT page numeral re-pinned to a value the
#                                          vendored receipts no longer yield (regeneration mismatch)
#   --mutant-fact-drift-seti-far  (rc=1) : a quoted FAR numeral the receipt no longer yields
#   --mutant-g4-cross-seti-far    (rc=1) : a manifest G4 binding G4 itself denies
#   --mutant-partial-sync (rc=1) : in a throwaway clone, commit only the vendored half of a
#       simulated sync and leave the re-spliced docs half dirty, and require the clean-worktree row
#       to refuse the half-commit while accepting the same sync committed whole.
#   --sync-vendor               : refresh the vendored snapshot from the live campaign
#       repos and re-pin each SHA256SUMS file. The only arm that writes under harness/, and the
#       legitimate repair path when the campaign re-runs.
# F9: the final line always carries "checks: N" on every arm.
# Authoritative-receipt immutability is graded on every run but a --sync-* one: every vendored
# .json/.csv under harness/vendor/ is hashed BEFORE any arm perturbs a byte and re-hashed AFTER
# all of them finish, so an arm that writes through a hard link or a fixture copy fails closed
# with RECEIPT-WRITE-THROUGH (src/tools/receipt_immutability_guard.py) instead of leaving every
# later digest, pin and sums row to grade bytes nothing vouches for any more.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 2
REPO="$(pwd)"
GEN=src/tools/make_docs_pages.py
BUND=src/tools/bundle_docs.py
DOCS=docs
VEND=harness/vendor/guppi_gate4/run
SUMS=harness/vendor/SHA256SUMS
LIVE="${GUPI_LIVE_RUN:-$HOME/tmp/guppi_gate4/run}"
CGVEND=harness/vendor/chemgym-v2/run
CGSUMS=harness/vendor/chemgym-v2/SHA256SUMS
CGLIVE="${CHEMGYM_LIVE_RUN:-$HOME/Projects/chemgym-v2/run}"
G5VEND=harness/vendor/guppi_gate5/run
G5SUMS=harness/vendor/guppi_gate5/SHA256SUMS
G5LIVE="${GUPPI5_LIVE_RUN:-$HOME/Projects/guppi_gate5/run}"
G6GEN=src/tools/g6_docs_gen.py
ASSET=src/tools/check_docs_assets.py
G6VEND=harness/vendor/guppi_gate6/run
G6SUMS=harness/vendor/guppi_gate6/SHA256SUMS
G6LIVE="${GUPPI6_LIVE_RUN:-$HOME/Projects/guppi_gate6/run}"
G6FILES="g06_voyager2020_gate_receipt.json g06_voyager2020_chanmajor.json g06_voyager2020_probe.json g06_8493_chanmajor.json"
G9GEN=src/tools/g9_docs_gen.py
G9VEND=harness/vendor/guppi_gate9/run
G9SUMS=harness/vendor/guppi_gate9/SHA256SUMS
G9LIVE="${GUPPI9_LIVE_RUN:-$HOME/Projects/guppi_gate9/run/receipts}"
G9FILES="g09_closure.json g09_stage.json g09_stage_gate_negative.json g09_s4_gate.json g09_law2_gate.json g09_law2_gate_arm-only_baseline.json g09_engine_gate.json g09_waterfall.json g09_archive_probe.json REPORT.md"
# g09_stage_gate.json is deliberately NOT vendored: that sealed receipt embeds an
# absolute fixture path from the campaign host, and editing it would break the
# scientific_sha256 that g09_closure.json binds. Shipping a receipt the page never
# reads is not worth publishing a host path, so it stays out.
G9ASSET=docs/assets/g09_waterfall.png
# g9live_path <rel>: the campaign host keeps receipts under run/receipts but its
# narrative at run/REPORT.md, so resolve each vendored name against both roots.
g9live_path(){ local f="$1"; if [ -f "$G9LIVE/$f" ]; then printf '%s' "$G9LIVE/$f"; else printf '%s' "${G9LIVE%/receipts}/$f"; fi; }
# The radio leg: docs/radio-guppi.md is hand-written prose, so no generator above can see its
# numbers rot. The four-band atlas table and its two figures ARE machine-derived, over the
# receipts vendored under harness/vendor/radio_guppi/, so src/tools/radio_docs_check.py
# re-derives that block and refuses a byte difference; the prose is declared out of scope.
RGCHK=src/tools/radio_docs_check.py
RGVEND=harness/vendor/radio_guppi
RGSUMS=$RGVEND/SHA256SUMS
RGASSETS=$RGVEND/SHA256SUMS.assets
RGLIVE="${GUPI_RADIO_LIVE:-$HOME/Projects/guppi_probe}"
RGFIGS="gbt_multiband_rfi_atlas.png gbt_multiband_radiometer_efficiency.png"
# rrat_pilot (the single-pulse verification campaign) publishes docs/radio-rrat.md, its
# docs/projects.md region and its docs/llms.txt index line. src/tools/rrat_docs_gen.py re-derives
# all three from ONE vendored snapshot of the campaign, so the snapshot's completeness, the pin
# naming the campaign HEAD, and each derived artifact are graded here.
RRGEN=src/tools/rrat_docs_gen.py
RRVEND=harness/vendor/rrat_pilot
RRSUMS=$RRVEND/SHA256SUMS
RRlive="${RRAT_PILOT_LIVE:-$HOME/tmp/rrat_pilot}"
RRFT="${FT_FACTS_LIVE:-$HOME/Projects/omp-failure-taxonomy/run/evidence/ft_page_facts.json}"
RRMD="${MDWARF_RUN_LIVE:-$HOME/tmp/mdwarf_flares/run/mdwarf-pilot-2026-12-17}"

# mdwarf_flares (the UV Ceti / GJ 65B burst pilot) publishes docs/radio-mdwarf.md, its
# docs/projects.md region and its docs/llms.txt index line off ONE vendored snapshot of the sealed
# pilot receipt. The campaign tree is not version-controlled, so the snapshot's own digest pin is
# the only link between a published numeral and the bytes that earned it; every arm below grades
# that link rather than trusting the page.
MDGEN=src/tools/mdwarf_docs_gen.py
MDVEND=harness/vendor/mdwarf_flares
MDSUMS=$MDVEND/SHA256SUMS
MDLIVE="${MDWARF_LIVE:-$HOME/tmp/mdwarf_flares}"
# MDFILES: the live files this run must leave byte-identical -- the sealed receipt, the harness
# log that proves it was graded, and the three scripts that produced both. The campaign tree also
# holds a 94 MB cached array no published numeral depends on, so it is not hashed every gate run;
# src/tools/mdwarf_docs_gen.py --verify-vendor grades it and these five files against the snapshot.
MDFILES="run/mdwarf-pilot-2026-12-17/mdwarf_pilot_receipt.json logs/mdwarf_harness.log
 scripts/mdwarf_common.py scripts/mdwarf_phase34.py scripts/mdwarf_harness.py"
SGEN=src/tools/scint_docs_gen.py
SVEND=harness/vendor/scint_arcs_pilot
SLIVE="${SCINT_LIVE:-$HOME/tmp/scint_arcs_pilot}"
SLOGS="${SCINT_LOG_DIR:-/tmp/scint_legs}"
EGEN=src/tools/euclid_docs_gen.py
EVEND=harness/vendor/euclid_lenses_pilot
ELIVE="${EUCLID_LIVE:-$HOME/tmp/euclid_lenses_pilot}"
ELOGS="${EUCLID_LOG_DIR:-/tmp/euclid_logs}"
# scihost / euchost: does the live campaign peer that the scint / euclid vendor-parity
# controls compare the snapshot against still exist? The campaign log dirs live in /tmp and
# are not version-controlled, so on a box that has since lost one that claim is not
# gradable. Rows then report themselves ungraded, the way the live rows below already do,
# rather than certifying a proof out of a host that is gone.
scihost(){ [ -d "$SLIVE/run/scint-pilot-2026-12-18" ] && [ -d "$SLOGS" ]; }
euchost(){ [ -d "$ELIVE/run/euclid-pilot-2026-12-18" ] && [ -d "$ELOGS" ]; }
# SPHEREx interstellar-ice pilot: one vendored snapshot (sealed receipt + budget ledger +
# detector/null/injection verdicts + logs + scripts + figures + sealed arrays) is the only source
# this gate reads; the live campaign tree is read-only and consulted for byte parity only.
SPGEN=src/tools/spherex_docs_gen.py
SIXV=src/tools/six_pilot_vendor.py
SPFIG=src/tools/build_pilot_figures.py
SPDOC=src/tools/build_six_pilot_docs.py
VSCRUB=src/tools/vendor_scrub.py
PDFCHK=src/tools/printed_form_check.py
# Phase 2 exo-IPM open-data audit: one vendored pair of GUPPI matched-filter receipts is the
# only source for the served figure, and the served pages quote the number it draws.
EXOFIG=src/tools/make_exoipm_figure.py
EXOVEND=harness/vendor/exoipm_phase2
EXOFIGREL=assets/pilots/fig_exoipm_gain_vs_r.png
# Milky Way 21 cm rotation-curve audit: three figures served out of a LOCAL-ONLY audit repo (no git
# remote, so no public repository URL exists for it). The vendored receipts are the only source this
# gate reads for the rotation numerals, so a page cannot keep a number its own receipt stopped
# yielding.
MWVEND=harness/vendor/milkyway_21cm
MWTOL=src/tools/milkyway_21cm_vendor.py
MWFIG1=assets/pilots/fig1_lv_diagram.png
MWFIG2=assets/pilots/fig2_rotation_curve.png
MWFIG3=assets/pilots/fig3_physics_ablation_mutants.png
MWPAGES="engineering/milkyway-21cm-rotation-curve.md plain-english/milkyway-21cm-rotation-curve.md"
MWSRC="${MILKYWAY_SRC:-$HOME/Projects/milkyway-21cm-rotation-audit}"
# Galaxy Morphology Grad-CAM vision audit: three served figures and the vendored receipts of a
# LOCAL-ONLY audit repo (no git remote, so there is no public repository URL to link). The
# vendored snapshot is the only source this site can read for the vision numerals, so a page
# cannot keep a number its own receipt stopped yielding.
GALVEND=harness/vendor/galaxy_gradcam
GALTOL=src/tools/galaxy_gradcam_vendor.py
GALFIG1=assets/pilots/fig1_gradcam_morphology_grid.png
GALFIG2=assets/pilots/fig2_confusion_calibration.png
GALFIG3=assets/pilots/fig3_embedding_projection.png
GALPAGES="engineering/galaxy-morphology-gradcam.md plain-english/galaxy-morphology-gradcam.md"
GALSRC="${GALAXY_SRC:-$HOME/Projects/galaxy-morphology-gradcam-audit}"
# SETI Broadband / Pulse-Train FAR-locked bake-off: three served figures and the vendored receipts
# of a LOCAL-ONLY audit repo (no git remote, so there is no public repository URL to link). The
# vendored snapshot is the only source this site can read for the FAR numerals, so a page cannot
# keep a numeral its own receipt stopped yielding.
SBFVEND=harness/vendor/seti_far
SBFTOL=src/tools/seti_far_vendor.py
SBFFIG1=assets/pilots/fig1_signal_zoo_waterfalls.png
SBFFIG2=assets/pilots/fig2_far_locked_bakeoff.png
SBFFIG3=assets/pilots/fig3_averaging_cliff.png
SBFPAGES="engineering/seti-broadband-far-bakeoff.md plain-english/seti-broadband-far-bakeoff.md"
SBFSRC="${SETI_FAR_SRC:-$HOME/Projects/seti-broadband-far-audit}"
# Pointing-Aware Commensal RFI Ranking: three served figures and the vendored receipts of a
# LOCAL-ONLY audit repo (no git remote, so there is no public repository URL to link). The
# vendored snapshot is the only source this site can read for the pointing numerals, so a page
# cannot keep a numeral its own receipt stopped yielding.
CPVEND=harness/vendor/commensal_pointing
CPTOL=src/tools/commensal_pointing_vendor.py
CPFIG1=assets/pilots/fig1_pointing_slew_hits.png
CPFIG2=assets/pilots/fig2_ranker_bakeoff.png
CPFIG3=assets/pilots/fig3_radec_scramble_ablation.png
CPPAGES="engineering/commensal-pointing-rfi-ranker.md plain-english/commensal-pointing-rfi-ranker.md"
CPSRC="${COMMENSAL_POINTING_SRC:-$HOME/Projects/commensal-pointing-rfi-audit}"
# Unseen-band generalization of that ranker: the frozen TRAPPIST-1 S-band contract, executed
# byte-for-byte on Barnard's Star 7.5 GHz blc04 recordings the contract never saw. The audit repo
# is LOCAL-ONLY (no git remote), and the audit draws no figures, so these rows are graded purely
# against the vendored receipts, the pinned preflight bytes and the contract cross-binding.
CGNVEND=harness/vendor/commensal_gen
CGNTOOL=src/tools/commensal_gen_vendor.py
CGNPAGES="engineering/commensal-pointing-rfi-generalization.md plain-english/commensal-pointing-rfi-generalization.md"
CGNSRC="${COMMENSAL_GEN_SRC:-$HOME/Projects/commensal-pointing-rfi-generalization}"
# cgn_fact_ok <repo-root>: every numeral both generalization pages quote, re-derived from the
# vendored receipts rather than from the page that quotes it.
cgn_fact_ok(){ python3 "$CGNTOOL" --facts --root "$1"; }
# HTRU2 pulsar governance audit (Modules 1, 2 and 4): a frozen-rulebook pulsar search over the public
# HTRU2 table, executed in a LOCAL-ONLY repo (0 git remotes) that draws no figures. Every numeral on
# both pages is therefore graded against the vendored receipts, the pinned preflight digests and the
# float64 score streams the false-alarm lock is recomputed from - never against the page quoting it.
HTVEND=harness/vendor/htru2
HTVTOOL=src/tools/htru2_vendor.py
HTDOCGEN=src/tools/htru2_docs_gen.py
HTPAGES="engineering/htru2-pulsar-governance.md plain-english/htru2-pulsar-governance.md"
HTSRC="${HTRU2_SRC:-$HOME/Projects/htru2-pulsar-governance-audit}"
# htru2_fact_ok <repo-root>: every numeral both HTRU2 pages quote, re-derived from the vendored
# receipts rather than from the page that quotes it.
htru2_fact_ok(){ python3 "$HTVTOOL" --facts --root "$1"; }

# VectorFall promotion-gate instruments (EVAL-01 + EVAL-02). Neither study directory is a git
# repository, so the snapshot pin binds the pair of freeze-manifest digests instead of a source HEAD,
# and the study directories are local-only: absent by default, so CI never reads them.
VFVEND=harness/vendor/omp_vf_eval
VFTOOL=src/tools/omp_vf_eval_vendor.py
VFDOCGEN=src/tools/omp_vf_eval_docs_gen.py
VFPAGES="engineering/vectorfall-promotion-gate.md plain-english/vectorfall-promotion-gate.md"
VF01SRC="${VF_EVAL01_SRC:-$HOME/Projects/omp-vf-eval-01}"
VF02SRC="${VF_EVAL02_SRC:-$HOME/Projects/omp-vf-eval-02}"
vf_fact_ok(){ python3 "$VFTOOL" --facts --root "$1"; }

CVEND=harness/vendor/chime_frb_cat2
CVTOOL=src/tools/chime_vendor.py
CDOCGEN=src/tools/chime_docs_gen.py
CENG="engineering/chime-frb-cat2-repeater-governance.md"
CPLAIN="plain-english/chime-frb-cat2-repeater-governance.md"
AVTOOL=src/tools/askap_vendor.py
ADOCGEN=src/tools/askap_docs_gen.py
AENG="engineering/askap-racs-low2-stokesv-governance.md"
APLAIN="plain-english/askap-racs-low2-stokesv-governance.md"
APLOTGEN=src/tools/askap_plots_gen.py
AFIG1=assets/askap/stokesv_snr_polarization.png
AFIG2=assets/askap/wx_uma_epoch_separation.png
# TESS x Gaia DR4: the dual-outcome optical audit served from vendored receipts (green rows below).
TTOOL=src/tools/tess_vendor.py
TDOCGEN=src/tools/tess_docs_gen.py
TPLOTGEN=src/tools/tess_plots_gen.py
SDOCGEN=src/tools/synthesis_docs_gen.py
SPLOTGEN=src/tools/synthesis_plots_gen.py
SGATE=src/tools/gates_synthesis_m4.py
SPLAIN=plain-english/omp-radio-to-optical-transfer.md
SENG=engineering/omp-radio-to-optical-transfer.md
TENG="engineering/tess-toi-gaia-dr4-governance.md"
TPLAIN="plain-english/tess-toi-gaia-dr4-governance.md"
TFIG1=assets/tess/dilution_and_nss_separation.png
TFIG2=assets/tess/audit_pc_tiering_and_fpr_drift.png
TFIG3=assets/tess/all_sky_contamination_map.png
CPAGES="$CENG $CPLAIN"
CSRC="${CHIME_SRC:-$HOME/Projects/chime-frb-cat2-repeater-audit}"
MPROOT="${ASKAP_MULTIBAND_SRC:-$HOME/Projects/askap-racs-multiband-stokesv-audit}"
F1ROOT="${ASKAP_120LY_SRC:-$HOME/Projects/askap-gaia-dr4-120ly-anomaly-audit}"
F1ENG="engineering/askap-120ly-earth-feasibility.md"
F1PLAIN="plain-english/askap-120ly-earth-feasibility.md"
NBPROOT="${BL_NARROWBAND_SRC:-$HOME/Projects/bl-narrowband-120ly-feasibility-audit}"
NBPENG="engineering/bl-narrowband-120ly-feasibility.md"
NBPPLAIN="plain-english/bl-narrowband-120ly-feasibility.md"
HIPROOT="${HI21CM_SRC:-$HOME/Projects/hi21cm-dwarf-kinematics-audit}"
HIPENG="engineering/hi21cm-dwarf-kinematics-audit.md"
HIPPLAIN="plain-english/hi21cm-dwarf-kinematics-audit.md"
C2PROOT="${CHIME_CAT2_SRC:-$HOME/Projects/chime-frb-cat2-repeater-audit}"
C2PENG="engineering/chime-frb-cat2-repeater-audit.md"
C2PPLAIN="plain-english/chime-frb-cat2-repeater-audit.md"
A1ROOT="${ASKAP_STOKESV_SRC:-$HOME/Projects/askap-gaia-dr4-120ly-anomaly-audit}"
A1VTOOL=src/tools/a1p_vendor.py
A1DOCGEN=src/tools/a1p_docs_gen.py
A1ENG="engineering/askap-stokesv-a1-preflight.md"
A1PLAIN="plain-english/askap-stokesv-a1-preflight.md"
chime_fact_ok(){ python3 "$CVTOOL" --facts --root "$1"; }
SPVEND=harness/vendor/spherex_ice_pilot
SPLIVE="${SPHEREX_LIVE:-$HOME/tmp/spherex_ice_pilot}"
SPRUN=run/spherex-pilot-2026-12-19
SPLOGS="${SPHEREX_LOG_DIR:-$SPLIVE/$SPRUN}"
# rg_render_fixture <out.html>: the committed page's generated <table>, wrapped the way a built
# page wraps it. The offline stand-in for what the host serves, so the render-grading arm is
# graded inside the gate and not only by hand after a push.
rg_render_fixture(){ python3 - "$DOCS/radio-guppi.md" "$1" <<'PYF'
import pathlib, sys
page = pathlib.Path(sys.argv[1]).read_text()
i = page.index('<table>')
j = page.index('</table>') + len('</table>')
pathlib.Path(sys.argv[2]).write_text(
    '<!DOCTYPE html><html><body>' + page[i:j] + '</body></html>')
PYF
}
N=0; PASS=0; FAIL=0
FAILDESC=()
chk(){ N=$((N+1)); if [ "$2" = "$3" ]; then PASS=$((PASS+1)); printf 'PASS %s (%s)\n' "$1" "$3"; else FAIL=$((FAIL+1)); FAILDESC+=("$1"); printf 'FAIL %s: want %s got %s\n' "$1" "$3" "$2"; fi; }
yes_(){ chk "$1" "$2" yes; }

# A vendor refresh and a docs refresh that never reach the site are the same drift this gate
# exists to catch, so both maintenance paths end by saying whether the site is current. The
# published ref is resolved exactly as radio_docs_check resolves it; absence prints INFO, the
# way the live rows do elsewhere.
site_currency(){
  ref=$(git ls-remote origin refs/heads/main 2>/dev/null | awk '{print $1}')
  if [ -n "$ref" ]; then
    if [ "$ref" = "$(git rev-parse HEAD)" ]; then
      echo "    site is current at $ref"
    else
      echo "    git push origin main: HEAD $(git rev-parse --short HEAD) is not the published \
${ref:0:8} (vendor and docs are refreshed but not served)"
    fi
  else
    printf 'INFO origin has no readable published ref: site currency not reported\n'
  fi
}
rc(){ local r; "$@" >/dev/null 2>&1; r=$?; printf '%s' "$r"; }
sha(){ sha256sum "$1" 2>/dev/null | cut -d' ' -f1; }
# scrub_cp/sha_scrub: a vendored snapshot is privacy-scrubbed on its way in. A campaign
# receipt records how the operator ran the campaign, so the live tree legitimately holds
# /home/<user>/... inputs the published snapshot must not, and a plain cp copies that path
# back in on the next --sync-vendor. Both sides of a live-vs-vendored parity row go through
# the same scrub, so redaction is never mistaken for campaign drift.
scrub_cp(){ python3 "$VSCRUB" --emit "$1" > "$2"; }
sha_scrub(){ python3 "$VSCRUB" --emit "$1" 2>/dev/null | sha256sum | cut -d' ' -f1; }
yesrc(){ local r; "$@" >/dev/null 2>&1; r=$?; [ "$r" = 0 ] && printf yes || printf no; }
# Push-gate waiver profile: the only FAILs a push may ship are the waived C1-generation reds
# documented at the chime_vendor verify arm below. The set lives here alone; the pre-push hook
# runs --push-gate, so the waiver is enforceable instead of bypassed. Any other FAIL exits 1.
WAIVED_RED_1='chime_vendor verifies the vendored CHIME/FRB receipts against sums, pin and the audit digests'
WAIVED_RED_2='mutant arm --mutant-prereg-stale-chime rejects (rc=1)'
waived_ok(){ local d; for d in "$@"; do case "$d" in
  "$WAIVED_RED_1"|"$WAIVED_RED_2") : ;; *) return 1 ;; esac; done; return 0; }
parses(){ yesrc python3 -c 'import json,sys; json.load(open(sys.argv[1]))' "$1"; }
mw_fact_ok(){ python3 - "$MWVEND" "$1" <<'PYM'
import json, pathlib, sys
# Both served pages quote the measured rise, the flat-vs-Keplerian excess, the literature
# cross-check and the ingest totals; the engineering page additionally quotes the quadrant/GC
# direction anchors and the served figure bytes and IHDR geometry. Every numeral is re-derived
# from the vendored receipt bytes, never from the page.
vend, docs = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
g3 = json.loads((vend / "run/receipts/G3_physics.json").read_text(encoding="utf-8"))
g4 = json.loads((vend / "run/receipts/G4_figures.json").read_text(encoding="utf-8"))
pin = json.loads((vend / "pin.json").read_text(encoding="utf-8"))
man = json.loads((vend / "fig_manifest.json").read_text(encoding="utf-8"))
dl = json.loads((vend / "run/preflight/download_receipts.json").read_text(encoding="utf-8"))
lit, kp, sl = g3["literature_crosscheck"], g3["kepler_proof"], g3["kepler_proof"]["slopes"][0]
rc = g3["rotation_curve"]
medians = [bx["median"] for bx in rc["bins"]]
mib = f"{sum(int(r['bytes']) for r in dl['files'].values()) / 2**20:.1f}"
pins = len((vend / "run/preflight/SHA256SUMS").read_text(encoding="utf-8").strip().splitlines())
head, dsha = pin["source_head"][:7], man["data_sha256"][:16]
fig2 = g4["figures"]["fig2_rotation_curve.png"]
need = {
    "engineering/milkyway-21cm-rotation-curve.md":
        [f"{kp['anchor']['theta_km_s']:.3f}", f"{kp['outer_band']['excess_km_s']:.3f}",
         f"{kp['outer_band']['kepler_at_7.5_km_s']:.3f}", f"{kp['outer_band']['theta_km_s']:.3f}",
         f"{g3['flatness']['ratio']:.4f}", f"{sl['dlntheta_dlnr']:.4f}",
         f"{sl['kepler_gap_sigma']:.1f}",
         f"{g3['quadrant_symmetry']['max_abs_gap_km_s']:.1f} km/s",
         f"{g3['gc_anticentre_kinematics']['centre']['peak_T_K']:.3f}",
         f"{g3['gc_anticentre_kinematics']['anticentre']['peak_T_K']:.3f}",
         f"{lit['pearson_r']:.4f}", f"{lit['median_delta_window_km_s']:.3f}",
         f"{lit['median_delta_outer_km_s']:.3f}", f"{lit['theta0_pub_km_s']:.1f}",
         f"{rc['n_points']} tangent-point", f"{rc['bins_filled']}/{len(rc['bins'])} radial bins",
         f"{mib} MiB", f"{pins} pins", head, dsha,
         str(fig2["bytes"]), f"{fig2['width_px']}x{fig2['height_px']}"],
    "plain-english/milkyway-21cm-rotation-curve.md":
        [f"{min(medians):.1f}", f"{max(medians):.1f}", f"{kp['outer_band']['theta_km_s']:.1f}",
         f"{kp['outer_band']['kepler_at_7.5_km_s']:.1f}",
         f"{kp['outer_band']['excess_km_s']:.0f} km/s", f"{sl['kepler_gap_sigma']:.0f}-sigma",
         f"{sl['dlntheta_dlnr']:.2f}", f"{rc['bins_filled']}/{len(rc['bins'])}",
         f"{rc['n_points']} clean", f"{mib} MiB", f"{lit['pearson_r']:.2f}",
         f"{lit['median_delta_outer_km_s']:.0f} km/s", f"{lit['constant_shift_km_s']:.0f} km/s",
         f"{lit['hi_dispersion_expected_km_s']:.0f}-{lit['constant_shift_km_s']:.0f} km/s",
         f"{lit['theta0_pub_km_s']:.0f} km/s",
         f"{g3['quadrant_symmetry']['max_abs_gap_km_s']:.0f} km/s", head, dsha],
}
bad = []
for rel, facts in need.items():
    f = docs / rel
    if not f.is_file():
        bad.append(rel + ": missing")
        continue
    tt = f.read_text(encoding="utf-8")
    bad += [f"{rel}: {x}" for x in facts if x not in tt]
if bad:
    print("FACT-DRIFT " + "; ".join(bad[:4]))
    sys.exit(1)
print(f"FACT-OK facts={sum(len(v) for v in need.values())}")
PYM
}

# gal_fact_ok <docs-dir>: every vision numeral the Grad-CAM pages quote, re-derived from the
# vendored G2/G3/ingest receipts, pin and figure manifest. A page that keeps a number the receipt
# stopped yielding is a FACT-DRIFT finding, same contract as mw_fact_ok.
gal_fact_ok(){ python3 - "$GALVEND" "$1" <<'PYG'
import json, pathlib, sys
vend, docs = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
g2 = json.loads((vend / "run/receipts/G2_dataset_splits.json").read_text(encoding="utf-8"))
g3 = json.loads((vend / "run/receipts/G3_eval_physics.json").read_text(encoding="utf-8"))
dl = json.loads((vend / "run/preflight/download_receipts.json").read_text(encoding="utf-8"))
pin = json.loads((vend / "pin.json").read_text(encoding="utf-8"))
man = json.loads((vend / "fig_manifest.json").read_text(encoding="utf-8"))
t_, sal, ua = g3["test"], g3["saliency"], g2["checks"]["usable_accounting"]
gib = f"{dl['totals']['bytes'] / 2**30:.3f}"
pins = f"{len((vend / 'run/preflight/SHA256SUMS').read_text(encoding='utf-8').strip().splitlines())}"
need = {
    "engineering/galaxy-morphology-gradcam.md":
        [f"{t_['accuracy']:.4f}", f"{t_['macro_f1']:.4f}", f"{g3['rotation90']['agreement']:.4f}",
         f"{sal['ratio_mean']:.4f}", f"{sal['ratio_std']:.2f}", f"{sal['per_image_ratio_min']:.4f}",
         *[f"{x:.4f}" for x in sorted(t_['per_class_f1'].values(), reverse=True)],
         f"{g2['n_ingested']:,}", f"{g2['n_usable']:,}",
         f"{g2['split_sizes']['train']:,}", f"{g2['split_sizes']['val']:,}", f"{g2['split_sizes']['test']:,}",
         f"{dl['totals']['bytes']:,}", f"{gib} GiB",
         f"{ua['excluded_duplicate']} (every", f"{ua['excluded_uniform']} uniform",
         f"{pins} files pinned",
         g2["checks"]["inputs_fingerprint"]["recomputed"][:16], g3["model"]["sha256"][:16],
         pin["tree_digest"][:16], man["data_sha256"][:16]],
    "plain-english/galaxy-morphology-gradcam.md":
        [f"{t_['accuracy']:.4f}", f"{t_['macro_f1']:.4f}", f"{g3['rotation90']['agreement']:.4f}",
         f"{sal['ratio_mean']:.2f}", f"{g2['n_ingested']:,}", f"{g2['n_usable']:,}",
         f"{g2['split_sizes']['train']:,}", f"{g2['split_sizes']['val']:,}", f"{g2['split_sizes']['test']:,}",
         f"{gib} GiB", f"{ua['excluded_duplicate']} groups", f"{ua['excluded_uniform']} pictures",
         f"{pins} SHA-256 lines", g2["checks"]["inputs_fingerprint"]["recomputed"][:16]],
}
bad = []
for rel, facts in need.items():
    f = docs / rel
    if not f.is_file():
        bad.append(rel + ": missing")
        continue
    txt = f.read_text(encoding="utf-8")
    bad += [f"{rel}: {x}" for x in facts if x not in txt]
if bad:
    print("FACT-DRIFT " + "; ".join(bad[:4]))
    sys.exit(1)
print(f"FACT-OK facts={sum(len(v) for v in need.values())}")
PYG
}
# sbf_fact_ok <docs-dir>: every FAR-bake-off numeral the two served pages quote, re-derived from the
# vendored receipts. The figure and its pin can both stay honest while the prose around them drifts,
# so every quote is graded against the receipt bytes it claims to report.
sbf_fact_ok(){ python3 - "$SBFVEND" "$1" <<'PYS'
import json, pathlib, sys
vend, docs = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
R = vend / "run/receipts"
def get(rel):
    return json.loads((vend / rel).read_text(encoding="utf-8"))
g0, g1, g2 = get("run/receipts/G0_env.json"), get("run/receipts/G1_pins.json"), get("run/receipts/G2_splits.json")
g3, g4, lc = get("run/receipts/G3_bakeoff_physics.json"), get("run/receipts/G4_figures.json"), get("run/receipts/LC_leak_control.json")
m4 = get("run/receipts/M4_zero_dm_trap.json")
dl = get("run/preflight/download_receipts.json")
pin, man = get("pin.json"), get("fig_manifest.json")
cnt, hdr = g2["counts"], g2["header_meta"]
on = [h for h in hdr.values() if h["role"] == "on_source"][0]
gchk = g2["checks"]
tile = gchk["tiles_non_overlapping_by_construction"]["tile"]
cov, gg = gchk["coverage_accounting_exact"], gchk["guard_gap_in_absolute_seconds"]
blk = gg["block_duration_s"]
thr, far, rec, auc, val = g3["locked_thresholds"], g3["test_far"], g3["test_recall"], g3["test_auc"], g3["val"]
cl = g3["cliff"]
drop = g3["checks"]["cliff_short_bursts_degrade_at_16x"]["drop_1x_minus_16x"]
tone = g3["checks"]["cliff_tone_survives_time_16x"]
cell1, cell16 = cl["grid"]["1x1"], cl["grid"]["16x1"]
zc = m4["checks"]["cnn_rejects_zero_dm_rfi"]
sizes = g4["sizes"]
stds = g4["checks"]
n = json.dumps
eng = [
    f"{dl['total_local_bytes']:,}", f"{dl['budget_bytes']:,}", f"{dl['budget_used_pct']:.2f}",
    *[f"{r['bytes_streamed']:,}" for _, r in sorted(dl["files"].items())],
    f"{g1['pinned_bytes_total']:,}", f"{g1['pinned_files']} files pinned",
    f"{cnt['total_blocks']:,}", f"{cov['used_blocks']:,}", f"{cov['guard_blocks_total']}",
    f"{g2['guard_gap_blocks']} blocks", f"{blk:.6f}", f"{g2['guard_gap_blocks'] * blk:.6f}",
    f"{cnt['total_tiles']:,}", f"{cnt['tiles_per_split']['train']:,}",
    f"{cnt['tiles_per_split']['val']:,}", f"{cnt['tiles_per_split']['test']:,}",
    f"{tile['n_time']}x{tile['n_freq']}", f"{tile['tile_bandwidth_mhz']}",
    n(on["tsamp_s"]), n(on["foff_mhz"]), n(on["fch1_mhz"]), n(on["tobs_s"]),
    f"{on['nsamples']:,}", f"{on['nchans']} channels",
    f"{thr['cnn']:.6f}", f"{thr['conv']:.6f}", f"{thr['naive_zmax']:.6f}",
    f"{far['cnn']:.6f}", f"{far['conv']:.6f}", f"{far['naive_zmax']:.6f}",
    *[f"{rec[k][c]:.6f}" for k in ("cnn", "conv", "naive_zmax") for c in ("A", "B", "C")],
    f"{auc['cnn']:.6f}", f"{auc['conv']:.6f}", f"{auc['naive_zmax']:.6f}",
    f"{val['sel']:.6f}", f"{val['n_pos_per_class']:,}", n(g3["far_target_val"]), n(g3["far_test_ceiling"]),
    f"{drop['B']['cnn']:.6f}", f"{drop['C']['cnn']:.6f}",
    n(tone["tone_cnn_1x"]), n(tone["tone_cnn_16x"]), n(tone["tone_conv_1x"]), n(tone["tone_conv_16x"]),
    n(cell1["thr"]["cnn"]), n(cell1["thr"]["conv"]), n(cell16["thr"]["cnn"]), n(cell16["thr"]["conv"]),
    *[f"{w} \u00d7 {h}" for w, h in man["pixels"].values()],
    f"{zc['zero_dm_trigger_rate']:.6f}", f"{zc['ratio']:.6f}",
    *[f"{sizes[k]:,}" for k in sorted(sizes)], f"{g4['min_bytes']:,}",
    *[f"{stds['pixel_variance_' + k]['pixel_std']:.4f}"
      for k in ("fig1_signal_zoo_waterfalls", "fig2_far_locked_bakeoff", "fig3_averaging_cliff")],
    pin["tree_digest"][:16], man["data_sha256"][:16], g3["model"]["sha256"][:16],
    g1["manifest_sha256"][:16], pin["source_head"][:7],
    f"{lc['checks']['exempt_line_not_flagged']['exempt_lines']} exempt",
    g0["checks"]["gpu_model_matches"]["models"][0],
    g0["gpus"][0]["driver_version"],
    g0["checks"]["torch_cuda_build_present"]["torch_version_cuda"],
]
plain = [
    f"{dl['total_local_bytes']:,}", f"{cnt['total_blocks']:,}", f"{cnt['total_tiles']:,}",
    f"{cnt['tiles_per_split']['train']:,}", f"{g2['guard_gap_blocks']} blocks",
    f"{drop['B']['cnn']:.6f}", f"{drop['C']['cnn']:.6f}", n(g3["far_target_val"]),
    pin["source_head"][:7], f"{g1['pinned_files']} SHA-256 lines",
    f"{dl['budget_used_pct']:.2f}",
]
need = {"engineering/seti-broadband-far-bakeoff.md": eng,
        "plain-english/seti-broadband-far-bakeoff.md": plain}
bad = []
for rel, facts in need.items():
    f = docs / rel
    if not f.is_file():
        bad.append(rel + ": missing")
        continue
    txt = f.read_text(encoding="utf-8")
    bad += [f"{rel}: {x}" for x in facts if x not in txt]
if bad:
    print("FACT-DRIFT " + "; ".join(bad[:8]))
    sys.exit(1)
print(f"FACT-OK facts={sum(len(v) for v in need.values())}")
PYS
}
# cp_fact_ok <docs-dir>: every pointing-ranking numeral the two served pages quote, re-derived
# from the vendored receipts and the figure manifest. The figures and their pins can both stay
# honest while the prose around them drifts, so every quote is graded against the receipt bytes it
# claims to report.
cp_fact_ok(){ python3 - "$CPVEND" "$1" <<'PYS'
import json, pathlib, sys

vend = pathlib.Path(sys.argv[1]); docs = pathlib.Path(sys.argv[2])
def J(n): return json.loads((vend / n).read_text(encoding="utf-8"))
ps = J("pointings_splits.json"); g1 = J("G1_pins.json")
g3 = J("G3_ranker_physics.json"); g4 = J("G4_figures.json"); lc = J("LC_leak_control.json")
m1 = J("M1_pin_tamper.json"); m3 = J("M3_radec_scramble.json")
m4 = J("M4_multipointing_rfi.json"); m5 = J("M5_blank_figure.json")
dl = J("download_receipts.json"); man = J("fig_manifest.json"); pin = J("pin.json")

band = ps["band"]; seq = ps["sequence"]; spl = ps["splits"]; pt = ps["pointings"]
sep = ps["pairwise_pointing_separations_deg"]
tm = g3["test_metrics"]; pnt = tm["pointing"]; bas = tm["baseline"]; gap = g3["auc_gap"]
w = g3["weights"]; lt = g3["locked_thresholds"]
run3 = m3["runs"]; run4 = m4["runs"]
figs = sorted(man["figures"], key=lambda x: x["key"])
pk = m4["persist_z_requested"]
pincount = "sums_pin_count = %d" % g1["pin_count"]
cleanfiles = "%d files" % lc["clean_scan_files"]
eng = [
    str(dl["total_bytes"]), str(dl["download_budget_bytes"]),
    str(dl["files"]["blc00_guppi_57807_75598_PKS2134+004_0014.gpuspec.0001.fil"]["bytes"]),
    str(seq["total_bytes"]), "%.6f" % seq["total_integration_s"],
    "%.6f" % seq["min_pairwise_pointing_separation_deg"],
    "%.6f" % seq["max_pairwise_scan_separation_deg"],
    str(band["band_lo_MHz"]), str(band["band_hi_MHz"]), str(band["foff_MHz"]),
    str(band["nchans"]), str(spl["train"]["n_channels"]), str(spl["val"]["n_channels"]),
    str(spl["test"]["n_channels"]), str(ps["n_channels_assigned"]),
    "%.4f" % pt["P0"]["ra_deg"], "%.4f" % pt["P1"]["ra_deg"], "%.4f" % pt["P2"]["ra_deg"],
    "%.4f" % pt["P0"]["dec_deg"], "%.4f" % pt["P1"]["dec_deg"], "%.4f" % pt["P2"]["dec_deg"],
    str(pt["P0"]["src_raj"]), str(pt["P1"]["src_dej"]), str(pt["P2"]["src_dej"]),
    "%.6f" % sep["P0|P1"], "%.6f" % sep["P0|P2"],
    g1["status"], pincount, cleanfiles,
    lc["probe_file"], lc["probe_pattern_ids"][1],
    "%.5f" % lt["baseline"]["threshold"], "%.6f" % lt["pointing"]["threshold"],
    "%.6f" % lt["pointing"]["val_far_resolution"], lt["pointing"]["threshold_source"],
    "%.6f" % pnt["auc_test"], "%.6f" % pnt["auc_test_vs_real_rfi_only"],
    "%.6f" % bas["auc_test"], "%.4f" % bas["auc_test_localized_vs_slew_persistent"],
    "%.6f" % pnt["test_far"], "%.2f" % pnt["retention"],
    "%.2f" % g3["retention_gain"]["pooled"],
    "%.6f" % gap["test"], "%.6f" % gap["localized_vs_real_RFI"],
    "%.4f" % gap["localized_vs_slew_persistent"],
    str(g3["hit_snr"]), str(g3["seed"]),
    w["features"][1], w["features"][2],
    "%.6f" % w["mean"][0], "%.6f" % w["std"][3],
    str(g4["min_bytes"]),
    "%.4f" % g4["figures"][0]["pixel_std"], "%.4f" % g4["figures"][1]["pixel_std"],
    "%.4f" % g4["figures"][2]["pixel_std"],
    str(m5["G4_rc_blank"]), str(m1["target"]["byte_offset"]),
    "%.1f" % pk[0], "%.1f" % pk[1],
    run3["erase"]["status"], run3["random"]["failed"][0],
    "%.6f" % run3["erase"]["metrics"]["pointing"]["threshold"],
    "%.6f" % run3["random"]["metrics"]["pointing"]["auc_test"],
    "%.4f" % run3["random"]["metrics"]["pointing"]["auc_test_localized_vs_slew_persistent"],
    "%.6f" % run3["inert"]["metrics"]["pointing"]["threshold"],
    "%.6f" % run4["strong"]["metrics"]["baseline"]["auc_test"],
    run4["strong"]["failed"][0], run4["penalty_off"]["failed"][1],
    m5["failed_checks_blank"][0], m5["failed_checks_stale_pin"][0],
    g3["mutant_flags"]["penalty_mode"], dl["transport"], dl["base_url"],
    man["data_sha256"][:16], pin["tree_digest"][:16], pin["source_head"][:7],
]
for f in figs:
    eng.append(str(f["size_bytes"]))
    eng.append("%d \u00d7 %d" % (f["ihdr"]["width"], f["ihdr"]["height"]))
    eng.append(f["sha256"][-24:])
plain = [
    str(seq["total_bytes"]), str(band["nchans"]),
    "%.6f" % sep["P0|P1"], "%.6f" % sep["P1|P2"],
    "%.6f" % pnt["auc_test"], "%.6f" % bas["auc_test"],
    "%.4f" % bas["auc_test_localized_vs_slew_persistent"],
    "%.6f" % pnt["test_far"], "%.2f" % g3["retention_gain"]["pooled"],
    "%.2f" % pnt["retention"], "%.5f" % lt["baseline"]["threshold"],
    "%.6f" % lt["pointing"]["threshold"],
    "%.6f" % seq["min_pairwise_pointing_separation_deg"],
    pin["source_head"][:7], str(pt["P2"]["src_dej"]),
    "%.6f" % run3["random"]["metrics"]["pointing"]["auc_test"],
    run3["random"]["failed"][0],
]
need = {"engineering/commensal-pointing-rfi-ranker.md": eng,
        "plain-english/commensal-pointing-rfi-ranker.md": plain}
bad = []
for rel, facts in need.items():
    f = docs / rel
    if not f.is_file():
        bad.append(rel + ": missing"); continue
    txt = f.read_text(encoding="utf-8")
    bad += ["%s: %r" % (rel, x) for x in facts if x not in txt]
if bad:
    print("FACT-DRIFT " + "; ".join(bad[:8])); sys.exit(1)
print("FACT-OK facts=%d" % sum(len(v) for v in need.values()))
PYS
}
# tree_digest <dir>: content hash of every file, path-independent.
tree_digest(){ (cd "$1" && find . -type f | sort | xargs -d '\n' sha256sum | sha256sum) | cut -d' ' -f1; }
# sync_drift <root>: every file under the sync arms' write-set the worktree holds differently from
# HEAD. A --sync-* arm rewrites the vendored snapshot AND the pages derived from it, and every
# derived-region row grades the worktree that arm just rewrote, so committing only one half still
# reads as a clean tally - over a HEAD whose pages contradict their own snapshot. Untracked counts
# too: a re-vendored file nobody git-added is the same half-sync, invisible to a tracked-only diff.
# The path list is the sync arms' own output, never a hand-written page, so the row cannot become a
# blanket "never work dirty" demand on prose a sync arm never touches.
SYNC_SET=(harness/vendor docs/cfs-gate4.md docs/chemgym-v2.md docs/guppi-gate5.md
          docs/guppi-gate6.md docs/radio-rrat.md docs/radio-mathew.md docs/projects.md
          docs/llms.txt docs/llms-full.txt docs/radio-scint.md docs/euclid-lenses.md
          docs/assets/scint_j0437_secondary.png docs/assets/scint_eta_detection_compare.png
          docs/assets/scint_leg2_summary_and_budget.png
          docs/plain-english/seti-plasma.md docs/engineering/seti-plasma.md
          docs/assets/pilots/fig_exoipm_gain_vs_r.png
 docs/engineering/milkyway-21cm-rotation-curve.md docs/plain-english/milkyway-21cm-rotation-curve.md
 docs/assets/pilots/fig1_lv_diagram.png
 docs/assets/pilots/fig2_rotation_curve.png
 docs/assets/pilots/fig3_physics_ablation_mutants.png
 plain-english/galaxy-morphology-gradcam.md engineering/galaxy-morphology-gradcam.md
 docs/assets/pilots/fig1_gradcam_morphology_grid.png
 docs/assets/pilots/fig2_confusion_calibration.png
 docs/assets/pilots/fig3_embedding_projection.png
 docs/engineering/seti-broadband-far-bakeoff.md docs/plain-english/seti-broadband-far-bakeoff.md
 docs/assets/pilots/fig1_signal_zoo_waterfalls.png
 docs/assets/pilots/fig2_far_locked_bakeoff.png
 docs/assets/pilots/fig3_averaging_cliff.png
 docs/engineering/askap-racs-low2-stokesv-governance.md
 docs/plain-english/askap-racs-low2-stokesv-governance.md
 docs/assets/askap/stokesv_snr_polarization.png
 docs/assets/askap/wx_uma_epoch_separation.png
 docs/assets/tess/dilution_and_nss_separation.png
 docs/assets/tess/audit_pc_tiering_and_fpr_drift.png
 docs/assets/tess/all_sky_contamination_map.png)
sync_drift(){ git -C "$1" status --porcelain -- "${SYNC_SET[@]}" 2>/dev/null; }
# askap_ink_ok: the manifest pin proves the served PNGs are the pinned bytes; this proves those
# bytes are a plot rather than a blank canvas, inside the pinned pixel box. A figure that was
# re-rendered empty, or resized out from under the pin, keeps byte parity and fails here.
askap_ink_ok(){ python3 - <<'PYA'
import json, pathlib
import numpy as np
from PIL import Image
man = json.loads(pathlib.Path("harness/vendor/askap_racs_low2/fig_manifest.json")
                   .read_text(encoding="utf-8"))
bad = 0
for rel, want in sorted(man["figures"].items()):
    page = pathlib.Path("docs") / rel
    if not page.is_file():
        print(f"INK-MISSING {rel}"); bad += 1; continue
    with Image.open(page) as im:
        size, ink = list(im.size), float((np.asarray(im.convert("L")) < 235).mean())
    if size != man["dims"][rel]:
        print(f"INK-DIMS {rel}: {size} != pinned {man["dims"][rel]}"); bad += 1
    if not 0.002 <= ink <= 0.60:
        print(f"INK-FLAT {rel}: ink fraction {ink:.4f}"); bad += 1
raise SystemExit(1 if bad else 0)
PYA
}
# tess_ink_ok: same law on the optical pair - the manifest pin proves the served PNGs are the
# pinned bytes, this proves those bytes are a plot rather than a blank canvas at that size.
tess_ink_ok(){ python3 - <<'PYT'
import json, pathlib
import numpy as np
from PIL import Image
man = json.loads(pathlib.Path("harness/vendor/tess_toi_gaia_dr4/fig_manifest.json")
                   .read_text(encoding="utf-8"))
bad = 0
for rel, want in sorted(man["figures"].items()):
    page = pathlib.Path("docs") / rel
    if not page.is_file():
        print(f"INK-MISSING {rel}"); bad += 1; continue
    with Image.open(page) as im:
        size, ink = list(im.size), float((np.asarray(im.convert("L")) < 235).mean())
    if size != man["dims"][rel]:
        print(f"INK-DIMS {rel}: {size} != pinned {man["dims"][rel]}"); bad += 1
    if not 0.002 <= ink <= 0.60:
        print(f"INK-FLAT {rel}: ink fraction {ink:.4f}"); bad += 1
raise SystemExit(1 if bad else 0)
PYT
}
# exo_fact_ok <docs-dir>: the fitted control gain exponent the vendored GUPPI receipt yields must
# still be the numeral the engineering page prints. The figure and its pin can both be honest
# while the prose around them has drifted, so the quote is graded against the data, not the PNG.
exo_fact_ok(){ python3 - "$EXOVEND" "$1" <<'PYX'
import json, pathlib, sys
vend, docs = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
exp = float(json.loads((vend / "run/receipts/G6_gaussian_mf.json").read_text(encoding="utf-8"))["gain_exponent_r3_r30"])
want = f"{exp:.3f}"
page = docs / "engineering/seti-exoipm-opendata.md"
if not page.is_file():
    raise SystemExit(2)
raise SystemExit(0 if want and want in page.read_text(encoding="utf-8") else 1)
PYX
}
gen(){ python3 "$GEN" --receipts "$VEND/receipts.json" --chemgym-receipts "$CGVEND/receipts.json" \
       --guppi5-receipts "$G5VEND/receipts.json" --docs "$1"; }

MODE=pos
PUSHGATE=0
case "${1:-}" in
  "")                     : ;;
  --gate)                 : ;;
  --mutant-stale-numeral) MODE=numeral ;;
  --mutant-stale-bundle)  MODE=bundle ;;
  --mutant-missing-asset) MODE=asset ;;
  --sync-vendor)          MODE=sync ;;
  --mutant-stale-radio)   MODE=radio ;;
  --mutant-stale-live)    MODE=live ;;
  --mutant-live-render)   MODE=render ;;
  --mutant-glued-marker)  MODE=glue ;;
  --mutant-dead-page-href) MODE=href ;;
  --mutant-missing-index-entry) MODE=idx ;;
  --sync-radio)           MODE=radio-sync ;;
  --mutant-stale-rrat)     MODE=rrat ;;
  --mutant-stale-rrat-region) MODE=rratregion ;;
  --mutant-stale-rrat-llms)   MODE=rratllms ;;
  --mutant-vendor-drift-rrat) MODE=rratvendor ;;
  --mutant-pin-stale-rrat)    MODE=rratpin ;;
  --mutant-fact-drift-rrat)   MODE=rratfact ;;
  --sync-rrat)                MODE=rratsync ;;
  --mutant-stale-mdwarf)     MODE=mdwarf ;;
  --mutant-stale-mdwarf-region) MODE=mdwarfregion ;;
  --mutant-stale-mdwarf-llms)   MODE=mdwarllms ;;
  --mutant-vendor-drift-mdwarf) MODE=mdwarfvendor ;;
  --mutant-pin-stale-mdwarf)    MODE=mdwarfpin ;;
  --mutant-fact-drift-mdwarf)   MODE=mdwarffact ;;
  --mutant-blind-mdwarf-page)   MODE=mdwarfblind ;;
  --mutant-stripped-mdwarf-marker) MODE=mdwarfmarker ;;
  --sync-mdwarf)                MODE=mdwarfsync ;;
  --mutant-stale-scint)         MODE=scint ;;
  --mutant-fact-drift-scint)    MODE=scintfact ;;
  --mutant-blind-scint-page)    MODE=scintblind ;;
  --mutant-stale-scint-region)  MODE=scintregion ;;
  --mutant-stale-scint-llms)    MODE=scintllms ;;
  --mutant-stripped-scint-marker) MODE=scintmarker ;;
  --mutant-vendor-drift-scint)  MODE=scintvendor ;;
  --mutant-pin-stale-scint)     MODE=scintpin ;;
  --mutant-figure-digest-scint) MODE=scintfig ;;
  --sync-scint)                 MODE=scintsync ;;
  --mutant-stale-euclid)        MODE=euc ;;
  --mutant-fact-drift-euclid)   MODE=eucfact ;;
  --mutant-fact-drift-a1)       MODE=a1fact ;;
  --mutant-blind-euclid-page)   MODE=eucblind ;;
  --mutant-stale-euclid-region) MODE=eucregion ;;
  --mutant-stale-euclid-llms)   MODE=eucllms ;;
  --mutant-stripped-euclid-marker) MODE=eucmarker ;;
  --mutant-vendor-drift-euclid) MODE=eucvendor ;;
  --mutant-pin-stale-euclid)    MODE=eucpin ;;
  --mutant-figure-digest-euclid) MODE=eucfig ;;
  --mutant-array-byte-euclid)   MODE=eucarr ;;
  --sync-euclid)                MODE=eucsync ;;
  --mutant-stale-spherex)        MODE=sp ;;
  --mutant-fact-drift-spherex)   MODE=spfact ;;
  --mutant-blind-spherex-page)   MODE=spblind ;;
  --mutant-stale-spherex-region) MODE=spregion ;;
  --mutant-stale-spherex-llms)   MODE=spllms ;;
  --mutant-stripped-spherex-marker) MODE=spmarker ;;
  --mutant-vendor-drift-spherex) MODE=spvendor ;;
  --mutant-pin-stale-spherex)    MODE=sppin ;;
  --mutant-figure-digest-spherex) MODE=spfig ;;
  --mutant-array-byte-spherex)   MODE=sparr ;;
  --mutant-live-drift-spherex)   MODE=splive ;;
  --mutant-unembedded-spherex-figure) MODE=spembed ;;
  --sync-spherex)                MODE=spsync ;;
  --mutant-vendor-drift-six)     MODE=sixvendor ;;
  --mutant-pin-stale-six)        MODE=sixpin ;;
  --mutant-stale-six-figure)     MODE=sixfig ;;
  --mutant-stale-six-page)       MODE=sixpage ;;
  --mutant-six-path-leak)        MODE=sixleak ;;
  --mutant-figure-byte-exoipm)   MODE=exofigbytes ;;
  --mutant-figure-data-exoipm)   MODE=exofigdata ;;
  --mutant-pin-stale-exoipm)     MODE=exofigpin ;;
  --mutant-fact-drift-exoipm)    MODE=exofact ;;
  --mutant-home-leak-vendor)     MODE=homeleak ;;
  --mutant-unverified-contradiction) MODE=sixclaim ;;
  --mutant-partial-sync)        MODE=partialsync ;;
  --sync-milkyway)               MODE=mwsync ;;
  --mutant-figure-byte-milkyway) MODE=mwfigbytes ;;
  --mutant-figure-data-milkyway) MODE=mwfigdata ;;
  --mutant-pin-stale-milkyway)   MODE=mwfigpin ;;
  --mutant-fact-drift-milkyway)  MODE=mwfact ;;
  --mutant-g4-cross-milkyway)    MODE=mwg4cross ;;
  --sync-galaxy)                 MODE=galsync ;;
  --mutant-figure-byte-galaxy)   MODE=galfigbytes ;;
  --mutant-figure-data-galaxy)   MODE=galfigdata ;;
  --mutant-pin-stale-galaxy)     MODE=galfigpin ;;
  --mutant-fact-drift-galaxy)    MODE=galfact ;;
  --mutant-g4-cross-galaxy)      MODE=galg4cross ;;
  --sync-seti-far)                 MODE=sbfsync ;;
  --mutant-figure-byte-seti-far)   MODE=sbffigbytes ;;
  --mutant-figure-data-seti-far)   MODE=sbffigdata ;;
  --mutant-pin-stale-seti-far)     MODE=sbffigpin ;;
  --mutant-fact-drift-seti-far)    MODE=sbffact ;;
  --mutant-g4-cross-seti-far)      MODE=sbfg4cross ;;
  --sync-commensal)                MODE=cpsync ;;
  --mutant-figure-byte-commensal)  MODE=cpfigbytes ;;
  --mutant-figure-data-commensal)  MODE=cpfigdata ;;
  --mutant-pin-stale-commensal)    MODE=cppin ;;
  --mutant-fact-drift-commensal)   MODE=cpfact ;;
  --mutant-g4-cross-commensal)     MODE=cpg4cross ;;
  --sync-commensal-gen)                MODE=cgnsync ;;
  --mutant-pin-stale-commensal-gen)     MODE=cgnpin ;;
  --mutant-contract-cross-commensal-gen) MODE=cgncontract ;;
  --mutant-fact-drift-commensal-gen)    MODE=cgnfact ;;
  --mutant-prereg-stale-commensal-gen)  MODE=cgnprereg ;;
  --sync-htru2)                        MODE=hpsync ;;
  --mutant-scores-cross-htru2)         MODE=hppin ;;
  --mutant-manifest-cross-htru2)       MODE=hpmanifest ;;
  --mutant-fact-drift-htru2)           MODE=hpfact ;;
  --mutant-prereg-stale-htru2)         MODE=hpprereg ;;
  --mutant-mutant-cross-htru2)         MODE=hpmutok ;;
  --mutant-leak-cross-htru2)           MODE=hpleak ;;
  --mutant-site-drift-htru2)           MODE=hpsite ;;
  --mutant-fact-drift-vf)         MODE=vffact    ;;
  --mutant-vendor-drift-vf)       MODE=vfvendor  ;;
  --mutant-pin-tamper-vf)         MODE=vfpin     ;;
  --mutant-manifest-stale-vf)     MODE=vfmanifest ;;
  --mutant-sealed-leak-vf)        MODE=vfsealed  ;;
  --mutant-site-drift-vf)         MODE=vfsite    ;;
  --mutant-home-leak-vf)          MODE=vfleak    ;;
  --sync-vf)                      MODE=vfsync    ;;
  --sync-chime)                        MODE=cpsync ;;
  --mutant-scores-data-cross-chime)    MODE=cpscores ;;
  --mutant-marginal-cross-chime)       MODE=cpmarg ;;
  --mutant-fact-drift-chime)           MODE=cpfact ;;
  --mutant-prereg-stale-chime)         MODE=cpprereg ;;
  --mutant-site-drift-chime)           MODE=cpsite ;;
  --mutant-table-glue-chime)           MODE=cptable ;;
  --mutant-table-glue-askap)           MODE=atable ;;
  --mutant-figure-digest-askap)        MODE=afig ;;
  --mutant-table-glue-tess)            MODE=ttable ;;
  --mutant-figure-digest-tess)         MODE=tfig ;;
  --mutant-figure-digest-synth)        MODE=sfig ;;
  --mutant-doc-parity-synth)           MODE=sdoc ;;
  --push-gate) PUSHGATE=1 ;;
  --waiver-selftest) MODE=waivertest ;;
  *) echo "usage: $0 [--push-gate|--waiver-selftest|--sync-commensal-gen|--mutant-pin-stale-commensal-gen|--mutant-contract-cross-commensal-gen|--mutant-fact-drift-commensal-gen|--mutant-prereg-stale-commensal-gen|--sync-htru2|--mutant-scores-cross-htru2|--mutant-manifest-cross-htru2|--mutant-fact-drift-htru2|--mutant-prereg-stale-htru2|--mutant-mutant-cross-htru2|--mutant-leak-cross-htru2|--mutant-site-drift-htru2|--sync-vf|--mutant-fact-drift-vf|--mutant-vendor-drift-vf|--mutant-pin-tamper-vf|--mutant-manifest-stale-vf|--mutant-sealed-leak-vf|--mutant-site-drift-vf|--mutant-home-leak-vf|--sync-chime|--mutant-scores-data-cross-chime|--mutant-marginal-cross-chime|--mutant-fact-drift-chime|--mutant-prereg-stale-chime|--mutant-site-drift-chime|--gate|--mutant-stale-numeral|--mutant-stale-bundle|--mutant-missing-asset|--mutant-stale-radio|--mutant-stale-live|--mutant-live-render|--mutant-glued-marker|--mutant-dead-page-href|--mutant-missing-index-entry|--sync-vendor|--sync-radio|--mutant-stale-rrat|--mutant-stale-rrat-region|--mutant-stale-rrat-llms|--mutant-vendor-drift-rrat|--mutant-pin-stale-rrat|--mutant-fact-drift-rrat|--mutant-stale-mdwarf|--mutant-stale-mdwarf-region|--mutant-stale-mdwarf-llms|--mutant-vendor-drift-mdwarf|--mutant-pin-stale-mdwarf|--mutant-fact-drift-mdwarf|--mutant-blind-mdwarf-page|--mutant-stripped-mdwarf-marker|--sync-mdwarf|--sync-rrat|--mutant-partial-sync|--mutant-vendor-drift-six|--mutant-pin-stale-six|--mutant-stale-six-figure|--mutant-stale-six-page|--mutant-six-path-leak|--mutant-unverified-contradiction|--mutant-home-leak-vendor|--mutant-stale-scint|--mutant-fact-drift-scint|--mutant-blind-scint-page|--mutant-stale-scint-region|--mutant-stale-scint-llms|--mutant-stripped-scint-marker|--mutant-vendor-drift-scint|--mutant-pin-stale-scint|--mutant-figure-digest-scint|--sync-scint|--mutant-stale-euclid|--mutant-fact-drift-euclid|--mutant-fact-drift-a1|--mutant-blind-euclid-page|--mutant-stale-euclid-region|--mutant-stale-euclid-llms|--mutant-stripped-euclid-marker|--mutant-vendor-drift-euclid|--mutant-pin-stale-euclid|--mutant-figure-digest-euclid|--mutant-array-byte-euclid|--sync-euclid|--sync-spherex|--mutant-stale-spherex|--mutant-fact-drift-spherex|--mutant-blind-spherex-page|--mutant-stale-spherex-region|--mutant-stale-spherex-llms|--mutant-stripped-spherex-marker|--mutant-vendor-drift-spherex|--mutant-pin-stale-spherex|--mutant-figure-digest-spherex|--mutant-array-byte-spherex|--mutant-unembedded-spherex-figure|--mutant-live-drift-spherex|--mutant-figure-byte-exoipm|--mutant-figure-data-exoipm|--mutant-pin-stale-exoipm|--mutant-fact-drift-exoipm|--sync-milkyway|--mutant-figure-byte-milkyway|--mutant-figure-data-milkyway|--mutant-pin-stale-milkyway|--mutant-fact-drift-milkyway|--mutant-g4-cross-milkyway|--sync-galaxy|--mutant-figure-byte-galaxy|--mutant-figure-data-galaxy|--mutant-pin-stale-galaxy|--mutant-fact-drift-galaxy||--sync-commensal|--mutant-figure-byte-commensal|--mutant-figure-data-commensal|--mutant-pin-stale-commensal|--mutant-fact-drift-commensal|--mutant-g4-cross-commensal]"
     echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2 ;;
esac

if [ "$MODE" = waivertest ]; then
  yes_ 'waiver profile: a run with no failures exits 0' \
       "$({ waived_ok; } >/dev/null 2>&1 && printf yes || printf no)"
  yes_ 'waiver profile: the two waived C1 reds alone exit 0' \
       "$({ waived_ok "$WAIVED_RED_1" "$WAIVED_RED_2"; } >/dev/null 2>&1 && printf yes || printf no)"
  yes_ 'waiver profile: a third red alongside the waiver exits 1' \
       "$({ waived_ok "$WAIVED_RED_1" "$WAIVED_RED_2" 'gate wrote nothing under docs/'; } >/dev/null 2>&1 && printf no || printf yes)"
  yes_ 'waiver profile: an unrelated red alone exits 1' \
       "$({ waived_ok 'the index card carries the repeater numerals'; } >/dev/null 2>&1 && printf no || printf yes)"
  echo "passed: $PASS failed: $FAIL"
  echo "checks: $N"
  [ "$FAIL" -eq 0 ] || exit 1
  exit 0
fi

TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT

RIGUARD=src/tools/receipt_immutability_guard.py
RCSNAP="$TMP/receipt_immutability_snapshot.json"
case "${1:-}" in
  # A --sync-* arm re-vendors the snapshot and re-pins its digests, so writing vendored bytes
  # is its job; it is the one path that must not be graded for doing it.
  --sync-*) printf 'INFO --sync arm: re-vendoring is expected, immutability guard exempt\n' ;;
  *) if ! python3 "$RIGUARD" --snapshot "$RCSNAP" --roots harness/vendor \
        >"$TMP/rcguard_before.log" 2>&1; then
       printf 'RECEIPT-WRITE-THROUGH the authoritative receipts could not be pinned before the arms\n'
       cat "$TMP/rcguard_before.log"
       echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2
     fi ;;
esac

# ---------------------------------------------------------------- positive arm
if [ "$MODE" = pos ]; then
  # 1-2 the vendored snapshot is real JSON, not a truncated copy.
  yes_ 'vendored receipts.json parses'    "$([ -s "$VEND/receipts.json" ] && parses "$VEND/receipts.json")"
  yes_ 'vendored manifest.json parses'    "$([ -s "$VEND/stale_pre_patch/manifest.json" ] && parses "$VEND/stale_pre_patch/manifest.json")"
  # 3 the snapshot matches its own pinned hashes: self-contained without ~/tmp.
  yes_ 'vendored snapshot matches SHA256SUMS' "$( (cd "$VEND" && yesrc sha256sum -c --status "$REPO/$SUMS") )"
  # 3b the chemgym snapshot is real JSON and matches its own pinned hashes.
  yes_ 'vendored chemgym receipts.json parses' "$([ -s "$CGVEND/receipts.json" ] && parses "$CGVEND/receipts.json")"
  yes_ 'vendored chemgym snapshot matches SHA256SUMS' "$( (cd "$CGVEND" && yesrc sha256sum -c --status "$REPO/$CGSUMS") )"
  # 3c the guppi_gate5 promotion seam parses and matches its own pinned hashes.
  yes_ 'vendored guppi5 receipts.json parses' "$([ -s "$G5VEND/receipts.json" ] && parses "$G5VEND/receipts.json")"
  yes_ 'vendored guppi5 gate receipt parses' "$([ -s "$G5VEND/g05_gate_receipt.json" ] && parses "$G5VEND/g05_gate_receipt.json")"
  yes_ 'vendored guppi5 snapshot matches SHA256SUMS' "$( (cd "$G5VEND" && yesrc sha256sum -c --status "$REPO/$G5SUMS") )"
  # 3d the guppi_gate6 receipts parse and match their own pinned hashes: the Gate 6
  # page is generated from them, so a hand-edited or truncated receipt must fail here
  # instead of regenerating into a page that agrees with the forgery.
  yes_ 'vendored guppi6 gate receipt parses' "$([ -s "$G6VEND/g06_voyager2020_gate_receipt.json" ] && parses "$G6VEND/g06_voyager2020_gate_receipt.json")"
  yes_ 'vendored guppi6 snapshot matches SHA256SUMS' "$( (cd "$G6VEND" && yesrc sha256sum -c --status "$REPO/$G6SUMS") )"
  # 3e the guppi_gate9 receipts parse and match their own pinned hashes. g09_closure.json
  # re-derives the digests of the other receipts and g9_docs_gen --check recomputes them
  # again, so a hand-edited receipt fails twice instead of rendering a page that agrees
  # with the forgery. The dropped stage_gate receipt is asserted absent, not merely
  # missing, and the pinned figure is bound to the digest recorded in g09_waterfall.json.
  yes_ 'vendored guppi9 closure receipt parses' "$([ -s "$G9VEND/g09_closure.json" ] && parses "$G9VEND/g09_closure.json")"
  yes_ 'vendored guppi9 snapshot matches SHA256SUMS' "$( (cd "$G9VEND" && yesrc sha256sum -c --status "$REPO/$G9SUMS") )"
  yes_ 'vendored guppi9 SHA256SUMS lists exactly the shipped receipts' \
       "$([ "$(wc -l < "$G9SUMS")" = "$(printf '%s\n' $G9FILES | wc -l)" ] && printf yes || printf no)"
  yes_ 'leaking guppi9 stage_gate receipt stays unvendored' "$([ ! -e "$G9VEND/g09_stage_gate.json" ] && printf yes || printf no)"
  yes_ 'gate9 waterfall asset matches the receipt digest' \
       "$(yesrc python3 - "$G9ASSET" "$G9VEND/g09_waterfall.json" <<'PY'
import hashlib, json, pathlib, sys
png = pathlib.Path(sys.argv[1]).read_bytes()
want = json.load(open(sys.argv[2]))['png_sha256']
sys.exit(0 if hashlib.sha256(png).hexdigest() == want else 1)
PY
)"
  # 3f the radio leg. The page's prose stays hand-written, but its band-atlas table is
  # derived from these receipts, so they must be real, complete and hash-matching, and the
  # bytes published under docs/assets/ must equal the pinned digests - otherwise section 9
  # could only "agree" because someone edited the numbers in place. An empty receipt is the
  # truncation failure mode, hence the non-empty test.
  yes_ 'vendored radio snapshot is complete (radio_docs_check --verify-vendor)' \
       "$(yesrc python3 "$RGCHK" --verify-vendor)"
  yes_ 'vendored radio snapshot matches SHA256SUMS' "$( (cd "$RGVEND" && yesrc sha256sum -c --status "$REPO/$RGSUMS") )"
  yes_ 'vendored radio SHA256SUMS covers every shipped file' \
       "$([ "$(cd "$RGVEND" && find . -type f ! -name 'SHA256SUMS' | wc -l)" = "$(wc -l < "$RGSUMS")" ] && printf yes || printf no)"
  yes_ 'published radio figure bytes match SHA256SUMS.assets' \
       "$( (cd "$REPO" && yesrc sha256sum -c --status "$RGASSETS") )"
  # 4 live parity, when the campaign repo is on disk.
  LIVE_BEFORE=''
  if [ -d "$LIVE" ]; then
    LIVE_BEFORE="$(sha "$LIVE/receipts.json") $(sha "$LIVE/stale_pre_patch/manifest.json")"
    live_now="$(sha_scrub "$LIVE/receipts.json") $(sha_scrub "$LIVE/stale_pre_patch/manifest.json")"
    vend="$(sha "$VEND/receipts.json") $(sha "$VEND/stale_pre_patch/manifest.json")"
    yes_ 'live receipts snapshot == vendored snapshot' "$([ "$live_now" = "$vend" ] && printf yes || printf no)"
  else
    printf 'INFO live campaign repo absent: vendored snapshot is authoritative\n'
  fi
  CGLIVE_BEFORE=''
  if [ -d "$CGLIVE" ]; then
    CGLIVE_BEFORE="$(sha "$CGLIVE/receipts.json")"
    yes_ 'live chemgym receipts snapshot == vendored snapshot' \
         "$([ "$(sha_scrub "$CGLIVE/receipts.json")" = "$(sha "$CGVEND/receipts.json")" ] && printf yes || printf no)"
  else
    printf 'INFO live chemgym repo absent: vendored snapshot is authoritative\n'
  fi
  G5LIVE_BEFORE=''
  if [ -d "$G5LIVE" ]; then
    G5LIVE_BEFORE="$(sha "$G5LIVE/receipts.json") $(sha "$G5LIVE/g05_gate_receipt.json")"
    yes_ 'live guppi5 seam snapshot == vendored snapshot' \
         "$([ "$(sha_scrub "$G5LIVE/receipts.json") $(sha_scrub "$G5LIVE/g05_gate_receipt.json")" = \
               "$(sha "$G5VEND/receipts.json") $(sha "$G5VEND/g05_gate_receipt.json")" ] && printf yes || printf no)"
  else
    printf 'INFO live guppi_gate5 repo absent: vendored snapshot is authoritative\n'
  fi
  G6LIVE_BEFORE=''
  if [ -d "$G6LIVE" ]; then
    G6LIVE_BEFORE="$(for f in $G6FILES; do sha "$G6LIVE/$f"; done | sha256sum)"
    yes_ 'live guppi_gate6 snapshot == vendored snapshot' \
         "$([ "$(for f in $G6FILES; do sha_scrub "$G6LIVE/$f"; done | sha256sum)" = \
               "$(for f in $G6FILES; do sha "$G6VEND/$f"; done | sha256sum)" ] && printf yes || printf no)"
  else
    printf 'INFO live guppi_gate6 repo absent: vendored snapshot is authoritative\n'
  fi
  # G9 live parity. The campaign keeps receipts under run/receipts but its narrative at
  # run/REPORT.md, so each file is resolved against both roots before it is compared.
  G9LIVE_BEFORE=''
  if [ -d "$G9LIVE" ]; then
    yes_ 'live guppi_gate9 snapshot == vendored snapshot' \
         "$([ "$(for f in $G9FILES; do sha_scrub "$(g9live_path "$f")"; done | sha256sum)" = \
               "$(for f in $G9FILES; do sha "$G9VEND/$f"; done | sha256sum)" ] && printf yes || printf no)"
    yes_ 'live guppi9 waterfall asset == vendored asset' \
         "$([ "$(sha "$G9LIVE/g09_waterfall.png")" = "$(sha "$G9ASSET")" ] && printf yes || printf no)"
  else
    printf 'INFO live guppi_gate9 repo absent: vendored snapshot is authoritative\n'
  fi
  # The mdwarf campaign is graded against the snapshot by --verify-vendor below; what this gate
  # must additionally guarantee is that IT left the live tree alone, so the digest of the sealed
  # artifacts is taken here, before any arm can write, and re-compared at the end.
  MDLIVE_BEFORE=''
  if [ -d "$MDLIVE" ]; then
    MDLIVE_BEFORE="$(for f in $MDFILES; do sha "$MDLIVE/$f"; done | sha256sum)"
  fi

  # Radio live parity. The campaign repo is read-only to this gate like every other one.
  RGLIVE_BEFORE=''
  if [ -d "$RGLIVE/receipts" ]; then
    RGLIVE_BEFORE="$(for f in "$RGLIVE"/receipts/gbt_multiband_*.json; do sha "$f"; done | sha256sum)"
    yes_ 'live radio snapshot == vendored snapshot' \
         "$([ "$(for f in "$RGLIVE"/receipts/gbt_multiband_*.json; do sha_scrub "$f"; done | sha256sum)" = "$(for f in "$RGVEND"/receipts/gbt_multiband_*.json; do sha "$f"; done | sha256sum)" ] && printf yes || printf no)"
    yes_ 'live radio figures == published figures' \
         "$([ "$(for f in $RGFIGS; do sha "$RGLIVE/docs/radio_guppi/assets/$f"; done | sha256sum)" = \
               "$(for f in $RGFIGS; do sha "docs/assets/$f"; done | sha256sum)" ] && printf yes || printf no)"
  else
    printf 'INFO live radio campaign absent: vendored snapshot is authoritative\n'
  fi
  # 5 the gate must not regenerate in place: committed docs byte-stable throughout.
  DOCS_BEFORE="$(tree_digest "$DOCS")"
  # 6 fresh-generation parity: committed docs already equal a fresh build.
  cp -a "$DOCS" "$TMP/a"
  gen "$TMP/a" >/dev/null || printf 'generator crashed\n'
  yes_ 'committed docs == fresh generation (byte-for-byte)' \
       "$([ -z "$(diff -r "$DOCS" "$TMP/a")" ] && printf yes || printf no)"
  # 7 two-pass idempotence: a second build changes nothing.
  cp -a "$TMP/a" "$TMP/pass1"
  gen "$TMP/a" >/dev/null || printf 'generator crashed\n'
  yes_ 'second generation pass is byte-identical' \
       "$([ -z "$(diff -r "$TMP/pass1" "$TMP/a")" ] && printf yes || printf no)"
  # 7b cfs-g6.md is the artifact of the second generator, which `gen` above never
  # touches, so fresh-generation parity alone could never see it rot: --check rebuilds
  # the page in memory and refuses any difference against the committed file.
  yes_ 'cfs-g6.md is current (g6_docs_gen --check)' "$(yesrc python3 "$G6GEN" --check)"
  # 7c same rot class for Gate 9: `gen` never touches cfs-g9.md either, so the only way
  # a stale numeral, a re-pinned receipt or an edited closure check reaches the page is
  # for --check to re-derive it from the vendored receipts and refuse the difference.
  yes_ 'cfs-g9.md is current (g9_docs_gen --check)' "$(yesrc python3 "$G9GEN" --check)"
  # 7d the same rot class on a page no generator owns: --check re-derives the band-atlas
  # table, the figure list and both PNG digests from the vendored receipts and refuses any
  # difference, so a hand-tuned efficiency ratio or a figure swapped without re-pinning fails.
  yes_ 'radio-guppi.md band atlas is current (radio_docs_check --check)' "$(yesrc python3 "$RGCHK" --check)"
  # 7e the render arm, graded offline. --verify-live --live-file grades its argument AS the
  # served page - rendered <table> rows against the rows re-derived from the vendored receipts -
  # and never as a byte copy of the markdown: the source stays exactly right in the failure this
  # arm exists for, so only the render can decide it.
  rg_render_fixture "$TMP/render.html"
  yes_ 'served-page render self-test (radio_docs_check --verify-live --live-file)' \
       "$(yesrc python3 "$RGCHK" --verify-live --live-file "$TMP/render.html")"
  # 7f the publish-side row: refetch the live page and fail if it drifts from HEAD. It compares
  # the published ref, HEAD's source blob at that ref, the rendered band-atlas rows and both
  # served figure digests, so a host serving a stale blob, an unbuilt table or a swapped PNG
  # fails here instead of reading as a clean push. rc=1 is a FAIL. rc=3 is "not graded" (no
  # network, or the published ref is not HEAD yet) and prints INFO: the gate must stay runnable
  # offline, and a push still in flight is not drift.
  live_rc=0; python3 "$RGCHK" --verify-live --live-timeout 10 >"$TMP/live.out" 2>&1 || live_rc=$?
  sed 's/^/    /' "$TMP/live.out"
  if [ "$live_rc" = 0 ]; then
    yes_ 'live published page == HEAD (radio_docs_check --verify-live)' yes
  elif [ "$live_rc" = 1 ]; then
    yes_ 'live published page == HEAD (radio_docs_check --verify-live)' no
  else
    printf 'INFO live page not graded (rc=%s): no network, or the Pages build is behind HEAD\n' \
           "$live_rc"
  fi
  # 7g the RRAT pilot artifacts. Three files derive from one vendored snapshot: if that snapshot
  # is truncated, drifted, or produced by other than the shipped generator, every figure on the
  # page becomes unverifiable, so the snapshot itself is graded before anything derived from it.
  yes_ 'vendored rrat snapshot is complete (rrat_docs_gen --verify-vendor)' \
       "$(yesrc python3 "$RRGEN" --verify-vendor)"
  yes_ 'vendored rrat SHA256SUMS covers every shipped file' \
       "$([ "$(cd "$RRVEND" && find . -type f ! -name SHA256SUMS | wc -l)" = "$(grep -c '' "$RRSUMS")" ] && printf yes || printf no)"
  yes_ 'vendored rrat snapshot matches SHA256SUMS' \
       "$( cd "$RRVEND" && yesrc sha256sum -c --status "$REPO/$RRSUMS" )"
  yes_ 'vendored rrat generator is byte-identical to the shipped one' \
       "$([ "$(sha "$RRVEND/src/rrat_docs_gen.py")" = "$(sha "$RRGEN")" ] && printf yes || printf no)"
  yes_ 'rrat page, projects region and llms line are current (rrat_docs_gen --check)' \
       "$(yesrc python3 "$RRGEN" --check)"
  yes_ 'rrat served-page facts self-test (rrat_docs_gen --live-file)' \
       "$(yesrc python3 "$RRGEN" --live-file "$DOCS/radio-rrat.md")"
  # Byte-diffing the snapshot against its live sources needs those sources, which are not on every
  # box: absence prints INFO instead of passing or failing. Every refusal class the live diff can
  # grade (a drifted receipt, a pin the campaign no longer heads) is graded offline too, by
  # --mutant-vendor-drift-rrat and --mutant-pin-stale-rrat, so the negative controls never depend
  # on the campaigns being present.
  if [ -d "$RRlive/.git" ] && [ -f "$RRFT" ] && [ -d "$RRMD" ]; then
    yes_ 'rrat snapshot is byte-identical to its live sources and pin names the campaign HEAD' \
         "$(yesrc python3 "$RRGEN" --verify-vendor --live-rrat "$RRlive" --live-ft "$RRFT" --live-mdwarf "$RRMD")"
  else
    printf 'INFO a rrat live source is absent here: pin-vs-HEAD and live byte-diff not graded\n'
  fi
  # 7h the UV Ceti pilot page, its projects.md region and its llms.txt line are all re-derivable
  # from harness/vendor/mdwarf_flares/. The campaign tree is NOT version-controlled, so the pin's
  # tree digest is the only link between a published numeral and the sealed receipt that earned it.
  # Graded offline so the gate stays runnable on a fresh clone; the byte-diff against the live
  # campaign is graded only where that campaign exists on this box.
  yes_ 'mdwarf snapshot receipt and pin are listed in SHA256SUMS' \
       "$( [ -s "$MDSUMS" ] && grep -q ' run/mdwarf_pilot_receipt.json$' "$MDSUMS" \
          && grep -q ' pin.json$' "$MDSUMS" && printf yes || printf no )"
  yes_ 'mdwarf_docs_gen re-derives the served page fact-by-fact from the vendored receipts' \
       "$(yesrc python3 "$MDGEN" --live-file "$DOCS/radio-mdwarf.md")"
  yes_ 'mdwarf_docs_gen --check current (page + projects.md region + llms.txt line)' \
       "$(yesrc python3 "$MDGEN" --check)"
  if [ -d "$MDLIVE" ]; then
    yes_ 'mdwarf snapshot byte-identical to live receipts, scripts and pin' \
         "$(yesrc python3 "$MDGEN" --verify-vendor --live-mdwarf "$MDLIVE")"
  else
    printf 'INFO the mdwarf live campaign is absent here: pin-vs-live byte-diff not graded\n'
  fi

  # 7i the interstellar-scintillation pilot page, its projects region, its llms line and its
  # three figure digests all re-derive from harness/vendor/scint_arcs_pilot/, whose pin ties the
  # published numerals and the figures to the sealed pilot receipt.
  yes_ 'scint snapshot receipts, logs and pin are listed in SHA256SUMS' \
       "$( [ -s "$SVEND/SHA256SUMS" ] \
           && grep -q ' run/scint_pilot_receipt.json$' "$SVEND/SHA256SUMS" \
           && grep -q ' logs/scint_harness.log$' "$SVEND/SHA256SUMS" \
           && grep -q ' logs/preflight_gate.log$' "$SVEND/SHA256SUMS" \
           && grep -q ' pin.json$' "$SVEND/SHA256SUMS" && printf yes || printf no )"
  yes_ 'scint figure files match the vendored pin digests' \
       "$(yesrc python3 - "$SVEND/pin.json" "$DOCS/assets" <<'PY'
import hashlib, json, pathlib, sys
pin = json.loads(pathlib.Path(sys.argv[1]).read_text())
figs = pin.get('figures') or {}
rc = 0 if figs else 1
for name, meta in figs.items():
    p = pathlib.Path(sys.argv[2]) / name
    if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != meta['sha256']:
        rc = 1
sys.exit(rc)
PY
)"
  if [ -d "$SLIVE/run/scint-pilot-2026-12-18" ] && [ -d "$SLOGS" ]; then
    yes_ 'scint served page re-derives from the LIVE pilot artifacts, not just the snapshot' \
         "$(yesrc python3 "$SGEN" --live-file "$DOCS/radio-scint.md")"
    yes_ 'scint snapshot byte-identical to live receipts, scripts, logs, figures and pin' \
         "$(yesrc python3 "$SGEN" --verify-vendor --live-scint "$SLIVE" --logs "$SLOGS")"
  else
    printf 'INFO the live scint pilot or its log dir is absent here: pin-vs-live rows not graded\n'
  fi
  yes_ 'scint_docs_gen --check current (page + projects.md region + llms.txt line + figures)' \
       "$(yesrc python3 "$SGEN" --check)"
  # 7j the Euclid strong-lens pilot page, its projects region and its llms line all re-derive
  # from harness/vendor/euclid_lenses_pilot/, whose pin ties the tree digest to the snapshot.
  yes_ 'euclid snapshot receipts, logs, scripts and pin are listed in SHA256SUMS' \
       "$( [ -s "$EVEND/SHA256SUMS" ] \
           && grep -q ' run/euclid_pilot_receipt.json$' "$EVEND/SHA256SUMS" \
           && grep -q ' logs/euclid_harness.log$' "$EVEND/SHA256SUMS" \
           && grep -q ' logs/preflight_gate.log$' "$EVEND/SHA256SUMS" \
           && grep -q ' pin.json$' "$EVEND/SHA256SUMS" && printf yes || printf no )"
  if [ -d "$ELIVE/run/euclid-pilot-2026-12-18" ] && [ -d "$ELOGS" ]; then
    yes_ 'euclid served page re-derives from the LIVE pilot artifacts, not just the snapshot' \
         "$(yesrc python3 "$EGEN" --live-file "$DOCS/euclid-lenses.md")"
    yes_ 'euclid snapshot byte-identical to live receipts, scripts and logs' \
         "$(yesrc python3 "$EGEN" --verify-vendor --live-euclid "$ELIVE" --logs "$ELOGS")"
  else
    printf 'INFO the live euclid pilot or its log dir is absent here: pin-vs-live rows not graded\n'
  fi
  yes_ 'euclid_docs_gen --check current (page + projects.md region + llms.txt line)' \
       "$(yesrc python3 "$EGEN" --check)"
  yes_ 'euclid figure and sealed-array files are listed in SHA256SUMS' \
       "$( [ -s "$EVEND/SHA256SUMS" ] \
           && grep -q ' figs/euclid_grade_a_lens.png$' "$EVEND/SHA256SUMS" \
           && grep -q ' figs/euclid_artefact_candidate.png$' "$EVEND/SHA256SUMS" \
           && grep -q ' figs/euclid_injection_and_scorecard.png$' "$EVEND/SHA256SUMS" \
           && grep -q ' arrays/derivation.json$' "$EVEND/SHA256SUMS" && printf yes || printf no )"
  yes_ 'euclid served figures match the digests pinned in the snapshot' \
       "$(yesrc python3 - "$EVEND/pin.json" "$DOCS/assets" <<'PY'
import hashlib, json, pathlib, sys
pin = json.loads(pathlib.Path(sys.argv[1]).read_text())
figs = pin.get('figures') or {}
rc = 0 if figs else 1
for name, meta in figs.items():
    p = pathlib.Path(sys.argv[2]) / name
    if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != meta['sha256']:
        rc = 1
sys.exit(rc)
PY
)"
  # 7k the SPHEREx interstellar-ice pilot page, its projects.md region, its llms.txt line, its
  # three served figures and its five sealed derivation arrays all re-derive from
  # harness/vendor/spherex_ice_pilot/ (sealed pilot receipt, budget ledger, detector/null/
  # injection verdicts, preflight-gate and harness logs, sealed scripts, pin.json). This is a
  # claim about real 102-band infrared spectra, so a page whose numerals no longer come from that
  # snapshot is a fabrication about the sky, not a typo.
  yes_ 'spherex snapshot lists every vendored artifact in SHA256SUMS' \
       "$( if [ ! -s "$SPVEND/SHA256SUMS" ]; then printf no; else
             miss=0
             while IFS= read -r f; do
               grep -qF "  ${f#./}" "$SPVEND/SHA256SUMS" || miss=$((miss + 1))
             done < <(cd "$SPVEND" && find . -type f ! -name SHA256SUMS ! -name pin.json)
             [ "$miss" -eq 0 ] && printf yes || printf no
           fi )"
  if [ -d "$SPLIVE/$SPRUN" ]; then
    yes_ 'spherex served page re-derives from the LIVE pilot artifacts, not just the snapshot' \
         "$(yesrc python3 "$SPGEN" --live-file "$SPLIVE" --logs "$SPLOGS")"
    yes_ 'spherex snapshot byte-identical to live receipts, scripts and logs' \
         "$(yesrc python3 "$SPGEN" --verify-vendor --live-spherex "$SPLIVE" --logs "$SPLOGS")"
  else
    printf 'INFO the live spherex pilot tree is absent here: pin-vs-live rows not graded\n'
  fi
  yes_ 'spherex_docs_gen --check current (page + projects.md region + llms.txt line + figures)' \
       "$(yesrc python3 "$SPGEN" --check)"
  yes_ 'spherex figures and sealed derivation arrays are listed in SHA256SUMS' \
       "$( [ -s "$SPVEND/SHA256SUMS" ] \
           && grep -q ' figs/spherex_leg1_h2o.png$' "$SPVEND/SHA256SUMS" \
           && grep -q ' figs/spherex_extrapolation_trap.png$' "$SPVEND/SHA256SUMS" \
           && grep -q ' figs/spherex_sensitivity_scorecard.png$' "$SPVEND/SHA256SUMS" \
           && grep -q ' arrays/spherex_curvature.json$' "$SPVEND/SHA256SUMS" \
           && grep -q ' arrays/derivation.json$' "$SPVEND/SHA256SUMS" && printf yes || printf no )"
  yes_ 'spherex served figures match the digests pinned in the snapshot' \
       "$(yesrc python3 - "$SPVEND/pin.json" "$DOCS/assets" <<'PY'
import hashlib, json, pathlib, sys
pin = json.loads(pathlib.Path(sys.argv[1]).read_text())
figs = pin.get('figures') or {}
rc = 0 if figs else 1
for name, meta in figs.items():
    p = pathlib.Path(sys.argv[2]) / name
    if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != meta['sha256']:
        rc = 1
sys.exit(rc)
PY
)"
  yes_ 'spherex sealed derivation arrays match the digests pinned in the snapshot' \
       "$(yesrc python3 - "$SPVEND/pin.json" "$SPVEND/arrays" <<'PY'
import hashlib, json, pathlib, sys
pin = json.loads(pathlib.Path(sys.argv[1]).read_text())
arrs = pin.get('arrays') or {}
rc = 0 if len(arrs) >= 5 else 1
for name, want in arrs.items():
    p = pathlib.Path(sys.argv[2]) / name
    if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != want:
        rc = 1
sys.exit(rc)
PY
)"

  # 8 the bundle over the freshly generated pages is current. (No separate
  # "rebuilt bundle == committed bundle" check: the copy's bundle IS the committed
  # bundle, so that comparison could only fail if the generator wrote the bundle,
  # which it never does - a tautology, not a control.)
  yes_ 'bundle_docs --check current on fresh copy' "$(yesrc python3 "$BUND" --docs "$TMP/a" --check)"
  # 9 leak guard, independent of the generator's own assertion.
  yes_ 'generated pages carry no placeholder or null leak' \
       "$(yesrc python3 - "$TMP/a/cfs-gate4.md" "$TMP/a/omp-governance.md" "$TMP/a/chemgym-v2.md" "$TMP/a/cfs-g5.md" "$TMP/a/cfs-g6.md" "$TMP/a/cfs-g9.md" "$TMP/a/radio-mdwarf.md" "$TMP/a/radio-scint.md" "$TMP/a/euclid-lenses.md" <<'PY'
import pathlib, re, sys
bad = []
for p in sys.argv[1:]:
    t = pathlib.Path(p).read_text()
    for pat in (r'MISSING', r'\bNone\b', r'\bnan\b', r'\{[a-z_]+\}'):
        if re.search(pat, t):
            bad.append(f'{pathlib.Path(p).name}:{pat}')
sys.exit(1 if bad else 0)
PY
)"
  # 9b every reference a page makes resolves where the reader lands: the generators write
  # text only, so a renamed figure, a href at the markdown source the site never serves, and
  # a published page the agent index never mentions are all invisible to parity above.
  yes_ 'every page href, asset and index entry resolves (check_docs_assets)' \
       "$(yesrc python3 "$ASSET" --docs "$DOCS")"
  # 10 committed docs untouched by this run.
  yes_ 'gate wrote nothing under docs/' "$([ "$(tree_digest "$DOCS")" = "$DOCS_BEFORE" ] && printf yes || printf no)"
  # 10b the sync arms' output reaches HEAD whole. Rows 7a-7f grade the working tree, so a half-committed
  # sync (snapshot in HEAD, re-spliced pages only on disk) prints a clean tally over a HEAD no one can
  # reproduce from - the class a pre-push hook must refuse rather than certify.
  if git rev-parse --git-dir >/dev/null 2>&1; then
    SYNC_DIRTY="$(sync_drift "$REPO")"
    if [ -n "$SYNC_DIRTY" ]; then
      printf '    half-committed sync output (worktree != HEAD):\n'
      printf '%s\n' "$SYNC_DIRTY" | sed 's/^/      /'
    fi
    yes_ 'sync output reaches HEAD whole (sync write-set committed, nothing untracked)' \
         "$([ -z "$SYNC_DIRTY" ] && printf yes || printf no)"
  else
    printf 'INFO not a git checkout: the clean-worktree row is not graded\n'
  fi
  # 11-13 both mutant arms must bite, and obey F9.
  for m in --mutant-stale-numeral --mutant-stale-bundle --mutant-missing-asset \
           --mutant-stale-radio --mutant-stale-live --mutant-live-render \
           --mutant-glued-marker --mutant-dead-page-href \
           --mutant-missing-index-entry \
           --mutant-stale-rrat --mutant-stale-rrat-region --mutant-stale-rrat-llms \
           --mutant-vendor-drift-rrat --mutant-pin-stale-rrat --mutant-fact-drift-rrat \
           --mutant-stale-mdwarf --mutant-stale-mdwarf-region \
           --mutant-stale-mdwarf-llms --mutant-fact-drift-mdwarf \
           --mutant-vendor-drift-mdwarf --mutant-pin-stale-mdwarf \
           --mutant-blind-mdwarf-page --mutant-stripped-mdwarf-marker \
           --mutant-stale-scint --mutant-fact-drift-scint --mutant-blind-scint-page \
           --mutant-stale-scint-region --mutant-stale-scint-llms \
           --mutant-stripped-scint-marker --mutant-vendor-drift-scint \
           --mutant-pin-stale-scint --mutant-figure-digest-scint \
           --mutant-stale-euclid --mutant-fact-drift-euclid --mutant-blind-euclid-page \
           --mutant-fact-drift-a1 \
           --mutant-stale-euclid-region --mutant-stale-euclid-llms \
           --mutant-stripped-euclid-marker --mutant-vendor-drift-euclid \
           --mutant-pin-stale-euclid \
           --mutant-figure-digest-euclid --mutant-array-byte-euclid \
           --mutant-stale-spherex --mutant-fact-drift-spherex --mutant-blind-spherex-page \
           --mutant-stale-spherex-region --mutant-stale-spherex-llms \
           --mutant-stripped-spherex-marker --mutant-vendor-drift-spherex \
           --mutant-pin-stale-spherex \
           --mutant-figure-digest-spherex --mutant-array-byte-spherex \
           --mutant-live-drift-spherex \
           --mutant-unembedded-spherex-figure \
           --mutant-vendor-drift-six --mutant-pin-stale-six \
           --mutant-stale-six-figure --mutant-stale-six-page \
           --mutant-six-path-leak \
           --mutant-figure-byte-exoipm --mutant-figure-data-exoipm \
           --mutant-pin-stale-exoipm --mutant-fact-drift-exoipm \
           --mutant-home-leak-vendor \
           --mutant-unverified-contradiction \
           --mutant-partial-sync \
           --mutant-figure-byte-milkyway --mutant-figure-data-milkyway \
           --mutant-pin-stale-milkyway --mutant-fact-drift-milkyway \
           --mutant-g4-cross-milkyway \
           --mutant-figure-byte-galaxy --mutant-figure-data-galaxy \
           --mutant-pin-stale-galaxy --mutant-fact-drift-galaxy \
           --mutant-g4-cross-galaxy \
           --mutant-figure-byte-seti-far --mutant-figure-data-seti-far \
           --mutant-pin-stale-seti-far --mutant-fact-drift-seti-far \
           --mutant-g4-cross-seti-far \
--mutant-figure-byte-commensal --mutant-figure-data-commensal \
--mutant-pin-stale-commensal --mutant-fact-drift-commensal \
--mutant-pin-stale-commensal-gen --mutant-contract-cross-commensal-gen \
--mutant-fact-drift-commensal-gen --mutant-prereg-stale-commensal-gen \
--mutant-g4-cross-commensal \
--mutant-scores-cross-htru2 --mutant-manifest-cross-htru2 --mutant-fact-drift-htru2 \
--mutant-prereg-stale-htru2 --mutant-mutant-cross-htru2 --mutant-leak-cross-htru2 \
--mutant-site-drift-htru2 \
--mutant-fact-drift-vf --mutant-vendor-drift-vf --mutant-pin-tamper-vf \
--mutant-manifest-stale-vf --mutant-sealed-leak-vf --mutant-site-drift-vf \
--mutant-home-leak-vf \
--mutant-scores-data-cross-chime --mutant-marginal-cross-chime \
--mutant-fact-drift-chime --mutant-prereg-stale-chime --mutant-site-drift-chime \
--mutant-table-glue-chime --mutant-table-glue-askap \
--mutant-figure-digest-askap --mutant-table-glue-tess \
--mutant-figure-digest-tess --mutant-figure-digest-synth --mutant-doc-parity-synth; do
    out="$TMP/${m#--}.out"; r=0; bash "harness/docs_gate.sh" "$m" >"$out" 2>&1 || r=$?
    # An arm that could not grade a control says so on its own stdout; that note otherwise
    # stays in the per-arm file, and an arm that graded less still exits 1 like a clean one.
    sed -n "s|^INFO |INFO [${m#--mutant-}] |p" "$out"
    chk "mutant arm $m rejects (rc=1)" "$r" 1
    chk "mutant arm $m emits a checks: line" \
        "$(awk 'END{print}' "$out" | grep -cE '^checks: [0-9]+$')" 1
  done
  # 14 the live campaign repo is byte-untouched by this run.
  if [ -n "$LIVE_BEFORE" ]; then
    yes_ 'guppi_gate4 snapshot untouched' \
         "$([ "$(sha "$LIVE/receipts.json") $(sha "$LIVE/stale_pre_patch/manifest.json")" = "$LIVE_BEFORE" ] && printf yes || printf no)"
  fi
  if [ -n "$CGLIVE_BEFORE" ]; then
    yes_ 'chemgym-v2 snapshot untouched' \
         "$([ "$(sha "$CGLIVE/receipts.json")" = "$CGLIVE_BEFORE" ] && printf yes || printf no)"
  fi
  if [ -n "$G5LIVE_BEFORE" ]; then
    yes_ 'guppi_gate5 snapshot untouched' \
         "$([ "$(sha "$G5LIVE/receipts.json") $(sha "$G5LIVE/g05_gate_receipt.json")" = "$G5LIVE_BEFORE" ] && printf yes || printf no)"
  fi
  if [ -n "$G6LIVE_BEFORE" ]; then
    yes_ 'guppi_gate6 snapshot untouched' \
         "$([ "$(for f in $G6FILES; do sha "$G6LIVE/$f"; done | sha256sum)" = "$G6LIVE_BEFORE" ] && printf yes || printf no)"
  fi
  if [ -n "$G9LIVE_BEFORE" ]; then
    yes_ 'guppi_gate9 snapshot untouched' \
         "$([ "$(for f in $G9FILES; do sha "$(g9live_path "$f")"; done | sha256sum)" = "$G9LIVE_BEFORE" ] && printf yes || printf no)"
  fi
  if [ -n "$RGLIVE_BEFORE" ]; then
    yes_ 'radio campaign snapshot untouched' \
         "$([ "$(for f in "$RGLIVE"/receipts/gbt_multiband_*.json; do sha "$f"; done | sha256sum)" = "$RGLIVE_BEFORE" ] && printf yes || printf no)"
  fi
  # The mdwarf leg has no git campaign to bind against: the snapshot pin IS the provenance, so the
  # check is that this run left the live sealed receipt and pin byte-for-byte as it found them.
  yes_ 'mdwarf live binding lists all five sealed files' \
       "$([ "$(wc -w <<< "$MDFILES")" -eq 5 ] && printf yes || printf no)"
  if [ -n "$MDLIVE_BEFORE" ]; then
    yes_ 'mdwarf campaign receipts and scripts untouched by this run' \
         "$([ "$(for f in $MDFILES; do sha "$MDLIVE/$f"; done | sha256sum)" = "$MDLIVE_BEFORE" ] && printf yes || printf no)"
  fi
  # 3l the six-pilot gallery: five vendored pilot snapshots feed the hub, both
  # tracks, the llms/projects/index regions and the six figures. The figures must
  # re-render byte-stable, the pages must equal their generator, and no personal
  # home path may reach the served tree.
  yes_ 'six_pilot_vendor verifies the five vendored pilot snapshots end to end' \
       "$(yesrc python3 "$SIXV" --verify-vendor)"
  yes_ 'six-pilot figures re-render byte-stable and match manifest and committed PNGs' \
       "$(yesrc python3 "$SPFIG" --check)"
  yes_ 'six-pilot docs current (15 pages + llms.txt + projects.md + index.html regions)' \
       "$(yesrc python3 "$SPDOC" --check)"
  # 3m the Phase 2 exo-IPM audit: the served figure renders from two vendored GUPPI
  # matched-filter receipts, and the engineering page repeats the exponent they yield. Three
  # independent pins must agree: the receipt bytes, the drawn numbers, the served pixels.
  yes_ 'make_exoipm_figure verifies the vendored Phase 2 receipts against sums and pin' \
       "$(yesrc python3 "$EXOFIG" --verify-vendor)"
  yes_ 'exoipm served figure matches its pinned pixels and its pinned drawn numbers' \
       "$(yesrc python3 "$EXOFIG" --check)"
  yes_ 'the exoipm figure is embedded on both served pages' \
       "$(grep -q "$EXOFIGREL" "$DOCS/engineering/seti-exoipm-opendata.md" \
         && grep -q "$EXOFIGREL" "$DOCS/plain-english/seti-exoipm-opendata.md" \
         && printf yes || printf no)"
  yes_ 'the exoipm engineering page quotes the control gain exponent the receipt yields' \
       "$(yesrc exo_fact_ok "$DOCS")"
yes_ 'milkyway_21cm_vendor verifies the vendored 21 cm receipts against sums, pin and cross-pins' \
     "$(yesrc python3 "$MWTOL" --verify-vendor)"
yes_ 'milkyway 21 cm served figures match their pinned pixels and their pinned drawn numbers' \
     "$(yesrc python3 "$MWTOL" --check)"
yes_ 'all three 21 cm figures are embedded on both served pages' \
     "$(n=0; for g in "$MWFIG1" "$MWFIG2" "$MWFIG3"; do for p in $MWPAGES; do grep -q "$g" "$DOCS/$p" && n=$((n + 1)); done; done; [ "$n" = 6 ] && printf yes || printf no)"
yes_ 'the 21 cm pages quote the rotation numerals the vendored receipt yields' \
     "$(yesrc mw_fact_ok "$DOCS")"
yes_ 'both 21 cm pages say the audit repo is local-only and the engineering page names the re-pin path' \
     "$(grep -q 'local-only' "$DOCS/plain-english/milkyway-21cm-rotation-curve.md" \
       && grep -q 'local-only' "$DOCS/engineering/milkyway-21cm-rotation-curve.md" \
       && grep -q -- '--sync-milkyway' "$DOCS/engineering/milkyway-21cm-rotation-curve.md" \
       && printf yes || printf no)"
yes_ 'galaxy_gradcam_vendor verifies the vendored vision receipts against sums, pin and cross-pins' \
     "$(yesrc python3 "$GALTOL" --verify-vendor)"
yes_ 'galaxy Grad-CAM served figures match their pinned pixels and their pinned drawn numbers' \
     "$(yesrc python3 "$GALTOL" --check)"
yes_ 'all three Grad-CAM figures are embedded on both served pages' \
     "$(n=0; for g in "$GALFIG1" "$GALFIG2" "$GALFIG3"; do for p in $GALPAGES; do grep -q "$g" "$DOCS/$p" && n=$((n + 1)); done; done; [ "$n" = 6 ] && printf yes || printf no)"
yes_ 'the Grad-CAM pages quote the vision numerals the vendored receipt yields' \
     "$(yesrc gal_fact_ok "$DOCS")"
yes_ 'seti_far_vendor verifies the vendored FAR bake-off receipts against sums, pin and cross-pins' \
     "$(yesrc python3 "$SBFTOL" --verify-vendor)"
yes_ 'seti-broadband served figures match their pinned pixels and their pinned drawn numbers' \
     "$(yesrc python3 "$SBFTOL" --check)"
yes_ 'all three SETI broadband figures are embedded on both served pages' \
     "$(n=0; for g in "$SBFFIG1" "$SBFFIG2" "$SBFFIG3"; do for p in $SBFPAGES; do grep -q "$g" "$DOCS/$p" && n=$((n + 1)); done; done; [ "$n" = 6 ] && printf yes || printf no)"
yes_ 'the SETI broadband pages quote the FAR numerals the vendored receipt yields' \
     "$(yesrc sbf_fact_ok "$DOCS")"
yes_ 'commensal_pointing_vendor verifies the vendored commensal receipts against sums, pin and cross-pins' \
     "$(yesrc python3 "$CPTOL" --verify-vendor)"
yes_ 'commensal-pointing served figures match their pinned bytes, IHDR geometry and receipt facts' \
     "$(yesrc python3 "$CPTOL" --check)"
yes_ 'all three commensal-pointing figures are embedded on both served pages' \
     "$(n=0; for g in "$CPFIG1" "$CPFIG2" "$CPFIG3"; do for p in $CPPAGES; do grep -q "$g" "$DOCS/$p" && n=$((n + 1)); done; done; [ "$n" = 6 ] && printf yes || printf no)"
yes_ 'the commensal-pointing pages quote the pointing numerals the vendored receipts yield' \
     "$(yesrc cp_fact_ok "$DOCS")"
yes_ 'both commensal-pointing pages call the audit repo local-only and the engineering page names the re-pin path' \
     "$(grep -qi 'local-only' "$DOCS/engineering/commensal-pointing-rfi-ranker.md" \
         && grep -qi 'local-only' "$DOCS/plain-english/commensal-pointing-rfi-ranker.md" \
         && grep -q -- '--sync-commensal' "$DOCS/engineering/commensal-pointing-rfi-ranker.md" \
       && printf yes || printf no)"
yes_ 'commensal_gen_vendor verifies the vendored unseen-band receipts against sums, pin and cross-pins' \
     "$(yesrc python3 "$CGNTOOL" --verify-vendor)"
yes_ 'commensal_gen_vendor re-derives the frozen-contract cross-binding and the pinned preregistration from the vendored bytes' \
     "$(yesrc python3 "$CGNTOOL" --check)"
yes_ 'the commensal generalization pages quote the unseen-band numerals the vendored receipts yield' \
     "$(yesrc cgn_fact_ok "$REPO")"
yes_ 'the commensal generalization fact rows re-derive at least 25 receipt-bound numerals across both pages' \
     "$(n="$(python3 "$CGNTOOL" --facts 2>/dev/null | sed -n 's/^FACT-OK pages=2 facts=\([0-9]\{1,\}\)$/\1/p')"; [ -n "$n" ] && [ "$n" -ge 25 ] && printf yes || printf no)"
yes_ 'both commensal generalization pages cross-link the companion pointing-aware ranker audit' \
     "$(n=0; for pg in $CGNPAGES; do grep -q 'commensal-pointing-rfi-ranker.html' "$DOCS/$pg" && n=$((n + 1)); done; [ "$n" = 2 ] && printf yes || printf no)"
yes_ 'both commensal generalization pages call the audit repo local-only and the engineering page names the re-pin path' \
     "$(grep -qi 'local-only' "$DOCS/engineering/commensal-pointing-rfi-generalization.md" \
         && grep -qi 'local-only' "$DOCS/plain-english/commensal-pointing-rfi-generalization.md" \
         && grep -q -- '--sync-commensal-gen' "$DOCS/engineering/commensal-pointing-rfi-generalization.md" \
       && printf yes || printf no)"
yes_ 'htru2_vendor verifies the vendored pulsar receipts against sums, pin and the score-stream digests' \
     "$(yesrc python3 "$HTVTOOL" --verify-vendor)"
yes_ 'htru2_vendor re-derives the FPR lock, split overlaps, protocol and mutant bindings from the vendored bytes' \
     "$(yesrc python3 "$HTVTOOL" --check)"
yes_ 'the HTRU2 pulsar pages quote the numerals the vendored receipts yield' \
     "$(yesrc htru2_fact_ok "$REPO")"
yes_ 'the HTRU2 fact rows re-derive at least 150 receipt-bound numerals across both pages' \
     "$(n="$(python3 "$HTVTOOL" --facts 2>/dev/null | sed -n 's/^FACT-OK pages=2 facts=\([0-9]\{1,\}\)$/\1/p')"; [ -n "$n" ] && [ "$n" -ge 150 ] && printf yes || printf no)"
yes_ 'htru2_docs_gen regenerates both served HTRU2 pages byte-for-byte' \
     "$(yesrc python3 "$HTDOCGEN" --check)"
yes_ 'the HTRU2 index card, README row and llms.txt entry quote only receipt-derived numerals' \
     "$(yesrc python3 "$HTVTOOL" --site)"
yes_ 'both HTRU2 pages call the audit repo local-only and the engineering page names the re-pin path' \
     "$(grep -qi 'local-only' "$DOCS/engineering/htru2-pulsar-governance.md" \
         && grep -qi 'local-only' "$DOCS/plain-english/htru2-pulsar-governance.md" \
         && grep -q -- '--sync-htru2' "$DOCS/engineering/htru2-pulsar-governance.md" \
       && printf yes || printf no)"
yes_ 'the vendored Module 4 sums pin 9 artifacts and its gate covers 77 operating points over 63 McNemar tables' \
     "$(python3 -c 'import json,sys,pathlib; v=pathlib.Path(sys.argv[1]); ls=[l.split() for l in (v/"run/module4/SHA256SUMS").read_text(encoding="utf-8").split("\n") if l.strip()]; g=json.loads((v/"run/module4/M4G_gate.json").read_text(encoding="utf-8")); sys.exit(0 if len(ls)==9 and all(len(w)==2 and len(w[0])==64 and w[1].startswith("run/module4/") or w[1].startswith("src/") for w in ls) and all((v/w[1]).exists() for w in ls if (v/w[1]).exists()) and g["status"]=="PASS" and g["operating_points_checked"]==77 and g["ablations_checked"]==63 and g["pins_verified"]==24 and len(g["checks"])==15 else 1)' "$HTVEND" && printf yes || printf no)"
yes_ 'both HTRU2 pages publish the Module 4 integer-floor ceiling, the strict-ceiling overshoot band and the McNemar rescue' \
     "$(grep -q 'k_max = floor' "$DOCS/engineering/htru2-pulsar-governance.md" \
         && grep -q 'k_max = floor' "$DOCS/plain-english/htru2-pulsar-governance.md" \
         && grep -q '0.19%-0.40%' "$DOCS/engineering/htru2-pulsar-governance.md" \
         && grep -q '56 vs 1' "$DOCS/engineering/htru2-pulsar-governance.md" \
         && grep -q '56 vs 1' "$DOCS/plain-english/htru2-pulsar-governance.md" \
         && grep -q '9 vs 3' "$DOCS/engineering/htru2-pulsar-governance.md" \
         && grep -q '8.0e-16' "$DOCS/plain-english/htru2-pulsar-governance.md" \
         && grep -q '| α ceiling | k_max | full/A1' "$DOCS/engineering/htru2-pulsar-governance.md" \
       && printf yes || printf no)"
yes_ 'the engineering page reproduces the Module 4 runner ledger and gate vocabulary token for token' \
     "$(for tok in 'M4G' 'PASS=8 FAIL=0' 'FPR-CEILING-BREACH' 'TEST-TAU-LEAK' 'PAIR-ALIGNMENT-BROKEN' 'green control rc=0' '44 pins + module4 9'; do \
          grep -qF -- "$tok" "$DOCS/engineering/htru2-pulsar-governance.md" || exit 1; done; printf yes || printf no)"
yes_ 'the index card, README row and llms.txt entry all carry the Module 4 ceiling sweep' \
     "$(grep -q 'Module 4' docs/index.html && grep -q 'Module 4' README.md \
         && [ "$(grep -c 'Module 4' docs/llms.txt)" -eq 2 ] \
       && printf yes || printf no)"
  # VectorFall promotion-gate instruments. Same law as every other instrument here: the
  # published pages are a rendering of the vendored bytes, every figure on them is re-derived from
  # those bytes, and the pair's shared cost and sealed answer key are published as refusals.
  yes_ 'omp_vf_eval_vendor verifies the vendored promotion-gate receipts against their sums, the snapshot pin and both study freeze manifests' \
       "$(yesrc python3 "$VFTOOL" --verify-vendor)"
  yes_ 'omp_vf_eval_vendor re-derives the frozen EVAL-01 verdict, the shared-cost law and the seal exclusion from the vendored bytes' \
       "$(yesrc python3 "$VFTOOL" --check)"
  yes_ 'the VectorFall pages quote the figures their own receipts yield' \
       "$(yesrc vf_fact_ok "$REPO")"
  yes_ 'the VectorFall fact rows re-derive at least 120 receipt-bound figures across the two pages' \
       "$(n="$(python3 "$VFTOOL" --facts 2>/dev/null | sed -n 's/^FACT-OK pages=2 facts=\([0-9]\{1,\}\)$/\1/p')"; [ -n "$n" ] && [ "$n" -ge 120 ] && printf yes || printf no)"
  yes_ 'omp_vf_eval_docs_gen regenerates both VectorFall pages byte-for-byte, types no numeral and names no receipt that is not vendored' \
       "$(yesrc python3 "$VFDOCGEN" --check)"
  yes_ 'the VectorFall index card, README section and llms.txt entry quote only derived figures' \
       "$(yesrc python3 "$VFTOOL" --site)"
  yes_ 'the VectorFall snapshot carries no machine-local path or credential' \
       "$(yesrc python3 "$VSCRUB" --check "$VFVEND")"
  yes_ 'both VectorFall pages publish the sealed answer key as withheld and the study directories as local-only' \
       "$(for pg in $VFPAGES; do grep -q 'never the answer' "$DOCS/$pg" || exit 1; grep -q 'local-only' "$DOCS/$pg" || exit 1; done; printf yes || printf no)"
  yes_ 'the engineering page names the re-pin path and both pages say the pin binds freeze digests, not git' \
       "$(grep -q -- '--sync-vf' "$DOCS/engineering/vectorfall-promotion-gate.md" || exit 1; for pg in $VFPAGES; do grep -q 'not by git' "$DOCS/$pg" || exit 1; done; printf yes || printf no)"
  yes_ 'both VectorFall pages name the disagreement rows and the case the two graders split on' \
       "$(for pg in $VFPAGES; do for tok in 'H-V07' 'H-D10' 'BLOCK_WORKFLOW'; do grep -q -- "$tok" "$DOCS/$pg" || exit 1; done; done; printf yes || printf no)"
  yes_ 'the engineering page publishes the shared cost as one execution and names the figures a naive sum would invent' \
       "$(for tok in 'The cost, counted once' 'shared_cost' 'never the sum of the four series names'; do grep -q -- "$tok" "$DOCS/engineering/vectorfall-promotion-gate.md" || exit 1; done; printf yes || printf no)"
  yes_ 'the mutant-gates ledger links the VectorFall engineering page so the laws are reachable from the gate index' \
       "$(grep -q 'engineering/vectorfall-promotion-gate.html' docs/mutant-gates.md && printf yes || printf no)"

# WAIVED 2026-12-31 (operator): the chime_vendor PIN-STALE red below, and the downstream
# --mutant-prereg-stale-chime runner arm, are C1-generation debt, not regressions. C1 vendored
# harness/vendor/chime_frb_cat2 at audit f3e2af7 with 56-pin sums; the audit's C2M era replaced
# run/preflight/SHA256SUMS with 7 pins and moved main to 67ddfdc, so --verify-vendor reports
# PIN-STALE (pin.source_head f3e2af7 != live HEAD, src/tools/chime_vendor.py:434). A re-sync
# cannot green this: derive_manifest prefers the stale pin (src/tools/chime_vendor.py:217), so a
# re-sync at the new HEAD writes an inconsistent pin/manifest pair (MANIFEST-DRIFT, :430), and
# --check still demands the 56-pin sums the C2M work replaced (SUMS-DRIFT, :456). Both reds
# reproduce on a clean clone at pre-C2P scaffold commit dbe60ff. The mutant mode is downstream
# only: its clean control runs this same --verify-vendor, and mutant-mode exit requires FAIL=0.
# Lifting requires a human-scheduled C1 generation update: re-derive the C1 governance pages,
# rules and sums at a current audit HEAD, then re-seal via the cpsync sequence (--sync-vendor ->
# chime_docs_gen --write -> bundle_docs.py -> verify arms). Until then the default run is
# expected to fail exactly these two checks; any third FAIL is a regression.
# Enforcement: the pre-push hook runs --push-gate; waived_ok holds exactly this pair and
# --waiver-selftest pins the profile both ways (accepted set green, extra red fatal).
yes_ 'the push-gate waiver profile passes the waived C1 reds and refuses every other failure' \
     "$(yesrc bash "$0" --waiver-selftest)"
yes_ 'chime_vendor verifies the vendored CHIME/FRB receipts against sums, pin and the audit digests' \
     "$(yesrc python3 "$CVTOOL" --verify-vendor)"
yes_ 'chime_vendor re-derives the seam metrics, both sweeps, the packet and the marginals from bytes' \
     "$(yesrc python3 "$CVTOOL" --check)"
yes_ 'chime_vendor re-derives every numeral both served CHIME pages quote' \
     "$(yesrc chime_fact_ok "$REPO")"
yes_ 'chime_docs_gen regenerates both served CHIME pages byte-for-byte' \
     "$(yesrc python3 "$CDOCGEN" --check)"
yes_ 'the CHIME index card, README row and llms.txt entry quote only receipt-derived numerals' \
     "$(yesrc python3 "$CVTOOL" --site)"
yes_ 'both CHIME pages carry the positive-unlabeled, side-lobe and lead-not-verdict caveat' \
     "$(for tok in 'side-lobe' 'confirmed repeater' 'prioritization lead'; do \
          grep -qF -- "$tok" "$DOCS/$CENG" && grep -qF -- "$tok" "$DOCS/$CPLAIN" || exit 1; done; printf yes || printf no)"
yes_ 'both CHIME pages carry the seam verdict numerals the receipts derive' \
     "$(for tok in '73.3%' '52.6%' '82.9%' 'p <= 1e-4' '0/63'; do \
          grep -qF -- "$tok" "$DOCS/$CENG" && grep -qF -- "$tok" "$DOCS/$CPLAIN" || exit 1; done; printf yes || printf no)"
yes_ 'the CHIME engineering page publishes the shared-tau bug with both commit SHAs' \
     "$(for tok in 'fdc80d4' 'de0506f' 'p = 0.21' '0/63'; do \
          grep -qF -- "$tok" "$DOCS/$CENG" || exit 1; done; printf yes || printf no)"
yes_ 'both CHIME pages publish the four consensus candidates and the morphology-only standout' \
     "$(for tok in 'FRB20230107D' 'FRB20230825E' 'FRB20210925F' 'FRB20230502E' 'FRB20220621D'; do \
          grep -qF -- "$tok" "$DOCS/$CENG" && grep -qF -- "$tok" "$DOCS/$CPLAIN" || exit 1; done; printf yes || printf no)"
yes_ 'the index card, README row and llms.txt entry all carry the CHIME/FRB repeater audit' \
     "$(grep -q 'CHIME/FRB Catalog 2' docs/index.html && grep -q 'CHIME/FRB Catalog 2' README.md \
         && [ "$(grep -c 'chime-frb-cat2-repeater-governance.html' docs/llms.txt)" -eq 2 ] \
       && printf yes || printf no)"
yes_ 'askap_vendor verifies the vendored ASKAP receipts against the pinned sums and HEAD pin' \
     "$(yesrc python3 "$AVTOOL" --verify-vendor)"
yes_ 'askap_vendor re-derives the full fact-pin set both served ASKAP pages quote' \
     "$(yesrc python3 "$AVTOOL" --facts)"
yes_ 'askap_docs_gen regenerates both served ASKAP pages byte-for-byte' \
     "$(yesrc python3 "$ADOCGEN" --check)"
yes_ 'askap_plots_gen re-renders both served ASKAP figures pixel-for-pixel from the pinned receipts' \
     "$(yesrc python3 "$APLOTGEN" --check)"
yes_ 'all four ASKAP figure embeds are live: both PNGs on both served pages' \
     "$(n=0; for g in "$AFIG1" "$AFIG2"; do for p in "$AENG" "$APLAIN"; do grep -q "$g" "$DOCS/$p" && n=$((n + 1)); done; done; [ "$n" -eq 4 ] && printf yes || printf no)"
yes_ 'both served ASKAP figures carry real ink at their pinned pixel size' \
     "$(yesrc askap_ink_ok)"
yes_ 'both served ASKAP pages embed every figure as markdown image syntax: zero raw <img> tags' \
     "$(if grep -qi '<img' "$DOCS/$AENG" || grep -qi '<img' "$DOCS/$APLAIN"; then printf no; else printf yes; fi)"
yes_ 'askap_vendor scans the vendored ASKAP files and both pages for local path leaks' \
     "$(yesrc python3 "$AVTOOL" --leaks)"
yes_ 'the ASKAP index card, README row and llms.txt entry quote only receipt-derived numerals' \
     "$(yesrc python3 "$AVTOOL" --site)"
yes_ 'synthesis_docs_gen regenerates both served transfer pages and both site regions byte-for-byte' \
     "$(yesrc python3 "$SDOCGEN" --check)"
yes_ 'synthesis_plots_gen re-renders both served transfer figures byte-for-byte at the pinned digest' \
     "$(yesrc python3 "$SPLOTGEN" --check)"
yes_ 'the transfer figure manifest pins exactly the served transfer figures' \
     "$(python3 - <<'PYM'
import json, pathlib
man = json.loads(pathlib.Path("harness/vendor/transfer_synthesis/fig_manifest.json")
                 .read_text(encoding="utf-8"))
served = {"assets/transfer_synthesis/" + q.name
          for q in pathlib.Path("docs/assets/transfer_synthesis").glob("*.png")}
print("yes" if set(man["figures"]) == served == set(man["detail"]) else "no")
PYM
)"
yes_ 'both served transfer pages embed both figures as markdown image syntax: zero raw <img> tags, zero backticks in alt text' \
     "$(python3 - <<'PYM'
import pathlib, re
bad = False
for p in ("docs/plain-english/omp-radio-to-optical-transfer.md",
          "docs/engineering/omp-radio-to-optical-transfer.md"):
    t = pathlib.Path(p).read_text(encoding="utf-8")
    bad |= "<img" in t.lower() or bool(re.findall(r"!\[[^\]]*`", t)) or t.count("![") != 2
print("no" if bad else "yes")
PYM
)"
yes_ 'the index card and llms.txt entry wire both transfer tracks' \
     "$(n=0; for h in plain-english/omp-radio-to-optical-transfer.html engineering/omp-radio-to-optical-transfer.html; do for f in "$DOCS/index.html" "$DOCS/llms.txt"; do grep -q "$h" "$f" && n=$((n + 1)); done; done; [ "$n" -eq 4 ] && printf yes || printf no)"
yes_ 'llms-full.txt carries both served transfer page bodies' \
     "$(python3 - <<'PYM'
import pathlib
full = pathlib.Path("docs/llms-full.txt").read_text(encoding="utf-8")
ok = all(pathlib.Path(p).read_text(encoding="utf-8") in full
         for p in ("docs/plain-english/omp-radio-to-optical-transfer.md",
                   "docs/engineering/omp-radio-to-optical-transfer.md"))
print("yes" if ok else "no")
PYM
)"
yes_ 'S4G grades the transfer figures, dual-track pages, site wiring and four paired sabotage arms' \
     "$(yesrc python3 "$SGATE" --quiet --json-out "$TMP/s4g_probe.json")"
# ASKAP RACS multi-band M5G: the external gate runs from the audit repo with --json-out pointed at
# $TMP, so it never writes into harness/vendor or run/receipts here; the gate refuses self-mutation
# to run/receipts internally (graded by its own rc), and the digest below proves the vendor tree is
# byte-identical across the run.
mpv_before="$(find harness/vendor/askap_multiband -type f -exec sha256sum {} + | sort | sha256sum)"
yes_ 'multiband M5G passes every check: deterministic figures, page byte-parity, receipt-to-HTML numerals, paired numeral-drift and caveat-omission mutants' \
     "$(yesrc python3 "$MPROOT/src/gates_m5.py" --json-out "$TMP/m5g_verdict.json")"
yes_ 'the M5G verdict reports PASS with zero failed checks and zero path leaks' \
     "$(yesrc python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); sys.exit(0 if d["verdict"]=="PASS" and d["rc"]==0 and not d["checks_failed"] and d["path_leaks"]==0 else 1)' "$TMP/m5g_verdict.json")"
yes_ 'M5G leaves harness/vendor/askap_multiband byte-identical (external --json-out guard)' \
     "$([ "$(find harness/vendor/askap_multiband -type f -exec sha256sum {} + | sort | sha256sum)" = "$mpv_before" ] && printf yes || printf no)"
# ASKAP x Gaia DR4 120 ly Module 0p: the external M0PG gate runs from the audit repo with
# --json-out pointed at $TMP, so it never writes into harness/vendor/askap_120ly_feasibility here;
# the gate refuses self-mutation to run/receipts internally (graded by its own rc), and the digest
# below proves the vendored 120 ly receipts and figures are byte-identical across the run.
f1v_before="$(find harness/vendor/askap_120ly_feasibility -type f -exec sha256sum {} + | sort | sha256sum)"
yes_ '120 ly M0PG passes every check: deterministic figures and dual-track pages, receipt-to-page numeral parity, paired numeral-drift and decision-flip mutants' \
     "$(yesrc python3 "$F1ROOT/src/gates_m0p.py" --json-out "$TMP/m0pg_verdict.json")"
yes_ 'the M0PG verdict reports PASS with zero failed checks, both paired mutants caught and zero path leaks' \
     "$(yesrc python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); sys.exit(0 if d["verdict"]=="PASS" and d["rc"]==0 and not d["checks_failed"] and d["mutants_caught"]==d["paired_mutants"]==2 and d["controls_ok"]==2 and d["path_leaks"]==0 else 1)' "$TMP/m0pg_verdict.json")"
yes_ 'M0PG leaves harness/vendor/askap_120ly_feasibility byte-identical (external --json-out guard)' \
     "$([ "$(find harness/vendor/askap_120ly_feasibility -type f -exec sha256sum {} + | sort | sha256sum)" = "$f1v_before" ] && printf yes || printf no)"
yes_ 'the index card and llms.txt entry wire both 120 ly feasibility tracks' \
     "$(n=0; for h in "${F1PLAIN%.md}.html" "${F1ENG%.md}.html"; do for f in "$DOCS/index.html" "$DOCS/llms.txt"; do grep -q "$h" "$f" && n=$((n + 1)); done; done; [ "$n" -eq 4 ] && printf yes || printf no)"
yes_ 'llms-full.txt carries both served 120 ly feasibility page bodies' \
     "$(python3 - <<'PYM'
import pathlib
full = pathlib.Path("docs/llms-full.txt").read_text(encoding="utf-8")
ok = all(pathlib.Path("docs/" + p).read_text(encoding="utf-8") in full
         for p in ("plain-english/askap-120ly-earth-feasibility.md",
                   "engineering/askap-120ly-earth-feasibility.md"))
print("yes" if ok else "no")
PYM
)"
yes_ 'both 120 ly feasibility figures are live on both served tracks with zero raw <img> tags' \
     "$(n=0; for g in feasibility_flux_vs_floor.png feasibility_epoch_band_matrix.png; do for p in "$F1ENG" "$F1PLAIN"; do grep -q "$g" "$DOCS/$p" && n=$((n + 1)); done; done; m=$(grep -c '<img' "$DOCS/$F1ENG" "$DOCS/$F1PLAIN" | awk -F: '{s+=$2} END {print s}'); [ "$n" -eq 4 ] && [ "${m:-0}" -eq 0 ] && printf yes || printf no)"
# bl narrowband 10/65/120 ly package: the external NBPG gate runs from the audit repo with
# --json-out pointed at $TMP, so it never writes into harness/vendor/bl-narrowband-120ly here;
# the gate refuses self-mutation to run/receipts internally (graded by its own rc), and the
# digest below proves the vendored receipts, verdicts and figure manifest are byte-identical.
nbv_before="$(find harness/vendor/bl-narrowband-120ly -type f -exec sha256sum {} + | sort | sha256sum)"
yes_ 'NBPG passes every check: deterministic figures and dual-track pages, receipt-to-page numeral parity, paired numeral-drift and decision-flip mutants' \
     "$(yesrc python3 "$NBPROOT/src/gates_nbp.py" --json-out "$TMP/nbpg_verdict.json")"
yes_ 'the NBPG verdict reports PASS with zero failed checks, both paired mutants caught and zero path leaks' \
     "$(yesrc python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); sys.exit(0 if d["verdict"]=="PASS" and d["rc"]==0 and not d["checks_failed"] and d["artifact"]=="NBPG" and d["paired_mutants"]==2 and len(d["mutants_caught"])==2 and len(d["controls_ok"])==2 and d["path_leaks"]==0 else 1)' "$TMP/nbpg_verdict.json")"
yes_ 'NBPG leaves harness/vendor/bl-narrowband-120ly byte-identical (external --json-out guard)' \
     "$([ "$(find harness/vendor/bl-narrowband-120ly -type f -exec sha256sum {} + | sort | sha256sum)" = "$nbv_before" ] && printf yes || printf no)"
yes_ 'the index card and llms.txt entry wire both narrowband feasibility tracks' \
     "$(n=0; for h in "${NBPPLAIN%.md}.html" "${NBPENG%.md}.html"; do for f in "$DOCS/index.html" "$DOCS/llms.txt"; do grep -q "$h" "$f" && n=$((n + 1)); done; done; [ "$n" -eq 4 ] && printf yes || printf no)"
yes_ 'llms-full.txt carries both served narrowband feasibility page bodies' \
     "$(python3 - <<'PYN'
import pathlib
full = pathlib.Path("docs/llms-full.txt").read_text(encoding="utf-8")
ok = all(pathlib.Path("docs/" + p).read_text(encoding="utf-8") in full
         for p in ("plain-english/bl-narrowband-120ly-feasibility.md",
                   "engineering/bl-narrowband-120ly-feasibility.md"))
print("yes" if ok else "no")
PYN
)"
yes_ 'both narrowband feasibility figures are live on both served tracks with zero raw <img> tags' \
     "$(n=0; for g in nb_narrowband_vs_continuum_flips.png nb_drift_recovery_matrix.png; do for p in "$NBPENG" "$NBPPLAIN"; do grep -q "$g" "$DOCS/$p" && n=$((n + 1)); done; done; m=$(grep -c '<img' "$DOCS/$NBPENG" "$DOCS/$NBPPLAIN" | awk -F: '{s+=$2} END {print s}'); [ "$n" -eq 4 ] && [ "${m:-0}" -eq 0 ] && printf yes || printf no)"
yes_ 'the TESS vendor tool re-derives every receipt pin from the vendored bytes' \
     "$(yesrc python3 "$TTOOL" --verify)"
yes_ 'tess_vendor re-derives every fact pin both served TESS pages quote' \
     "$(yesrc python3 "$TTOOL" --facts)"
yes_ 'tess_docs_gen regenerates both served TESS pages byte-for-byte' \
     "$(yesrc python3 "$TDOCGEN" --check)"
yes_ 'tess_plots_gen re-renders all three served TESS figures pixel-for-pixel from the pinned receipts' \
     "$(yesrc python3 "$TPLOTGEN" --check)"
yes_ 'all six TESS figure embeds are live: all three PNGs on both served pages' \
     "$(n=0; for g in "$TFIG1" "$TFIG2" "$TFIG3"; do for p in "$TENG" "$TPLAIN"; do grep -q "$g" "$DOCS/$p" && n=$((n + 1)); done; done; [ "$n" -eq 6 ] && printf yes || printf no)"
yes_ 'all three served TESS figures carry real ink at their pinned pixel size' \
     "$(yesrc tess_ink_ok)"
yes_ 'both served TESS pages embed every figure as markdown image syntax: zero raw <img> tags' \
     "$(if grep -qi '<img' "$DOCS/$TENG" || grep -qi '<img' "$DOCS/$TPLAIN"; then printf no; else printf yes; fi)"
yes_ 'tess_vendor scans the vendored TESS files and both pages for local path leaks' \
     "$(yesrc python3 "$TTOOL" --leaks)"
yes_ 'the TESS index card, README row and llms.txt entries quote only receipt-derived numerals' \
     "$(yesrc python3 "$TTOOL" --site)"
yes_ 'the TESS figure manifest pins exactly the served optical figures' \
     "$(python3 - <<'PYM'
import json, pathlib
man = json.loads(pathlib.Path("harness/vendor/tess_toi_gaia_dr4/fig_manifest.json")
                 .read_text(encoding="utf-8"))
served = {"assets/tess/" + q.name for q in pathlib.Path("docs/assets/tess").glob("*.png")}
print("yes" if set(man["figures"]) == served == set(man["dims"]) else "no")
PYM
)"
yes_ 'the TESS page pair carries the dual-outcome transfer scorecard and the follow-up framing' \
     "$(grep -qF 'Dual-outcome OMP transfer scorecard' "$DOCS/$TENG" \
       && grep -qF '51.4' "$DOCS/$TPLAIN" && grep -qF '942' "$DOCS/$TPLAIN" \
       && printf yes || printf no)"
yes_ 'the TESS engineering page publishes the tiering, the ceiling and the packet verdict' \
     "$(for tok in '4,653' '1,086' '0.093679' '9.37%'; do \
          grep -qF -- "$tok" "$DOCS/$TENG" || exit 1; done; printf yes || printf no)"
yes_ 'the TESS nav surfaces name the local-only audit repo on index and README' \
     "$(grep -q 'tess-toi-gaia-dr4-audit' docs/index.html \
       && grep -q 'tess-toi-gaia-dr4-audit' README.md && printf yes || printf no)"
yes_ 'both ASKAP pages carry the three-act numerals: the 102.4-sigma lead and the epoch veto' \
     "$(for tok in '102.4' 'RACS_1110+43' '2.292'; do \
          grep -qF -- "$tok" "$DOCS/$AENG" && grep -qF -- "$tok" "$DOCS/$APLAIN" || exit 1; done; printf yes || printf no)"
yes_ 'the ASKAP engineering page publishes the amendment, the sweep law and the packet verdict' \
     "$(for tok in '28.389' '33.067' 'SOLE-TEST-LEAD-STABLE' 'MODULES-1-5-CONSISTENT'; do \
          grep -qF -- "$tok" "$DOCS/$AENG" || exit 1; done; printf yes || printf no)"
yes_ 'the ASKAP plain page sells the honest zero outcome and the sabotage proof' \
     "$(for tok in '0 new pulsars' '13/13' 'corkscrew'; do \
          grep -qF -- "$tok" "$DOCS/$APLAIN" || exit 1; done; printf yes || printf no)"
yes_ 'the index card, README row and llms.txt entry all carry the ASKAP audit' \
     "$(grep -q 'ASKAP RACS-low2' docs/index.html && grep -q 'ASKAP RACS-low2' README.md \
         && [ "$(grep -c 'askap-racs-low2-stokesv-governance.html' docs/llms.txt)" -eq 2 ] \
         && [ "$(grep -c 'askap-racs-low2-stokesv-governance.html' docs/index.html)" -ge 2 ] \
       && printf yes || printf no)"
yes_ 'a1p_vendor verifies every vendored A1-PREFLIGHT receipt against the pin manifest' \
     "$(yesrc python3 "$A1VTOOL" --verify)"
yes_ 'a1p_docs_gen regenerates both served A1-PREFLIGHT pages byte-for-byte' \
     "$(yesrc python3 "$A1DOCGEN" --check)"
yes_ 'every numeral on both A1-PREFLIGHT pages traces to a vendored receipt value' \
     "$(yesrc python3 "$A1DOCGEN" --numeral-audit)"
yes_ 'the A1-PREFLIGHT pages carry no git id and no ref, the pin lives only in pin.json' \
     "$(yesrc python3 "$A1DOCGEN" --headfree)"
yes_ 'the A1-PREFLIGHT index card and llms entry are spliced exactly once each' \
     "$(yesrc python3 "$A1DOCGEN" --site-check)"
yes_ 'both A1-PREFLIGHT pages carry the preflight and lead-not-verdict markers' \
     "$(grep -qF 'PREFLIGHT' "$DOCS/$A1ENG" && grep -qF 'LEAD_NOT_VERDICT' "$DOCS/$A1ENG" \
       && grep -qF 'PREFLIGHT' "$DOCS/$A1PLAIN" && grep -qF 'LEAD_NOT_VERDICT' "$DOCS/$A1PLAIN" \
       && printf yes || printf no)"
yes_ 'the index card, README row and llms.txt entry all carry the A1-PREFLIGHT module' \
     "$(grep -q 'A1-PREFLIGHT' docs/index.html && grep -q 'A1-PREFLIGHT' README.md \
         && [ "$(grep -c 'askap-stokesv-a1-preflight.html' docs/llms.txt)" -ge 2 ] \
         && [ "$(grep -c 'askap-stokesv-a1-preflight.html' docs/index.html)" -ge 2 ] \
       && printf yes || printf no)"
yes_ 'both A1-PREFLIGHT pages are byte-present in the served llms-full bundle' \
     "$( [ "$(grep -c '^FILE: .*askap-stokesv-a1-preflight\.md' docs/llms-full.txt)" -ge 2 ] \
       && printf yes || printf no)"
yes_ 'printed_form_check accepts the vendored printed-form claim' \
       "$(yesrc python3 "$PDFCHK" --check harness/vendor/seti_plasma_pilot)"
  yes_ 'no machine-local path or username leaks into the served docs and any vendor tree' \
       "$(yesrc python3 "$VSCRUB" --check docs harness/vendor)"

fi

# ------------------------------------------------- mutant: stale generated numeral
if [ "$MODE" = numeral ]; then
  cp -a "$DOCS" "$TMP/m"; cp -a "$DOCS" "$TMP/r"
  gen "$TMP/r" >/dev/null
  # A crashed reference build would leave the committed page standing in for a fresh
  # generation and certify the perturbation out of nothing: exit 2 instead.
  python3 "$G6GEN" --docs "$TMP/r" >/dev/null \
    || { echo "g6 reference generation crashed"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  python3 "$G9GEN" --docs "$TMP/r" >/dev/null \
    || { echo "g9 reference generation crashed"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  for page in cfs-gate4.md chemgym-v2.md cfs-g5.md cfs-g6.md cfs-g9.md; do
  before="$(sha "$TMP/m/$page")"
  # Value-agnostic perturbation: bump the last digit of the first 4-decimal numeral
  # the generator emitted. Refuses to write a byte-identical file.
  python3 - "$TMP/m/$page" <<'PY' || exit 2
import pathlib, re, sys
p = pathlib.Path(sys.argv[1]); t = p.read_text()
m = re.search(r'\d+\.\d{4}', t)
if not m:
    sys.exit('no generated numeral to perturb')
s = m.group(0)
p.write_text(t[:m.start()] + s[:-1] + str((int(s[-1]) + 1) % 10) + t[m.end():])
PY
  yes_ "perturbation changed $page" \
       "$([ "$(sha "$TMP/m/$page")" != "$before" ] && printf yes || printf no)"
  yes_ "fresh-generation parity rejects the perturbed $page" \
       "$([ -n "$(diff -q "$TMP/m/$page" "$TMP/r/$page" 2>&1)" ] && printf yes || printf no)"
  yes_ "reference regeneration matches the committed $page (control is sound)" \
       "$([ -z "$(diff -q "$TMP/r/$page" "$DOCS/$page")" ] && printf yes || printf no)"
  done
fi

# ------------------------------------------------------ mutant: stale bundle body
if [ "$MODE" = bundle ]; then
  cp -a "$DOCS" "$TMP/m"
  before="$(sha "$TMP/m/theory.md")"
  printf '\nMutant arm: a hand-appended line the bundle must notice.\n' >> "$TMP/m/theory.md"
  yes_ 'perturbation changed a bundled page' \
       "$([ "$(sha "$TMP/m/theory.md")" != "$before" ] && printf yes || printf no)"
  out="$TMP/bundle.out"; r=0; python3 "$BUND" --docs "$TMP/m" --check >"$out" 2>&1 || r=$?
  yes_ 'bundle --check rejects the stale bundle with STALE' \
       "$([ "$r" = 1 ] && grep -q 'STALE' "$out" && printf yes || printf no)"
  yes_ 'bundle --check accepts the unperturbed copy (control is sound)' \
       "$(yesrc python3 "$BUND" --docs "$DOCS" --check)"
fi

# ------------------------------------------------ mutant: referenced asset missing
if [ "$MODE" = asset ]; then
  cp -a "$DOCS" "$TMP/m"
  ref="$(python3 - "$TMP/m" <<'PY'
import pathlib, re, sys
docs = pathlib.Path(sys.argv[1])
for p in sorted(list(docs.glob('*.md')) + [docs / 'index.html']):
    for r in re.findall(r'!\[[^\]]*\]\(([^)\s]+)', p.read_text()):
        if not r.startswith(('http://', 'https://', 'data:')) and (docs / r).exists():
            print(r); sys.exit(0)
sys.exit('no local image reference to delete')
PY
)" || { echo "asset mutant: nothing to perturb"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  rm "$TMP/m/$ref"
  yes_ 'perturbation deleted the referenced asset' "$([ ! -e "$TMP/m/$ref" ] && printf yes || printf no)"
  out="$TMP/asset.out"; r=0; python3 "$ASSET" --docs "$TMP/m" >"$out" 2>&1 || r=$?
  yes_ 'asset check rejects the missing asset' \
       "$([ "$r" = 1 ] && grep -q "$ref" "$out" && printf yes || printf no)"
  yes_ 'asset check accepts the committed docs (control is sound)' \
       "$(yesrc python3 "$ASSET" --docs "$DOCS")"
fi

# ------------------------------------------- mutant: page href points at a source file
if [ "$MODE" = href ]; then
  cp -a "$DOCS" "$TMP/m"
  spec="$(python3 - "$TMP/m" <<'PYSPEC'
import pathlib, re, sys
docs = pathlib.Path(sys.argv[1])
pub = {p.stem + '.html' for p in docs.glob('*.md')} | {'index.html'}
for p in sorted(list(docs.glob('*.md')) + [docs / 'index.html']):
    for m in re.finditer(r'(?<!!)\[[^\]]*\]\(([^)\s#]+)\.html\)', p.read_text()):
        if m.group(1) + '.html' in pub:
            print(f'{p.relative_to(docs)}|{m.group(1)}.md'); sys.exit(0)
sys.exit('no published-page href to regress')
PYSPEC
)" || { echo "href mutant: nothing to perturb"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  pg="${spec%%|*}"; ref="${spec##*|}"
  python3 - "$TMP/m/$pg" "$ref" <<'PYFIX' || { echo "href mutant: href not rewritable"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import pathlib, sys
p = pathlib.Path(sys.argv[1]); ref = sys.argv[2]
t = p.read_text(); want = ref[:-3] + '.html'
if want not in t:
    sys.exit('href not found')
p.write_text(t.replace(want, ref, 1))
PYFIX
  yes_ 'perturbation regressed a published-page href to its markdown source' \
       "$(grep -qF "($ref)" "$TMP/m/$pg" && printf yes || printf no)"
  out="$TMP/href.out"; r=0; python3 "$ASSET" --docs "$TMP/m" >"$out" 2>&1 || r=$?
  yes_ 'link check rejects the href that 404s on the published site' \
       "$([ "$r" = 1 ] && grep -qF "$ref" "$out" && grep -qF 'the site serves' "$out" && printf yes || printf no)"
  yes_ 'link check accepts the committed docs (control is sound)' \
       "$(yesrc python3 "$ASSET" --docs "$DOCS")"
fi

# --------------------------------------------- mutant: published page absent from index
if [ "$MODE" = idx ]; then
  cp -a "$DOCS" "$TMP/m"
  spec="$(python3 - "$TMP/m" <<'PYISPEC'
import pathlib, re, sys
docs = pathlib.Path(sys.argv[1])
pub = {p.stem + '.html' for p in docs.glob('*.md')} | {'index.html'}
# The site base is derived from the file, never restated here: it is whichever absolute
# href actually targets a published page other than the home page.
for url in re.findall(r'\]\(([^)\s]+)\)', (docs / 'llms.txt').read_text()):
    name = url.rsplit('/', 1)[-1]
    if name in pub and name != 'index.html' and url.startswith(('http://', 'https://')):
        print(f'{name}|{url}'); sys.exit(0)
sys.exit('no index entry to drop')
PYISPEC
)" || { echo "idx mutant: nothing to perturb"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  name="${spec%%|*}"; url="${spec##*|}"
  python3 - "$TMP/m/llms.txt" "$url" <<'PYIDROP' || { echo "idx mutant: index line not rewritable"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import pathlib, sys
p = pathlib.Path(sys.argv[1]); url = sys.argv[2]
lines = p.read_text().split('\n')
keep = [l for l in lines if f'({url})' not in l]
if len(keep) == len(lines):
    sys.exit('index line not found')
p.write_text('\n'.join(keep))
PYIDROP
  yes_ 'perturbation dropped the index line for a published page' \
       "$(! grep -qF "($url)" "$TMP/m/llms.txt" && printf yes || printf no)"
  out="$TMP/idx.out"; r=0; python3 "$ASSET" --docs "$TMP/m" >"$out" 2>&1 || r=$?
  yes_ 'two-sided index check rejects the missing entry' \
       "$([ "$r" = 1 ] && grep -qF "index gap: $name" "$out" && printf yes || printf no)"
  yes_ 'index check accepts the committed index (control is sound)' \
       "$(yesrc python3 "$ASSET" --docs "$DOCS")"
fi

# ----------------------------------------------- mutant: stale radio derived block
if [ "$MODE" = radio ]; then
  mkdir -p "$TMP/r" && cp -a "$DOCS" "$TMP/r/docs"
  tgt="$TMP/r/docs/radio-guppi.md"
  r0=0; python3 "$RGCHK" --check >/dev/null 2>&1 || r0=$?
  python3 - "$tgt" <<'PY' || { echo "radio mutant: nothing to perturb"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import pathlib, sys
p = pathlib.Path(sys.argv[1]); t = p.read_text()
b = t.index('<!-- BEGIN GENERATED: radio-multiband -->')
e = t.index('<!-- END GENERATED: radio-multiband -->')
seg = t[b:e].replace('0.8004', '0.8005', 1)
if seg == t[b:e]:
    sys.exit('no numeral perturbed')
p.write_text(t[:b] + seg + t[e:])
PY
  yes_ 'perturbation changed the derived block' "$([ "$(sha "$tgt")" != "$(sha "$DOCS/radio-guppi.md")" ] && printf yes || printf no)"
  out="$TMP/radio.out"; r=0; python3 "$RGCHK" --docs "$TMP/r/docs" --check >"$out" 2>&1 || r=$?
  yes_ 'derived-block check rejects the perturbed numeral' \
       "$([ "$r" = 1 ] && grep -q '^STALE line ' "$out" && printf yes || printf no)"
  yes_ 'derived-block check accepts the committed page (control is sound)' "$([ "$r0" = 0 ] && printf yes || printf no)"
fi

# --------------------------------------------- mutant: served page drifted from HEAD
if [ "$MODE" = live ]; then
  # The publish side has a rot class nothing offline can see: the source blob can lag HEAD and
  # the built page can lag the source. Grade a perturbed copy of the page as the served page
  # and require the live check to refuse it, with the committed page still accepted so the
  # rejection is attributable to the perturbation and not to a broken reference.
  cp "$DOCS/radio-guppi.md" "$TMP/served.md"
  r0=0; python3 "$RGCHK" --verify-live --live-file "$DOCS/radio-guppi.md" >/dev/null 2>&1 || r0=$?
  python3 - "$TMP/served.md" <<'PE' || { echo "live mutant: nothing to perturb"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import pathlib, sys
p = pathlib.Path(sys.argv[1]); t = p.read_text()
if '0.8004' not in t:
    sys.exit('no derived numeral to perturb')
p.write_text(t.replace('0.8004', '0.8005', 1))
PE
  yes_ 'perturbation changed the served-page copy' "$([ "$(sha "$TMP/served.md")" != "$(sha "$DOCS/radio-guppi.md")" ] && printf yes || printf no)"
  out="$TMP/live.out"; r=0; python3 "$RGCHK" --verify-live --live-file "$TMP/served.md" >"$out" 2>&1 || r=$?
  yes_ 'published-page check rejects a page that differs from the committed one' \
       "$([ "$r" = 1 ] && grep -q '^radio_docs_check: LIVE-DRIFT' "$out" && printf yes || printf no)"
  yes_ 'published-page check accepts the committed page (control is sound)' "$([ "$r0" = 0 ] && printf yes || printf no)"
fi

# ------------------------------------- mutant: served page renders no table
if [ "$MODE" = render ]; then
  # The defect that actually shipped: the derived block reached the host intact, every numeral
  # is on the page, and the markdown engine never made a table of it, so the reader got one long
  # paragraph. Nothing offline sees that - the source is byte-perfect - so the reference is the
  # render. Reproduce the published form (pipe rows, no <table>) and require the live arm to
  # refuse it, with the real render of the same page accepted as the control.
  rg_render_fixture "$TMP/render_ok.html"
  r0=0; python3 "$RGCHK" --verify-live --live-file "$TMP/render_ok.html" >/dev/null 2>&1 || r0=$?
  python3 - "$DOCS/radio-guppi.md" "$TMP/render_pipe.html" <<'PE' || { echo "render mutant: nothing to perturb"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import pathlib, re, sys
page = pathlib.Path(sys.argv[1]).read_text()
blk = page[page.index('<!-- BEGIN GENERATED: radio-multiband -->'):
           page.index('<!-- END GENERATED: radio-multiband -->')]
rows = re.findall(r'<tr>(.*?)</tr>', blk, re.S)
cells = [re.findall(r'<(?:th|td)>(.*?)</(?:th|td)>', r, re.S) for r in rows]
if len(cells) < 2 or not cells[0]:
    sys.exit('the generated block is not a table: nothing to un-render')
lines = ['| ' + ' | '.join(c) + ' |' for c in cells]
lines.insert(1, '|' + '---|' * len(cells[0]))
pathlib.Path(sys.argv[2]).write_text('<!DOCTYPE html><html><body>' + '\n'.join(lines) + '\n'
                                     + '</body></html>')
PE
  yes_ 'the perturbed render keeps every numeral but renders no table' \
       "$(python3 -c "import pathlib,sys;t=pathlib.Path(sys.argv[1]).read_text();print('yes' if ('<td>' not in t and '0.5499' in t and 'eta_th' in t) else '')" "$TMP/render_pipe.html")"
  out="$TMP/render.out"; r=0
  python3 "$RGCHK" --verify-live --live-file "$TMP/render_pipe.html" >"$out" 2>&1 || r=$?
  yes_ 'the live arm rejects a served page that renders no table' \
       "$([ "$r" = 1 ] && grep -q '^radio_docs_check: LIVE-DRIFT the served page renders no table rows' "$out" && printf yes || printf no)"
  yes_ 'the live arm accepts the real render of the committed page (control is sound)' "$([ "$r0" = 0 ] && printf yes || printf no)"
fi

# ----------------------------------------- mutant: block glued under its BEGIN marker
if [ "$MODE" = glue ]; then
  # The defect this leg was written for: the bytes between the markers stay identical, so every
  # numeral check is green, yet kramdown publishes the band-atlas table as a literal pipe
  # paragraph - the numerals reach the page and no reader gets them as a table. --check has to
  # refuse the wrapping, not only the content.
  mkdir -p "$TMP/g" && cp -a "$DOCS" "$TMP/g/docs"
  tgt="$TMP/g/docs/radio-guppi.md"
  r0=0; python3 "$RGCHK" --check >/dev/null 2>&1 || r0=$?
  python3 - "$tgt" <<'PE' || { echo "glue mutant: nothing to perturb"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import pathlib, sys
p = pathlib.Path(sys.argv[1]); t = p.read_text()
old = '<!-- BEGIN GENERATED: radio-multiband -->\n\n'
if t.count(old) != 1:
    sys.exit('the block is not wrapped with a blank line, nothing to glue')
p.write_text(t.replace(old, '<!-- BEGIN GENERATED: radio-multiband -->\n', 1))
PE
  yes_ 'gluing the block under its marker changed the page' "$([ "$(sha "$tgt")" != "$(sha "$DOCS/radio-guppi.md")" ] && printf yes || printf no)"
  out="$TMP/glue.out"; r=0; python3 "$RGCHK" --docs "$TMP/g/docs" --check >"$out" 2>&1 || r=$?
  yes_ 'the radio check rejects a block glued under its marker' \
       "$([ "$r" = 1 ] && grep -q '^STALE spacing' "$out" && printf yes || printf no)"
  yes_ 'the radio check accepts the committed wrapping (control is sound)' "$([ "$r0" = 0 ] && printf yes || printf no)"
fi

# ------------------------------------------------------------- radio maintenance
if [ "$MODE" = radio-sync ]; then
  [ -d "$RGLIVE/receipts" ] || { echo "sync-radio: no live radio campaign at $RGLIVE"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 1; }
  # Re-vendor receipts and figures, splice the re-derived table, then prove the page is
  # current again. The only arm allowed to write docs/radio-guppi.md and the radio vendor tree.
  yes_ 'radio sync ran'                             "$(yesrc python3 "$RGCHK" --sync)"
  yes_ 'synced radio snapshot == live snapshot' \
       "$([ "$(for f in "$RGLIVE"/receipts/gbt_multiband_*.json; do sha "$f"; done | sha256sum)" = \
             "$(for f in "$RGVEND"/receipts/gbt_multiband_*.json; do sha "$f"; done | sha256sum)" ] && printf yes || printf no)"
  yes_ 'published radio figures == live figures' \
       "$([ "$(for f in $RGFIGS; do sha "$RGLIVE/docs/radio_guppi/assets/$f"; done | sha256sum)" = \
             "$(for f in $RGFIGS; do sha "docs/assets/$f"; done | sha256sum)" ] && printf yes || printf no)"
  yes_ 're-pinned radio SHA256SUMS covers every shipped file' \
       "$([ "$(cd "$RGVEND" && find . -type f ! -name 'SHA256SUMS' | wc -l)" = "$(wc -l < "$RGSUMS")" ] && printf yes || printf no)"
  yes_ 'radio page current after sync (radio_docs_check --check)' "$(yesrc python3 "$RGCHK" --check)"
  site_currency
fi

# --------------------------------------- mutant: RRAT pilot derived artifacts go stale
# Three artifacts, one receipt source. Each arm perturbs exactly one of them in a copy of docs/
# and requires the same check to refuse it while still accepting the committed files, so a
# rejection can only be attributed to the perturbation and never to a broken reference.
rrat_mutant () { # rrat_mutant <artifact label> <fragment the refusal must name>
  mkdir -p "$TMP/q" && cp -a "$DOCS" "$TMP/q/docs"
  python3 "$TMP/perturb.py" "$TMP/q/docs" \
    || { echo "rrat mutant: nothing to perturb"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  local out="$TMP/rrat.out" r=0
  python3 "$RRGEN" --docs "$TMP/q/docs" --check >"$out" 2>&1 || r=$?
  yes_ "rrat check refuses a perturbed $1" \
       "$([ "$r" = 1 ] && grep -qF "stale: $2" "$out" && printf yes || printf no)"
  yes_ 'rrat check accepts the committed artifacts (control is sound)' \
       "$(yesrc python3 "$RRGEN" --check)"
}
if [ "$MODE" = rrat ]; then
  cat > "$TMP/perturb.py" <<'PX'
import pathlib, sys
p = pathlib.Path(sys.argv[1]) / "radio-rrat.md"
t = p.read_text()
b = t.index("<!-- BEGIN GENERATED: rrat-facts -->")
e = t.index("<!-- END GENERATED: rrat-facts -->")
seg = t[b:e].replace("0.5896", "0.5897", 1)
if seg == t[b:e]:
    sys.exit("no numeral perturbed")
p.write_text(t[:b] + seg + t[e:])
PX
  rrat_mutant 'page numeral' 'radio-rrat.md differs'
fi
if [ "$MODE" = rratregion ]; then
  cat > "$TMP/perturb.py" <<'PX'
import pathlib, sys
p = pathlib.Path(sys.argv[1]) / "projects.md"
t = p.read_text()
b = t.index("<!-- BEGIN GENERATED: rrat-entry -->")
e = t.index("<!-- END GENERATED: rrat-entry -->")
seg = t[b:e].replace("514024448", "514024449", 1)
if seg == t[b:e]:
    sys.exit("no numeral perturbed")
p.write_text(t[:b] + seg + t[e:])
PX
  rrat_mutant 'projects.md region' 'projects.md'
fi
if [ "$MODE" = rratllms ]; then
  cat > "$TMP/perturb.py" <<'PX'
import pathlib, sys
p = pathlib.Path(sys.argv[1]) / "llms.txt"
lines = p.read_text().split("\n")
hit = [i for i, ln in enumerate(lines) if "radio-rrat.html" in ln]
if len(hit) != 1:
    sys.exit("rrat index line not unique")
i = hit[0]
if "0.5896" not in lines[i]:
    sys.exit("no numeral on the index line")
lines[i] = lines[i].replace("0.5896", "0.5897", 1)
p.write_text("\n".join(lines))
PX
  rrat_mutant 'llms.txt index line' 'llms.txt entry differs'
fi

# --------------------------------------------- mutant: vendored rrat snapshot drifted
# The snapshot is the page's only evidence. A receipt whose bytes differ from the pinned digests
# must be refused before a single value is read from it, so the perturbation stays valid JSON and
# only the digest guard can fire.
if [ "$MODE" = rratvendor ]; then
  mkdir -p "$TMP/v" && cp -a "$RRVEND" "$TMP/v/rrat_pilot"
  python3 - "$TMP/v/rrat_pilot/run/rrat_pilot_receipt.json" <<'PX' \
    || { echo "rrat vendor mutant: nothing to perturb"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import json, pathlib, sys
p = pathlib.Path(sys.argv[1])
d = json.loads(p.read_text())
if "date" not in d:
    sys.exit("unexpected receipt shape")
d["date"] = "2001-01-01"
p.write_text(json.dumps(d, indent=2, sort_keys=True, allow_nan=False) + "\n")
PX
  out="$TMP/vend.out"; r=0
  python3 "$RRGEN" --verify-vendor --vendor-root "$TMP/v/rrat_pilot" >"$out" 2>&1 || r=$?
  yes_ 'verify-vendor refuses a receipt whose bytes drifted' \
       "$([ "$r" = 1 ] && grep -q 'VENDOR-HASH-DRIFT run/rrat_pilot_receipt.json' "$out" && printf yes || printf no)"
  mkdir -p "$TMP/vok" && cp -a "$RRVEND" "$TMP/vok/rrat_pilot"
  yes_ 'verify-vendor accepts an untouched copy of the snapshot (control is sound)' \
       "$(yesrc python3 "$RRGEN" --verify-vendor --vendor-root "$TMP/vok/rrat_pilot")"
fi

# ------------------------------------------------ mutant: vendored pin names the wrong thing
# SHA256SUMS is re-pinned inside the copy after pin.json is rewritten, so the refusal can only come
# from a pin guard and never from the hash guard that runs before it. Two pin guards exist: the
# tree digest, gradeable offline, and the campaign HEAD, gradeable only against the live campaign
# (which is not on every box, so absence prints INFO instead of passing or failing).
rrat_repin () { # rrat_repin <pin.json> <key> <value>: rewrite one pin field, re-pin the sums
  python3 - "$1" "$2" "$3" <<'PX'
import hashlib, json, pathlib, sys
pin, key, val = map(str, sys.argv[1:4])
p = pathlib.Path(pin)
d = json.loads(p.read_text())
if d.get(key) == val:
    sys.exit("pin already holds the mutant value")
d[key] = val
p.write_text(json.dumps(d, indent=2, sort_keys=True, allow_nan=False) + "\n")
root = p.parent
rows = sorted(str(q.relative_to(root)) for q in root.rglob("*")
              if q.is_file() and q.name != "SHA256SUMS")
(root / "SHA256SUMS").write_text("".join(
    "%s  %s\n" % (hashlib.sha256((root / r).read_bytes()).hexdigest(), r) for r in rows))
PX
}
if [ "$MODE" = rratpin ]; then
  ZEROS=$(printf '0%.0s' $(seq 64))
  mkdir -p "$TMP/p" && cp -a "$RRVEND" "$TMP/p/rrat_pilot"
  rrat_repin "$TMP/p/rrat_pilot/pin.json" tree_digest "$ZEROS" \
    || { echo "rrat pin mutant: nothing to perturb"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  out="$TMP/pin.out"; r=0
  python3 "$RRGEN" --verify-vendor --vendor-root "$TMP/p/rrat_pilot" >"$out" 2>&1 || r=$?
  yes_ 'verify-vendor refuses a pin whose tree digest the snapshot contradicts' \
       "$([ "$r" = 1 ] && grep -q 'does not match the vendored run tree' "$out" && printf yes || printf no)"
  mkdir -p "$TMP/pok" && cp -a "$RRVEND" "$TMP/pok/rrat_pilot"
  yes_ 'verify-vendor accepts the committed pin (control is sound)' \
       "$(yesrc python3 "$RRGEN" --verify-vendor --vendor-root "$TMP/pok/rrat_pilot")"
  # The HEAD leg needs a repository that holds the pinned commit and heads a different one. The
  # real campaign has one commit, so the fixture is a two-commit throwaway repo: pinning its first
  # commit while it heads the second is exactly "the page describes a commit the campaign no longer
  # holds", and it does not depend on how deep the real campaign's history is.
  fix=$(mktemp -d)/camp; gcfg=(-c user.email=gate@invalid -c user.name=gate -c commit.gpgsign=false)
  pinned=
  if git init -q "$fix" >/dev/null 2>&1 \
     && git -C "$fix" "${gcfg[@]}" commit -q --allow-empty -m sealed >/dev/null 2>&1 \
     && pinned=$(git -C "$fix" rev-parse --verify -q 'HEAD^{commit}') && [ -n "$pinned" ] \
     && git -C "$fix" "${gcfg[@]}" commit -q --allow-empty -m moved >/dev/null 2>&1; then
    mkdir -p "$TMP/ph" && cp -a "$RRVEND" "$TMP/ph/rrat_pilot"
    rrat_repin "$TMP/ph/rrat_pilot/pin.json" commit "$pinned" \
      || { echo "rrat pin mutant: nothing to perturb"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
    outh="$TMP/pin-head.out"; rh=0
    python3 "$RRGEN" --verify-vendor --vendor-root "$TMP/ph/rrat_pilot" --live-rrat "$fix" >"$outh" 2>&1 || rh=$?
    yes_ 'verify-vendor refuses a pin naming a commit the campaign no longer heads' \
         "$([ "$rh" = 1 ] && grep -q 'PIN-STALE' "$outh" && printf yes || printf no)"
  else
    printf 'INFO git unavailable here: pin-vs-HEAD refusal not graded\n'
  fi
fi

# ------------------------------------------- mutant: served rrat page drifted from the receipts
if [ "$MODE" = rratfact ]; then
  mkdir -p "$TMP/f"
  python3 - "$DOCS/radio-rrat.md" "$TMP/f/page.md" <<'PX' \
    || { echo "rrat fact mutant: nothing to perturb"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import pathlib, sys
src, dst = map(pathlib.Path, sys.argv[1:3])
t = src.read_text()
if 'data-fact="vela_dm_peak">68.5<' not in t:
    sys.exit("anchor fact not found")
dst.write_text(t.replace('data-fact="vela_dm_peak">68.5<', 'data-fact="vela_dm_peak">68.4<', 1))
PX
  out="$TMP/fact.out"; r=0
  python3 "$RRGEN" --live-file "$TMP/f/page.md" >"$out" 2>&1 || r=$?
  yes_ 'live-file check names the drifted fact by id' \
       "$([ "$r" = 1 ] && grep -q 'FACTS-DRIFT' "$out" && grep -q 'vela_dm_peak' "$out" && printf yes || printf no)"
  yes_ 'live-file check accepts the committed page (control is sound)' \
       "$(yesrc python3 "$RRGEN" --live-file "$DOCS/radio-rrat.md")"
fi

# ------------------------------------------------------- rrat snapshot maintenance (--sync-rrat)
# The only arm that writes the snapshot. --vendor refuses a dirty source tree and re-pins both the
# per-file digests and the tree digest itself, so the arm is just that call plus the re-splice of
# the three artifacts derived from the new snapshot.
if [ "$MODE" = rratsync ]; then
  for need in "$RRlive/.git" "$RRFT" "$RRMD"; do
    [ -e "$need" ] || { echo "sync-rrat: missing $need"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  done
  python3 "$RRGEN" --vendor "$RRVEND" --live-rrat "$RRlive" --live-ft "$RRFT" --live-mdwarf "$RRMD" \
    || { echo "sync-rrat: --vendor refused"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  yes_ 'freshly vendored snapshot verifies against its own digests and pin' \
       "$(yesrc python3 "$RRGEN" --verify-vendor --live-rrat "$RRlive" --live-ft "$RRFT" --live-mdwarf "$RRMD")"
  python3 "$RRGEN" \
    || { echo "sync-rrat: re-splice failed"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  python3 src/tools/bundle_docs.py >/dev/null \
    || { echo "sync-rrat: bundle rebuild failed"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  yes_ 'derived artifacts current after the re-vendor' "$(yesrc python3 "$RRGEN" --check)"
  echo "    commit harness/vendor/rrat_pilot and the re-spliced docs/ artifacts"
  site_currency
fi

# ------------------------------------- mdwarf pilot mutant controls (--mutant-*-mdwarf)
# docs/radio-mdwarf.md, its docs/projects.md region and its docs/llms.txt line come off ONE sealed
# receipt set, and the campaign tree is not version-controlled. Every arm mutates a copy, so the
# committed snapshot and pages are never touched, and every arm ends by re-grading the intact
# artifact: a guard that refuses everything for the wrong reason certifies nothing.
mkguard() {  # mkguard <arm> : a writable copy of the three derived artifacts, freshly generated
  TMPM="$(mktemp -d)"; trap 'rm -rf "$TMPM"' EXIT
  mkdir -p "$TMPM/r"
  cp "$DOCS"/*.md "$DOCS"/llms*.txt "$TMPM/r/"
  python3 "$MDGEN" --docs "$TMPM/r" --sync-mdwarf >/dev/null \
    || { echo "${1:-mdwarf}: generation into the copy failed"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
}

if [ "$MODE" = mdwarf ]; then
  mkguard mdwarf
  grep -q 'data-fact="npz_bytes">94377550<' "$TMPM/r/radio-mdwarf.md" \
    || { echo "mdwarf mutant: nothing to perturb"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  sed -i 's/data-fact="npz_bytes">94377550</data-fact="npz_bytes">94377551</' "$TMPM/r/radio-mdwarf.md"
  yes=no
  out="$(python3 "$MDGEN" --docs "$TMPM/r" --check 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"radio-mdwarf.md differs"* ]] && yes=yes || yes=no
  yes_ 'mdwarf_docs_gen --check refuses a published numeral the receipts do not carry' "$yes"
  yes=no
  out="$(python3 "$MDGEN" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"current"* ]] && yes=yes || yes=no
  yes_ 'control: the committed page, region and index line are accepted' "$yes"
fi

if [ "$MODE" = mdwarfregion ]; then
  mkguard mdwarfregion
  python3 - "$TMPM/r/projects.md" <<'PY' || { echo "mdwarf region mutant: nothing to perturb"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import pathlib, sys
p = pathlib.Path(sys.argv[1]); t = p.read_text()
b, e = '<!-- BEGIN GENERATED: mdwarf-entry -->', '<!-- END GENERATED: mdwarf-entry -->'
i, j = t.index(b), t.index(e)
body = t[i:j].replace('392 nominal', '393 nominal', 1)
if body == t[i:j]:
    sys.exit(1)
p.write_text(t[:i] + body + t[j:], encoding='utf-8')
PY
  yes=no
  out="$(python3 "$MDGEN" --docs "$TMPM/r" --check 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"projects.md"* ]] && yes=yes || yes=no
  yes_ 'mdwarf_docs_gen --check refuses a drifted projects.md region while the page is clean' "$yes"
  mkguard mdwarfregion-control
  yes=no
  out="$(python3 "$MDGEN" --docs "$TMPM/r" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"current"* ]] && yes=yes || yes=no
  yes_ 'control: the same generator accepts the intact region' "$yes"
fi

if [ "$MODE" = mdwarllms ]; then
  mkguard mdwarllms
  sed -i 's/392 nominal 5-sigma/393 nominal 5-sigma/' "$TMPM/r/llms.txt"
  grep -q '393 nominal 5-sigma' "$TMPM/r/llms.txt" \
    || { echo "mdwarf llms mutant: nothing to perturb"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  yes=no
  out="$(python3 "$MDGEN" --docs "$TMPM/r" --check 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"llms.txt entry differs"* ]] && yes=yes || yes=no
  yes_ 'mdwarf_docs_gen --check refuses an agent index line the receipts do not carry' "$yes"
  mkguard mdwarllms-control
  yes=no
  out="$(python3 "$MDGEN" --docs "$TMPM/r" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"current"* ]] && yes=yes || yes=no
  yes_ 'control: the freshly generated index line is accepted' "$yes"
fi

if [ "$MODE" = mdwarfvendor ]; then
  [ -d "$MDLIVE" ] || { echo "mutant-vendor-drift-mdwarf: no live campaign at $MDLIVE"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  TMPM="$(mktemp -d)"; trap 'rm -rf "$TMPM"' EXIT
  cp -a "$MDVEND" "$TMPM/r"
  python3 - "$TMPM/r/run/mdwarf_pilot_receipt.json" <<'PY' || { echo "mdwarf vendor mutant: nothing to perturb"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import pathlib, sys
p = pathlib.Path(sys.argv[1]); t = p.read_text()
old, new = '"bytes_downloaded_this_run": 0', '"bytes_downloaded_this_run": 1'
if t.count(old) != 1:
    sys.exit(1)
p.write_text(t.replace(old, new, 1), encoding='utf-8')
PY
  yes=no
  out="$(python3 "$MDGEN" --verify-vendor --vendor-root "$TMPM/r" --live-mdwarf "$MDLIVE" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"VENDOR-PIN-STALE"* ]] && yes=yes || yes=no
  yes_ 'mdwarf_docs_gen --verify-vendor refuses a snapshot whose sealed receipt bytes drifted' "$yes"
  yes=no
  out="$(python3 "$MDGEN" --verify-vendor --live-mdwarf "$MDLIVE" 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"passed"* ]] && yes=yes || yes=no
  yes_ 'control: the untouched snapshot is accepted' "$yes"
fi

if [ "$MODE" = mdwarfpin ]; then
  [ -d "$MDLIVE" ] || { echo "mutant-pin-stale-mdwarf: no live campaign at $MDLIVE"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  TMPM="$(mktemp -d)"; trap 'rm -rf "$TMPM"' EXIT
  # (a) the receipt bytes stay intact and SHA256SUMS still hashes them, so only a pin guard can
  # fire: the refusal must name the digest the pin contradicts.
  cp -a "$MDVEND" "$TMPM/r"
  python3 - "$TMPM/r/pin.json" <<'PY' || { echo "mdwarf pin mutant: no digest to rewrite"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import json, pathlib, sys
p = pathlib.Path(sys.argv[1]); pin = json.loads(p.read_text())
pin['tree_digest'] = 'deadbeef' + pin['tree_digest'][8:]
p.write_text(json.dumps(pin, indent=2, sort_keys=True) + '\n', encoding='utf-8')
PY
  yes=no
  out="$(python3 "$MDGEN" --verify-vendor --vendor-root "$TMPM/r" --live-mdwarf "$MDLIVE" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"VENDOR-PIN-STALE"* ]] && yes=yes || yes=no
  yes_ 'mdwarf_docs_gen --verify-vendor refuses a snapshot whose pin contradicts its digest' "$yes"
  # (b) the pin is the only artifact naming the scaffold whose docs these are, so a commit that
  # cannot be resolved here must stop the read rather than publish an unattributable page.
  cp -a "$MDVEND" "$TMPM/r2"
  python3 - "$TMPM/r2/pin.json" <<'PY' || { echo "mdwarf pin mutant: no commit to rewrite"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import json, pathlib, sys
p = pathlib.Path(sys.argv[1]); pin = json.loads(p.read_text())
pin['commit'] = 'f' * 40
p.write_text(json.dumps(pin, indent=2, sort_keys=True) + '\n', encoding='utf-8')
PY
  yes=no
  out="$(python3 "$MDGEN" --verify-vendor --vendor-root "$TMPM/r2" --live-mdwarf "$MDLIVE" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"is not in this repository"* ]] && yes=yes || yes=no
  yes_ 'mdwarf_docs_gen --verify-vendor refuses a pin commit this repository does not hold' "$yes"
  yes=no
  out="$(python3 "$MDGEN" --verify-vendor --live-mdwarf "$MDLIVE" 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"passed"* ]] && yes=yes || yes=no
  yes_ 'control: the committed pin resolves and matches its digest' "$yes"
fi

if [ "$MODE" = mdwarffact ]; then
  mkguard mdwarffact
  sed -i 's/data-fact="npz_bytes">94377550</data-fact="npz_bytes">94377551</' "$TMPM/r/radio-mdwarf.md"
  grep -q '94377551' "$TMPM/r/radio-mdwarf.md" \
    || { echo "mdwarf fact mutant: nothing to perturb"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  yes=no
  out="$(python3 "$MDGEN" --live-file "$TMPM/r/radio-mdwarf.md" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"FACT-DRIFT"* && "$out" == *npz_bytes* ]] && yes=yes || yes=no
  yes_ 'mdwarf_docs_gen --live-file names the fact a drifted served page contradicts' "$yes"
  yes=no
  out="$(python3 "$MDGEN" --live-file "$DOCS/radio-mdwarf.md" 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"FACTS-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed page reports every fact re-derived' "$yes"
fi

if [ "$MODE" = mdwarfblind ]; then
  mkguard mdwarfblind
  python3 - "$TMPM/r/radio-mdwarf.md" <<'PY' || { echo "mdwarf blind mutant: no fact spans to strip"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import pathlib, re, sys
p = pathlib.Path(sys.argv[1]); t = p.read_text()
t2, k = re.subn(r'data-fact="[A-Za-z0-9_]+">', '', t)
if k < 100 or t2 == t:
    sys.exit(1)
p.write_text(t2, encoding='utf-8')
PY
  yes=no
  out="$(python3 "$MDGEN" --live-file "$TMPM/r/radio-mdwarf.md" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"LIVE-DRIFT"* && "$out" == *"fact rows"* ]] && yes=yes || yes=no
  yes_ 'mdwarf_docs_gen --live-file refuses a page whose numerals name no receipt' "$yes"
  yes=no
  out="$(python3 "$MDGEN" --live-file "$DOCS/radio-mdwarf.md" 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"FACTS-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed page states which receipt owns each numeral' "$yes"
fi

if [ "$MODE" = mdwarfmarker ]; then
  mkguard mdwarfmarker
  python3 - "$TMPM/r/projects.md" <<'PY' || { echo "mdwarf marker mutant: no marker pair to strip"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import pathlib, sys
p = pathlib.Path(sys.argv[1]); t = p.read_text()
b, e = '<!-- BEGIN GENERATED: mdwarf-entry -->', '<!-- END GENERATED: mdwarf-entry -->'
if t.count(b) != 1 or t.count(e) != 1:
    sys.exit(1)
i, j = t.index(b), t.index(e) + len(e)
p.write_text(t[:i] + t[i:j].replace(b, '').replace(e, '') + t[j:], encoding='utf-8')
PY
  grep -q '392 nominal' "$TMPM/r/projects.md" \
    || { echo "mdwarf marker mutant: the region numerals vanished, not just the markers"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  yes=no
  out="$(python3 "$MDGEN" --docs "$TMPM/r" --check 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"projects.md"* && "$out" == *"marker pair"* ]] && yes=yes || yes=no
  yes_ 'mdwarf_docs_gen --check refuses a projects.md region whose receipt ownership was stripped' "$yes"
  mkguard mdwarfmarker-control
  yes=no
  out="$(python3 "$MDGEN" --docs "$TMPM/r" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"current"* ]] && yes=yes || yes=no
  yes_ 'control: the marked region is accepted' "$yes"
fi

if [ "$MODE" = mdwarfsync ]; then
  [ -d "$MDLIVE" ] || { echo "sync-mdwarf: no live campaign at $MDLIVE"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  python3 "$MDGEN" --vendor --live-mdwarf "$MDLIVE" >/dev/null \
    || { echo "sync-mdwarf: --vendor refused"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  yes_ 'freshly vendored mdwarf snapshot verifies against its own digests and pin' \
       "$(yesrc python3 "$MDGEN" --verify-vendor --live-mdwarf "$MDLIVE")"
  python3 "$MDGEN" --sync-mdwarf >/dev/null \
    || { echo "sync-mdwarf: re-splice failed"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  python3 src/tools/bundle_docs.py >/dev/null \
    || { echo "sync-mdwarf: bundle rebuild failed"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  yes_ 'derived mdwarf artifacts current after the re-vendor' "$(yesrc python3 "$MDGEN" --check)"
  site_currency
  echo " commit harness/vendor/mdwarf_flares and the re-spliced docs/ artifacts"
fi

if [ "$MODE" = scintsync ]; then
  [ -d "$SLIVE/run/scint-pilot-2026-12-18" ] \
    || { echo "sync-scint: no live pilot at $SLIVE"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  python3 "$SGEN" --sync-scint >/dev/null \
    || { echo "sync-scint: sync refused"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  python3 src/tools/bundle_docs.py >/dev/null \
    || { echo "sync-scint: bundle rebuild failed"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  yes_ 'freshly vendored scint snapshot verifies against digests, pin and live sources' \
       "$(yesrc python3 "$SGEN" --verify-vendor --live-scint "$SLIVE" --logs "$SLOGS")"
  yes_ 'derived scint artifacts current after the re-vendor' "$(yesrc python3 "$SGEN" --check)"
  site_currency
  echo " commit harness/vendor/scint_arcs_pilot and the re-spliced docs/ artifacts"
fi


# --------------------------- scintillation-arc pilot mutant controls (--mutant-*-scint)
# docs/radio-scint.md, its projects.md region, its llms.txt line and its three figures come off
# ONE vendored scintillation snapshot. Nine arms, each fired by its perturbation and kept green
# by its untouched control.
sciguard() {  # writable copy of the derived artifacts + figures, graded off the REAL snapshot
  TMPS="$(mktemp -d)"; trap 'rm -rf "$TMPS"' EXIT
  mkdir -p "$TMPS/r/assets"
  cp "$DOCS"/*.md "$DOCS"/llms*.txt "$TMPS/r/"
  cp "$DOCS"/assets/scint_*.png "$TMPS/r/assets/"
}
scipatch() {  # scipatch <fact-id> <file>: bump the last digit of that fact's published value
  python3 - "$1" "$2" <<'PY' || { echo "scint mutant: fact $1 absent, nothing to perturb"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import pathlib, re, sys
f = pathlib.Path(sys.argv[2]); t = f.read_text()
m = re.search(r'<!--fact:' + re.escape(sys.argv[1]) + r'-->[^<]*<!--/fact-->', t)
if not m:
    raise SystemExit(1)
v = m.group(0).split('-->')[1].split('<!--')[0]
nv = v[:-1] + ('8' if v[-1] != '8' else '9')
out = m.group(0).replace('>' + v + '<', '>' + nv + '<')
if out == m.group(0):
    raise SystemExit(1)
f.write_text(t[:m.start()] + out + t[m.end():])
PY
}
scicopy() {  # writable copy of the vendored snapshot itself
  TMPS="$(mktemp -d)"; trap 'rm -rf "$TMPS"' EXIT
  cp -r "$SVEND" "$TMPS/v"
}
if [ "$MODE" = scint ]; then
  sciguard
  scipatch l1a_z "$TMPS/r/radio-scint.md"
  yes=no
  out="$(python3 "$SGEN" --docs "$TMPS/r" --check 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"radio-scint.md does not match"* ]] && yes=yes || yes=no
  yes_ 'scint_docs_gen --check refuses a published numeral the receipts do not carry' "$yes"
  yes=no
  out="$(python3 "$SGEN" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"CHECK PASS"* ]] && yes=yes || yes=no
  yes_ 'control: the committed scint page, region, line and figures are accepted' "$yes"
fi
if [ "$MODE" = scintfact ]; then
  sciguard
  scipatch l1a_gate "$TMPS/r/radio-scint.md"
  yes=no
  out="$(python3 "$SGEN" --docs "$TMPS/r" --check 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"radio-scint.md does not match"* ]] && yes=yes || yes=no
  yes_ 'scint_docs_gen refuses a table fact re-pinned to a value the gate receipt lacks' "$yes"
  yes=no
  out="$(python3 "$SGEN" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"CHECK PASS"* ]] && yes=yes || yes=no
  yes_ 'control: the committed table facts match their receipt bindings' "$yes"
fi
if [ "$MODE" = scintblind ]; then
  sciguard
  python3 - "$TMPS/r/radio-scint.md" <<'PY' || { echo "scint mutant: no fact spans to strip"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import pathlib, re, sys
f = pathlib.Path(sys.argv[1]); t = f.read_text()
t2 = re.sub(r'<!--/?fact:[A-Za-z0-9_]+-->', '', t)
if t2 == t:
    raise SystemExit(1)
f.write_text(t2)
PY
  yes=no
  out="$(python3 "$SGEN" --docs "$TMPS/r" --check 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"radio-scint.md does not match"* ]] && yes=yes || yes=no
  yes_ 'scint_docs_gen refuses a page stripped of its fact bindings' "$yes"
  yes=no
  out="$(python3 "$SGEN" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"CHECK PASS"* ]] && yes=yes || yes=no
  yes_ 'control: the committed page carries every fact span regeneration emits' "$yes"
fi
if [ "$MODE" = scintregion ]; then
  sciguard
  grep -q 'GENERATED: scint-entry' "$TMPS/r/projects.md" \
    || { echo "scint mutant: no projects.md region"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  python3 - "$TMPS/r/projects.md" <<'PY' || { echo "scint mutant: region has no numeral to perturb"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import pathlib, re, sys
f = pathlib.Path(sys.argv[1]); t = f.read_text()
m = re.search(r'(BEGIN GENERATED: scint-entry -->\n.*?)([0-9]+\.[0-9])', t, re.S)
if not m:
    raise SystemExit(1)
v = m.group(2); nv = v[:-1] + ('8' if v[-1] != '8' else '9')
f.write_text(t[:m.start(2)] + nv + t[m.end(2):])
PY
  yes=no
  out="$(python3 "$SGEN" --docs "$TMPS/r" --check 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"projects.md scint region stale"* ]] && yes=yes || yes=no
  yes_ 'scint_docs_gen refuses a projects.md region whose numerals drifted from the snapshot' "$yes"
  yes=no
  out="$(python3 "$SGEN" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"CHECK PASS"* ]] && yes=yes || yes=no
  yes_ 'control: the committed projects.md scint region matches regeneration' "$yes"
fi
if [ "$MODE" = scintllms ]; then
  sciguard
  python3 - "$TMPS/r/llms.txt" <<'PY' || { echo "scint mutant: llms line has no numeral"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import pathlib, re, sys
f = pathlib.Path(sys.argv[1]); lines = f.read_text().split('\n')
for i, ln in enumerate(lines):
    if ln.startswith('- [Interstellar Scintillation Arc Pilot]('):
        m = re.search(r'([0-9]+\.[0-9])', ln)
        if not m:
            raise SystemExit(1)
        v = m.group(1); nv = v[:-1] + ('8' if v[-1] != '8' else '9')
        lines[i] = ln[:m.start(1)] + nv + ln[m.end(1):]
        f.write_text('\n'.join(lines))
        raise SystemExit(0)
raise SystemExit(1)
PY
  yes=no
  out="$(python3 "$SGEN" --docs "$TMPS/r" --check 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"llms.txt scint line stale"* ]] && yes=yes || yes=no
  yes_ 'scint_docs_gen refuses an llms.txt line whose summary numeral drifted' "$yes"
  yes=no
  out="$(python3 "$SGEN" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"CHECK PASS"* ]] && yes=yes || yes=no
  yes_ 'control: the committed llms.txt scint line matches the snapshot summary' "$yes"
fi
if [ "$MODE" = scintmarker ]; then
  sciguard
  sed -i '/GENERATED: scint-entry/d' "$TMPS/r/projects.md"
  yes=no
  out="$(python3 "$SGEN" --docs "$TMPS/r" --check 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"projects.md scint region stale"* ]] && yes=yes || yes=no
  yes_ 'scint_docs_gen refuses a projects.md whose scint region markers are gone' "$yes"
  yes=no
  out="$(python3 "$SGEN" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"CHECK PASS"* ]] && yes=yes || yes=no
  yes_ 'control: the committed markers bracket exactly the regenerated region body' "$yes"
fi
if [ "$MODE" = scintvendor ]; then
  scicopy
  python3 - "$TMPS/v/run/leg2_j1057.json" <<'PY' || { echo "scint mutant: no z_max to flip"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import pathlib, re, sys
f = pathlib.Path(sys.argv[1]); t = f.read_text()
m = re.search(r'("z_max": )([0-9.]+)', t)
if not m:
    raise SystemExit(1)
f.write_text(t[:m.start(2)] + str(float(m.group(2)) + 1.0) + t[m.end(2):])
PY
  yes=no
  out="$(python3 "$SGEN" --vendor-root "$TMPS/v" --verify-vendor --live-scint "$SLIVE" --logs "$SLOGS" 2>&1)"; rc=$?
  # The perturbed receipt is contradicted by the live pilot when one is on this box, and by
  # the snapshot's own pin and hashes when it is not, so the arm's claim is graded either
  # way; a pristine copy carries none of the three markers, which is what keeps it honest.
  [ $rc -ne 0 ] && [[ "$out" == *"VENDOR-DRIFT"* || "$out" == *"PIN-DRIFT"* || "$out" == *"SUMS-DRIFT"* ]] && yes=yes || yes=no
  yes_ 'scint_docs_gen --verify-vendor refuses a snapshot whose receipt contradicts the live pilot, its pin or its sums' "$yes"
  if scihost; then
    yes=no
    out="$(python3 "$SGEN" --verify-vendor --live-scint "$SLIVE" --logs "$SLOGS" 2>&1)"; rc=$?
    [ $rc -eq 0 ] && [[ "$out" == *"VERIFY PASS"* ]] && yes=yes || yes=no
    yes_ 'control: the committed snapshot byte-matches the live pilot' "$yes"
  else
    printf 'INFO live scint pilot or log dir absent: snapshot-vs-live parity control not graded\n'
  fi
fi
if [ "$MODE" = scintpin ]; then
  scicopy
  python3 - "$TMPS/v/pin.json" <<'PY' || { echo "scint mutant: no pin tree digest to rewrite"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import json, pathlib, sys
f = pathlib.Path(sys.argv[1]); d = json.loads(f.read_text())
t = d.get('tree_digest') or ''
if len(t) != 64:
    raise SystemExit(1)
d['tree_digest'] = ('0' if t[0] != '0' else '1') + t[1:]
f.write_text(json.dumps(d, indent=1, sort_keys=True, allow_nan=False) + '\n')
PY
  yes=no
  out="$(python3 "$SGEN" --vendor-root "$TMPS/v" --verify-vendor --live-scint "$SLIVE" --logs "$SLOGS" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"PIN-DRIFT"* ]] && yes=yes || yes=no
  yes_ 'scint_docs_gen refuses a snapshot whose pin contradicts the tree it vouches for' "$yes"
  yes=no
  out="$(python3 "$SGEN" --verify-vendor --live-scint "$SLIVE" --logs "$SLOGS" 2>&1)"; rc=$?
  # Snapshot-internal claim: graded with or without the live peer, and only for the absence
  # of its own marker. rc 3 means the host is gone, which cannot excuse PIN-DRIFT.
  { [ $rc -eq 0 ] || [ $rc -eq 3 ]; } && [[ "$out" != *"PIN-DRIFT"* ]] && yes=yes || yes=no
  yes_ 'control: the committed pin matches its vendored tree' "$yes"
fi
if [ "$MODE" = scintfig ]; then
  scicopy
  python3 - "$TMPS/v/pin.json" <<'PY' || { echo "scint mutant: no pinned figure digest"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import json, pathlib, sys
f = pathlib.Path(sys.argv[1]); d = json.loads(f.read_text())
figs = d.get('figures') or {}
if not figs:
    raise SystemExit(1)
k = sorted(figs)[0]
h = figs[k]['sha256']
figs[k]['sha256'] = ('0' if h[0] != '0' else '1') + h[1:]
f.write_text(json.dumps(d, indent=1, sort_keys=True, allow_nan=False) + '\n')
PY
  yes=no
  out="$(python3 "$SGEN" --vendor-root "$TMPS/v" --verify-vendor --live-scint "$SLIVE" --logs "$SLOGS" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"FIGURE-DRIFT"* ]] && yes=yes || yes=no
  yes_ 'scint_docs_gen refuses a pin whose figure digest contradicts the served PNG' "$yes"
  yes=no
  out="$(python3 "$SGEN" --verify-vendor --live-scint "$SLIVE" --logs "$SLOGS" 2>&1)"; rc=$?
  # Snapshot-internal claim: graded with or without the live peer, and only for the absence
  # of its own marker. rc 3 means the host is gone, which cannot excuse FIGURE-DRIFT.
  { [ $rc -eq 0 ] || [ $rc -eq 3 ]; } && [[ "$out" != *"FIGURE-DRIFT"* ]] && yes=yes || yes=no
  yes_ 'control: every served figure matches its pinned digest' "$yes"
fi

if [ "$MODE" = eucsync ]; then
  [ -d "$ELIVE/run/euclid-pilot-2026-12-18" ] \
    || { echo "sync-euclid: no live pilot at $ELIVE"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  python3 "$EGEN" --sync-euclid >/dev/null \
    || { echo "sync-euclid: sync refused"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  python3 src/tools/bundle_docs.py >/dev/null \
    || { echo "sync-euclid: bundle rebuild failed"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  yes_ 'freshly vendored euclid snapshot verifies against digests, pin and live sources' \
       "$(yesrc python3 "$EGEN" --verify-vendor --live-euclid "$ELIVE" --logs "$ELOGS")"
  yes_ 'derived euclid artifacts current after the re-vendor' "$(yesrc python3 "$EGEN" --check)"
  site_currency
  echo " commit harness/vendor/euclid_lenses_pilot and the re-spliced docs/ artifacts"
fi


# --------------------------- Euclid strong-lens pilot mutant controls (--mutant-*-euclid)
# docs/euclid-lenses.md, its projects.md region and its llms.txt line come off ONE vendored
# euclid pilot snapshot. Eight arms, each fired by its perturbation and kept green by its
# untouched control.
euguard() {  # writable copy of the derived artifacts, graded off the REAL snapshot
  TMPS="$(mktemp -d)"; trap 'rm -rf "$TMPS"' EXIT
  mkdir -p "$TMPS/r"
  cp "$DOCS"/*.md "$DOCS"/llms*.txt "$TMPS/r/"
}
eupatch() {  # eupatch <fact-id> <file>: bump the last digit of that fact's published value
  python3 - "$1" "$2" <<'PY' || { echo "euclid mutant: fact $1 absent, nothing to perturb"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import pathlib, re, sys
f = pathlib.Path(sys.argv[2]); t = f.read_text()
m = re.search(r'<!--fact:' + re.escape(sys.argv[1]) + r'-->[^<]*<!--/fact-->', t)
if not m:
    raise SystemExit(1)
v = m.group(0).split('-->')[1].split('<!--')[0]
nv = v[:-1] + ('8' if v[-1] != '8' else '9')
out = m.group(0).replace('>' + v + '<', '>' + nv + '<')
if out == m.group(0):
    raise SystemExit(1)
f.write_text(t[:m.start()] + out + t[m.end():])
PY
}
eucopy() {  # writable copy of the vendored snapshot itself
  TMPS="$(mktemp -d)"; trap 'rm -rf "$TMPS"' EXIT
  cp -r "$EVEND" "$TMPS/v"
}
if [ "$MODE" = euc ]; then
  euguard
  eupatch mw-p "$TMPS/r/euclid-lenses.md"
  yes=no
  out="$(python3 "$EGEN" --docs "$TMPS/r" --check 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"euclid-lenses.md does not match"* ]] && yes=yes || yes=no
  yes_ 'euclid_docs_gen --check refuses a published numeral the receipts do not carry' "$yes"
  yes=no
  out="$(python3 "$EGEN" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"CHECK PASS"* ]] && yes=yes || yes=no
  yes_ 'control: the committed euclid page, region and line are accepted' "$yes"
fi
if [ "$MODE" = eucfact ]; then
  euguard
  eupatch gate "$TMPS/r/euclid-lenses.md"
  yes=no
  out="$(python3 "$EGEN" --docs "$TMPS/r" --check 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"euclid-lenses.md does not match"* ]] && yes=yes || yes=no
  yes_ 'euclid_docs_gen refuses a table fact re-pinned to a value the null-gate receipt lacks' "$yes"
  yes=no
  out="$(python3 "$EGEN" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"CHECK PASS"* ]] && yes=yes || yes=no
  yes_ 'control: the committed table facts match their receipt bindings' "$yes"
fi
if [ "$MODE" = a1fact ]; then
  TMPS="$(mktemp -d)"; trap 'rm -rf "$TMPS"' EXIT
  mkdir -p "$TMPS/r/engineering" "$TMPS/r/plain-english"
  cp "$DOCS/$A1ENG" "$TMPS/r/$A1ENG"
  cp "$DOCS/$A1PLAIN" "$TMPS/r/$A1PLAIN"
  python3 - "$TMPS/r/$A1PLAIN" <<'PYA1M' || { echo "a1p mutant: no page numeral to perturb"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import pathlib, sys
f = pathlib.Path(sys.argv[1]); t = f.read_text()
if "16.15" not in t:
    raise SystemExit(1)
f.write_text(t.replace("16.15", "16.16", 1))
PYA1M
  yes=no
  out="$(python3 "$A1DOCGEN" --check --docs "$TMPS/r" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"askap-stokesv-a1-preflight.md does not match"* ]] && yes=yes || yes=no
  yes_ 'a1p_docs_gen refuses a page numeral re-pinned to a value the receipts do not yield' "$yes"
  yes=no
  out="$(python3 "$A1DOCGEN" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"CHECK PASS"* ]] && yes=yes || yes=no
  yes_ 'control: the committed A1-PREFLIGHT pages match regeneration from the vendored receipts' "$yes"
fi
if [ "$MODE" = eucblind ]; then
  euguard
  python3 - "$TMPS/r/euclid-lenses.md" <<'PY' || { echo "euclid mutant: no fact spans to strip"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import pathlib, re, sys
f = pathlib.Path(sys.argv[1]); t = f.read_text()
t2 = re.sub(r'<!--/?fact:[A-Za-z0-9_.-]+-->', '', t)
if t2 == t:
    raise SystemExit(1)
f.write_text(t2)
PY
  yes=no
  out="$(python3 "$EGEN" --docs "$TMPS/r" --check 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"euclid-lenses.md does not match"* ]] && yes=yes || yes=no
  yes_ 'euclid_docs_gen refuses a page stripped of its fact bindings' "$yes"
  yes=no
  out="$(python3 "$EGEN" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"CHECK PASS"* ]] && yes=yes || yes=no
  yes_ 'control: the committed page carries every fact span regeneration emits' "$yes"
fi
if [ "$MODE" = eucregion ]; then
  euguard
  grep -q 'GENERATED: euclid-entry' "$TMPS/r/projects.md" \
    || { echo "euclid mutant: no projects.md region"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  python3 - "$TMPS/r/projects.md" <<'PY' || { echo "euclid mutant: region has no numeral to perturb"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import pathlib, re, sys
f = pathlib.Path(sys.argv[1]); t = f.read_text()
m = re.search(r'(BEGIN GENERATED: euclid-entry -->\n.*?)([0-9]+\.[0-9])', t, re.S)
if not m:
    raise SystemExit(1)
v = m.group(2); nv = v[:-1] + ('8' if v[-1] != '8' else '9')
f.write_text(t[:m.start(2)] + nv + t[m.end(2):])
PY
  yes=no
  out="$(python3 "$EGEN" --docs "$TMPS/r" --check 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"projects.md euclid region stale"* ]] && yes=yes || yes=no
  yes_ 'euclid_docs_gen refuses a projects.md region whose numerals drifted from the snapshot' "$yes"
  yes=no
  out="$(python3 "$EGEN" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"CHECK PASS"* ]] && yes=yes || yes=no
  yes_ 'control: the committed projects.md euclid region matches regeneration' "$yes"
fi
if [ "$MODE" = eucllms ]; then
  euguard
  python3 - "$TMPS/r/llms.txt" <<'PY' || { echo "euclid mutant: llms line has no numeral"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import pathlib, re, sys
f = pathlib.Path(sys.argv[1]); lines = f.read_text().split('\n')
for i, ln in enumerate(lines):
    if ln.startswith('- [Euclid DR1 Strong Lens Pilot]('):
        m = re.search(r'([0-9]+\.[0-9])', ln)
        if not m:
            raise SystemExit(1)
        v = m.group(1); nv = v[:-1] + ('8' if v[-1] != '8' else '9')
        lines[i] = ln[:m.start(1)] + nv + ln[m.end(1):]
        f.write_text('\n'.join(lines))
        raise SystemExit(0)
raise SystemExit(1)
PY
  yes=no
  out="$(python3 "$EGEN" --docs "$TMPS/r" --check 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"llms.txt euclid line stale"* ]] && yes=yes || yes=no
  yes_ 'euclid_docs_gen refuses an llms.txt line whose summary numeral drifted' "$yes"
  yes=no
  out="$(python3 "$EGEN" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"CHECK PASS"* ]] && yes=yes || yes=no
  yes_ 'control: the committed llms.txt euclid line matches the snapshot summary' "$yes"
fi
if [ "$MODE" = eucmarker ]; then
  euguard
  sed -i '/GENERATED: euclid-entry/d' "$TMPS/r/projects.md"
  yes=no
  out="$(python3 "$EGEN" --docs "$TMPS/r" --check 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"projects.md euclid region stale"* ]] && yes=yes || yes=no
  yes_ 'euclid_docs_gen refuses a projects.md whose euclid region markers are gone' "$yes"
  yes=no
  out="$(python3 "$EGEN" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"CHECK PASS"* ]] && yes=yes || yes=no
  yes_ 'control: the committed markers bracket exactly the regenerated region body' "$yes"
fi
if [ "$MODE" = eucvendor ]; then
  eucopy
  python3 - "$TMPS/v/run/euclid_pilot_receipt.json" <<'PY' || { echo "euclid mutant: no floor z to flip"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import pathlib, re, sys
f = pathlib.Path(sys.argv[1]); t = f.read_text()
m = re.search(r'("grade_x_floor_z": )([0-9.]+)', t)
if not m:
    raise SystemExit(1)
f.write_text(t[:m.start(2)] + str(float(m.group(2)) + 1.0) + t[m.end(2):])
PY
  yes=no
  out="$(python3 "$EGEN" --vendor-root "$TMPS/v" --verify-vendor --live-euclid "$ELIVE" --logs "$ELOGS" 2>&1)"; rc=$?
  # The perturbed receipt is contradicted by the live pilot when one is on this box, and by
  # the snapshot's own pin and hashes when it is not, so the arm's claim is graded either
  # way; a pristine copy carries none of the three markers, which is what keeps it honest.
  [ $rc -ne 0 ] && [[ "$out" == *"VENDOR-DRIFT"* || "$out" == *"PIN-DRIFT"* || "$out" == *"SUMS-DRIFT"* ]] && yes=yes || yes=no
  yes_ 'euclid_docs_gen --verify-vendor refuses a snapshot whose receipt contradicts the live pilot, its pin or its sums' "$yes"
  if euchost; then
    yes=no
    out="$(python3 "$EGEN" --verify-vendor --live-euclid "$ELIVE" --logs "$ELOGS" 2>&1)"; rc=$?
    [ $rc -eq 0 ] && [[ "$out" == *"VERIFY PASS"* ]] && yes=yes || yes=no
    yes_ 'control: the committed snapshot byte-matches the live pilot' "$yes"
  else
    printf 'INFO live euclid pilot or log dir absent: snapshot-vs-live parity control not graded\n'
  fi
fi
if [ "$MODE" = eucpin ]; then
  eucopy
  python3 - "$TMPS/v/pin.json" <<'PY' || { echo "euclid mutant: no pin tree digest to rewrite"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import json, pathlib, sys
f = pathlib.Path(sys.argv[1]); d = json.loads(f.read_text())
t = d.get('tree_digest') or ''
if len(t) != 64:
    raise SystemExit(1)
d['tree_digest'] = ('0' if t[0] != '0' else '1') + t[1:]
f.write_text(json.dumps(d, indent=1, sort_keys=True, allow_nan=False) + '\n')
PY
  yes=no
  out="$(python3 "$EGEN" --vendor-root "$TMPS/v" --verify-vendor --live-euclid "$ELIVE" --logs "$ELOGS" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"PIN-DRIFT"* ]] && yes=yes || yes=no
  yes_ 'euclid_docs_gen refuses a snapshot whose pin contradicts the tree it vouches for' "$yes"
  yes=no
  out="$(python3 "$EGEN" --verify-vendor --live-euclid "$ELIVE" --logs "$ELOGS" 2>&1)"; rc=$?
  # Snapshot-internal claim: graded with or without the live peer, and only for the absence
  # of its own marker. rc 3 means the host is gone, which cannot excuse PIN-DRIFT.
  { [ $rc -eq 0 ] || [ $rc -eq 3 ]; } && [[ "$out" != *"PIN-DRIFT"* ]] && yes=yes || yes=no
  yes_ 'control: the committed pin matches its vendored tree' "$yes"
fi


# --------------------------------- mutant: a stale euclid figure digest
# The false-green this row exists to kill: SHA256SUMS stay true for a figure file whose pin.json
# digest was rewritten, so a sums check alone would sail past a pin that no longer vouches for
# the asset the page serves. The arm rewrites one pinned figure digest; the control arm keeps
# the untouched pin-vs-vendored check green.
if [ "$MODE" = eucfig ]; then
  eucopy
  python3 - "$TMPS/v/pin.json" <<'PY' || { echo "euclid mutant: no figure pin to rewrite"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import json, pathlib, sys
f = pathlib.Path(sys.argv[1]); d = json.loads(f.read_text())
figs = d.get('figures') or {}
if not figs:
    raise SystemExit(1)
name = sorted(figs)[0]
h = figs[name]['sha256']
figs[name]['sha256'] = ('0' if h[0] != '0' else '1') + h[1:]
f.write_text(json.dumps(d, indent=1, sort_keys=True, allow_nan=False) + '\n')
PY
  yes=no
  out="$(python3 "$EGEN" --vendor-root "$TMPS/v" --verify-vendor --live-euclid "$ELIVE" --logs "$ELOGS" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"FIGURE-DRIFT"* ]] && yes=yes || yes=no
  yes_ 'euclid_docs_gen refuses a figure pin that contradicts the vendored file' "$yes"
  yes=no
  out="$(python3 "$EGEN" --verify-vendor --live-euclid "$ELIVE" --logs "$ELOGS" 2>&1)"; rc=$?
  # Snapshot-internal claim: graded with or without the live peer, and only for the absence
  # of its own marker. rc 3 means the host is gone, which cannot excuse FIGURE-DRIFT.
  { [ $rc -eq 0 ] || [ $rc -eq 3 ]; } && [[ "$out" != *"FIGURE-DRIFT"* ]] && yes=yes || yes=no
  yes_ 'control: the committed figure pins match their vendored files' "$yes"
fi

# --------------------------------- mutant: a flipped byte in a sealed euclid pixel array
# The false-green this row exists to kill: figures regenerate from the sealed arrays, so a .npy
# whose vendored copy no longer matches its recorded digest silently re-derives different
# figures while every other row stays green. The arm flips one byte inside a vendored .npy;
# the sums walk must catch it.
if [ "$MODE" = eucarr ]; then
  eucopy
  python3 - "$TMPS/v" <<'PY' || { echo "euclid mutant: no vendored arrays to tamper"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import pathlib, sys
npys = sorted((pathlib.Path(sys.argv[1]) / 'arrays').glob('*.npy'))
if not npys:
    raise SystemExit(1)
b = bytearray(npys[0].read_bytes())
b[len(b) // 2] ^= 0xFF
npys[0].write_bytes(bytes(b))
PY
  yes=no
  out="$(python3 "$EGEN" --vendor-root "$TMPS/v" --verify-vendor --live-euclid "$ELIVE" --logs "$ELOGS" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"SUMS-DRIFT arrays/"* ]] && yes=yes || yes=no
  yes_ 'euclid_docs_gen refuses a sealed pixel array that contradicts SHA256SUMS' "$yes"
  yes=no
  out="$(python3 "$EGEN" --verify-vendor --live-euclid "$ELIVE" --logs "$ELOGS" 2>&1)"; rc=$?
  # Snapshot-internal claim: graded with or without the live peer, and only for the absence
  # of its own marker. rc 3 means the host is gone, which cannot excuse SUMS-DRIFT.
  { [ $rc -eq 0 ] || [ $rc -eq 3 ]; } && [[ "$out" != *"SUMS-DRIFT"* ]] && yes=yes || yes=no
  yes_ 'control: the sealed arrays match their recorded digests' "$yes"
fi


# ------------------------ SPHEREx interstellar-ice pilot mutant controls (--mutant-*-spherex)
# docs/spherex-ice.md, its projects.md region, its llms.txt line, its three served figures and its
# five sealed derivation arrays come off ONE vendored SPHEREx pilot snapshot. Ten arms, each fired
# by its perturbation and kept green by its untouched control.

if [ "$MODE" = spsync ]; then
  [ -d "$SPLIVE/$SPRUN" ] \
    || { echo "sync-spherex: no live pilot at $SPLIVE"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  python3 "$SPGEN" --sync-spherex >/dev/null \
    || { echo "sync-spherex: sync refused"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  python3 src/tools/bundle_docs.py >/dev/null \
    || { echo "sync-spherex: bundle rebuild failed"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  yes_ 'freshly vendored spherex snapshot verifies against digests, pin, arrays and live sources' \
       "$(yesrc python3 "$SPGEN" --verify-vendor --live-spherex "$SPLIVE" --logs "$SPLOGS")"
  yes_ 'derived spherex artifacts current after the re-vendor' "$(yesrc python3 "$SPGEN" --check)"
  site_currency
  echo " commit harness/vendor/spherex_ice_pilot and the re-spliced docs/ artifacts"
fi


spguard() {  # writable copy of the derived artifacts, graded off the REAL snapshot
  TMPS="$(mktemp -d)"; trap 'rm -rf "$TMPS"' EXIT
  mkdir -p "$TMPS/r"
  cp "$DOCS"/*.md "$DOCS"/llms*.txt "$TMPS/r/"
}
sppatch() {  # sppatch <fact-id> <file>: bump the last digit of that fact's published value
  python3 - "$1" "$2" <<'PY' || { echo "spherex mutant: fact $1 absent, nothing to perturb"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import pathlib, re, sys
f = pathlib.Path(sys.argv[2]); t = f.read_text()
m = re.search(r'<!--fact:' + re.escape(sys.argv[1]) + r'-->[^<]*<!--/fact-->', t)
if not m:
    raise SystemExit(1)
v = m.group(0).split('-->')[1].split('<!--')[0]
nv = v[:-1] + ('8' if v[-1] != '8' else '9')
out = m.group(0).replace('>' + v + '<', '>' + nv + '<')
if out == m.group(0):
    raise SystemExit(1)
f.write_text(t[:m.start()] + out + t[m.end():])
PY
}
spcopy() {  # writable copy of the vendored snapshot itself
  TMPS="$(mktemp -d)"; trap 'rm -rf "$TMPS"' EXIT
  cp -r "$SPVEND" "$TMPS/v"
}
spnum() {  # spnum <file>: bump the last digit of the first decimal numeral that keeps the JSON valid
  python3 - "$1" <<'PY' || { echo "spherex mutant: no perturbation of $1 kept it valid JSON"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import json, pathlib, re, sys
f = pathlib.Path(sys.argv[1]); t = f.read_text()
for m in re.finditer(r'(?<![\w."])[0-9]+\.[0-9]+(?![\w."])', t):
    v = m.group(0)
    nv = v[:-1] + ('8' if v[-1] != '8' else '9')
    cand = t[:m.start()] + nv + t[m.end():]
    try:
        json.loads(cand)
    except Exception:
        continue
    f.write_text(cand)
    break
else:
    raise SystemExit(1)
PY
}

if [ "$MODE" = sp ]; then
  spguard
  sppatch n-leg2 "$TMPS/r/spherex-ice.md"
  yes=no
  out="$(python3 "$SPGEN" --docs "$TMPS/r" --check 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"spherex-ice.md does not match"* ]] && yes=yes || yes=no
  yes_ 'spherex_docs_gen --check refuses a published numeral the receipts do not carry' "$yes"
  yes=no
  out="$(python3 "$SPGEN" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"CHECK PASS"* ]] && yes=yes || yes=no
  yes_ 'control: the committed spherex page, region and line are accepted' "$yes"
fi
if [ "$MODE" = spfact ]; then
  spguard
  sppatch gate-h2o "$TMPS/r/spherex-ice.md"
  yes=no
  out="$(python3 "$SPGEN" --docs "$TMPS/r" --check 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"spherex-ice.md does not match"* ]] && yes=yes || yes=no
  yes_ 'spherex_docs_gen refuses a table fact re-pinned to a value the null-gate receipt lacks' "$yes"
  yes=no
  out="$(python3 "$SPGEN" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"CHECK PASS"* ]] && yes=yes || yes=no
  yes_ 'control: the committed table facts match their receipt bindings' "$yes"
fi
if [ "$MODE" = spblind ]; then
  spguard
  python3 - "$TMPS/r/spherex-ice.md" <<'PY' || { echo "spherex mutant: no fact spans to strip"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import pathlib, re, sys
f = pathlib.Path(sys.argv[1]); t = f.read_text()
t2 = re.sub(r'<!--/?fact:[A-Za-z0-9_.-]+-->', '', t)
if t2 == t:
    raise SystemExit(1)
f.write_text(t2)
PY
  yes=no
  out="$(python3 "$SPGEN" --docs "$TMPS/r" --check 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"spherex-ice.md does not match"* ]] && yes=yes || yes=no
  yes_ 'spherex_docs_gen refuses a page stripped of its fact bindings' "$yes"
  yes=no
  out="$(python3 "$SPGEN" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"CHECK PASS"* ]] && yes=yes || yes=no
  yes_ 'control: the committed page carries every fact span regeneration emits' "$yes"
fi
if [ "$MODE" = splive ]; then
  if [ ! -d "$SPLIVE/$SPRUN" ]; then
    echo "spherex mutant: live pilot run absent under $SPLIVE"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2
  fi
  spcopy
  liver="$TMPS/live/$SPRUN"
  mkdir -p "$liver"
  cp "$SPLIVE/$SPRUN"/*.json "$liver/"
  cp "$SPLIVE/$SPRUN"/intake.log "$liver/"
  cp -r "$SPLIVE/$SPRUN/log" "$liver/"
  yes=no
  out="$(python3 "$SPGEN" --live-file "$TMPS/live" --logs "$liver" 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"match YES"* ]] && yes=yes || yes=no
  yes_ 'control: the sealed page re-derives byte-for-byte from the live pilot artifacts' "$yes"
  python3 - "$TMPS/live" "$liver" "$SPGEN" <<'PY' || { echo "spherex mutant: no live numeral reaches the served page"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import json, pathlib, re, subprocess, sys
root, rund, gen = sys.argv[1], sys.argv[2], sys.argv[3]
def render():
    r = subprocess.run([sys.executable, gen, '--live-file', root, '--logs', rund,
                        '--out', '/tmp/spherex_splive_page.md'], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr
for name in ('inject.json', 'detector_run.json', 'spherex_pilot_receipt.json',
             'spherex_verdict.json'):
    f = pathlib.Path(rund) / name
    orig = f.read_text()
    for i, m in enumerate(re.finditer(r'(?<![\w."])-?[0-9]+\.[0-9]+(?![\w."])', orig)):
        if i >= 40:
            break
        v = m.group(0)
        nv = v[:-1] + ('8' if v[-1] != '8' else '9')
        cand = orig[:m.start()] + nv + orig[m.end():]
        try:
            json.loads(cand)
        except Exception:
            continue
        f.write_text(cand)
        rc, out = render()
        if rc != 0 and 'LIVE-PAGE-DRIFT' in out:
            print('live mutant: %s numeral %s -> %s reaches the served page' % (name, v, nv))
            raise SystemExit(0)
        f.write_text(orig)
raise SystemExit(1)
PY
  yes=no
  out="$(python3 "$SPGEN" --live-file "$TMPS/live" --logs "$liver" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"LIVE-PAGE-DRIFT"* ]] && yes=yes || yes=no
  yes_ 'spherex_docs_gen refuses a served page the live pilot no longer renders' "$yes"
fi
if [ "$MODE" = spembed ]; then
  TMPS="$(mktemp -d)"; trap 'rm -rf "$TMPS"' EXIT
  cp "$SPGEN" "$TMPS/gen.py"
  # gen.py imports the scrub rule, which imports the vendor rule: a sandbox that copies one
  # file of a three-file tool would fail on the import, not on the mutation it means to grade.
  cp "$VSCRUB" "$TMPS/vendor_scrub.py"
  cp "$SIXV" "$TMPS/six_pilot_vendor.py"
  python3 - "$TMPS/gen.py" <<'PY' || { echo "spherex mutant: no figure embed to delete"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import pathlib, sys
f = pathlib.Path(sys.argv[1]); t = f.read_text()
key = '](assets/spherex_extrapolation_trap.png)'
if t.count(key) != 1:
    raise SystemExit(1)
f.write_text(t.replace(key, ']'))
PY
  yes=no
  out="$(python3 "$TMPS/gen.py" --check 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"FIGURE-UNREFERENCED"* ]] && yes=yes || yes=no
  yes_ 'spherex_docs_gen refuses a page that stopped embedding a figure it still ships' "$yes"
  yes=no
  out="$(python3 "$SPGEN" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"CHECK PASS"* ]] && yes=yes || yes=no
  yes_ 'control: every shipped figure is embedded in the served page' "$yes"
fi
if [ "$MODE" = spregion ]; then
  spguard
  python3 - "$TMPS/r/projects.md" <<'PY' || { echo "spherex mutant: region has no numeral to perturb"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import pathlib, re, sys
f = pathlib.Path(sys.argv[1]); t = f.read_text()
m = re.search(r'(BEGIN GENERATED: spherex-entry -->\n.*?)([0-9]+\.[0-9])', t, re.S)
if not m:
    raise SystemExit(1)
v = m.group(2); nv = v[:-1] + ('8' if v[-1] != '8' else '9')
f.write_text(t[:m.start(2)] + nv + t[m.end(2):])
PY
  yes=no
  out="$(python3 "$SPGEN" --docs "$TMPS/r" --check 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"projects.md"* ]] && yes=yes || yes=no
  yes_ 'index refuses a hand-edited spherex numeral in the projects.md region' "$yes"
  yes=no
  out="$(python3 "$SPGEN" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"CHECK PASS"* ]] && yes=yes || yes=no
  yes_ 'control: the projects.md region still matches regeneration' "$yes"
fi
if [ "$MODE" = spllms ]; then
  spguard
  grep -vx '* [spherex-ice.html](spherex-ice.html): H2O, CO2 and CO ice in SPHEREx DR1' \
    < "$DOCS/llms.txt" > "$TMPS/r/llms.txt"
  yes=no
  out="$(python3 "$SPGEN" --docs "$TMPS/r" --check 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"llms.txt"* ]] && yes=yes || yes=no
  yes_ 'index refuses a llms.txt missing the spherex ice line' "$yes"
  yes=no
  out="$(python3 "$SPGEN" --docs "$DOCS" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"CHECK PASS"* ]] && yes=yes || yes=no
  yes_ 'control: the committed llms.txt still carries the spherex ice line' "$yes"
fi
if [ "$MODE" = spmarker ]; then
  spguard
  grep -vx '<!-- BEGIN GENERATED: spherex-entry -->' < "$DOCS/projects.md" \
    | grep -vx '<!-- END GENERATED: spherex-entry -->' > "$TMPS/r/projects.md"
  yes=no
  out="$(python3 "$SPGEN" --docs "$TMPS/r" --check 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"markers"* ]] && yes=yes || yes=no
  yes_ 'index refuses a projects.md whose spherex-region markers were deleted' "$yes"
  yes=no
  out="$(python3 "$SPGEN" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"CHECK PASS"* ]] && yes=yes || yes=no
  yes_ 'control: the committed region markers are exactly balanced' "$yes"
fi
if [ "$MODE" = spvendor ]; then
  spcopy
  spnum "$TMPS/v/nulls.json"
  yes=no
  out="$(python3 "$SPGEN" --vendor-root "$TMPS/v" --verify-vendor --live-spherex "$SPLIVE" --logs "$SPLOGS" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"VENDOR-DRIFT"* || "$out" == *"PIN-DRIFT"* || "$out" == *"HOME-LEAK"* ]] && yes=yes || yes=no
  yes_ 'digest pin refuses a vendored null-gate numeral the live pilot never measured' "$yes"
  yes=no
  out="$(python3 "$SPGEN" --verify-vendor --live-spherex "$SPLIVE" --logs "$SPLOGS" 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"VENDOR-VERIFY PASS"* ]] && yes=yes || yes=no
  yes_ 'control: the snapshot is byte-identical to the live pilot and its pin' "$yes"
fi
if [ "$MODE" = sppin ]; then
  spcopy
  python3 - "$TMPS/v/pin.json" <<'PY' || { echo "spherex mutant: pin carries no tree digest"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import json, pathlib, sys
f = pathlib.Path(sys.argv[1]); d = json.loads(f.read_text())
h = d.get('tree_digest') or ''
if len(h) != 64:
    raise SystemExit(1)
d['tree_digest'] = ('0' if h[0] != '0' else '1') + h[1:]
f.write_text(json.dumps(d, indent=1, sort_keys=True, allow_nan=False) + '\n')
PY
  yes=no
  out="$(python3 "$SPGEN" --vendor-root "$TMPS/v" --verify-vendor --live-spherex "$SPLIVE" --logs "$SPLOGS" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"PIN-DRIFT"* ]] && yes=yes || yes=no
  yes_ 'digest pin refuses the same snapshot under a rewritten tree digest' "$yes"
  yes=no
  out="$(python3 "$SPGEN" --verify-vendor --live-spherex "$SPLIVE" --logs "$SPLOGS" 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"VENDOR-VERIFY PASS"* ]] && yes=yes || yes=no
  yes_ 'control: the committed snapshot matches its own tree digest' "$yes"
fi
if [ "$MODE" = spfig ]; then
  spcopy
  python3 - "$TMPS/v/pin.json" <<'PY' || { echo "spherex mutant: no pinned figure digest"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import json, pathlib, sys
f = pathlib.Path(sys.argv[1]); d = json.loads(f.read_text())
figs = d.get('figures') or {}
if not figs:
    raise SystemExit(1)
k = sorted(figs)[0]
h = figs[k]['sha256']
figs[k]['sha256'] = ('0' if h[0] != '0' else '1') + h[1:]
f.write_text(json.dumps(d, indent=1, sort_keys=True, allow_nan=False) + '\n')
PY
  yes=no
  out="$(python3 "$SPGEN" --vendor-root "$TMPS/v" --verify-vendor --live-spherex "$SPLIVE" --logs "$SPLOGS" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"FIGURE-DRIFT"* ]] && yes=yes || yes=no
  yes_ 'spherex_docs_gen refuses a pin whose figure digest contradicts the served PNG' "$yes"
  yes=no
  out="$(python3 "$SPGEN" --verify-vendor --live-spherex "$SPLIVE" --logs "$SPLOGS" 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"VENDOR-VERIFY PASS"* ]] && yes=yes || yes=no
  yes_ 'control: every served figure matches its pinned digest' "$yes"
fi
if [ "$MODE" = sparr ]; then
  spcopy
  python3 - "$TMPS/v/SHA256SUMS" "$TMPS/v/arrays/spherex_curvature.json" <<'PY' || { echo "spherex mutant: array untouched"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import hashlib, json, pathlib, re, sys
sums, arrp = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
t = arrp.read_text()
for m in re.finditer(r'(?<![\w."])[0-9]+\.[0-9]+(?![\w."])', t):
    v = m.group(0)
    nv = v[:-1] + ('8' if v[-1] != '8' else '9')
    cand = t[:m.start()] + nv + t[m.end():]
    try:
        json.loads(cand)
    except Exception:
        continue
    arrp.write_text(cand)
    break
else:
    raise SystemExit(1)
lines = []
for ln in sums.read_text().splitlines():
    if ln.endswith('  arrays/spherex_curvature.json'):
        ln = '%s  arrays/spherex_curvature.json' % hashlib.sha256(arrp.read_bytes()).hexdigest()
    lines.append(ln)
sums.write_text('\n'.join(lines) + '\n')
PY
  yes=no
  out="$(python3 "$SPGEN" --vendor-root "$TMPS/v" --verify-vendor --live-spherex "$SPLIVE" --logs "$SPLOGS" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"ARRAY-DRIFT"* && "$out" == *"DERIV-DRIFT"* ]] && yes=yes || yes=no
  yes_ 'sealed derivation arrays refuse a tampered numeral hidden by a rewritten checksum' "$yes"
  yes=no
  out="$(python3 "$SPGEN" --verify-vendor --live-spherex "$SPLIVE" --logs "$SPLOGS" 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"VENDOR-VERIFY PASS"* ]] && yes=yes || yes=no
  yes_ 'control: the committed sealed arrays match pin, SHA256SUMS and derivation.json' "$yes"
fi


# --------------------------------- mutant: a sync arm's output reaches HEAD only partially
# The false-green this gate row exists to kill: --sync-* rewrites the vendored snapshot and the
# derived pages, the operator commits the snapshot half, and every derived-region row keeps passing
# because it grades the freshly rewritten worktree instead of the HEAD it certifies. The fixture is a
# throwaway local clone, so the real worktree is never dirtied by grading it.
if [ "$MODE" = partialsync ]; then
  psroot="$(mktemp -d)/repo"
  gcfg=(-c user.email=gate@invalid -c user.name=gate -c commit.gpgsign=false)
  if ! git clone -q "$REPO" "$psroot" >/dev/null 2>&1; then
    printf 'INFO git clone unavailable here: partial-sync refusal not graded\n'
  else
    # A simulated sync's output: one re-pinned vendored file plus one re-spliced derived page.
    printf 'simulated sync output\n' >> "$psroot/harness/vendor/mdwarf_flares/SHA256SUMS"
    printf '<!-- simulated sync output -->\n' >> "$psroot/docs/projects.md"
    git -C "$psroot" "${gcfg[@]}" add harness/vendor/mdwarf_flares/SHA256SUMS >/dev/null 2>&1 \
      && git -C "$psroot" "${gcfg[@]}" commit -q -m 'sync: the vendored half only' >/dev/null 2>&1 \
      && git -C "$psroot" diff --quiet HEAD -- harness/vendor/mdwarf_flares/SHA256SUMS \
      && ! git -C "$psroot" diff --quiet HEAD -- docs/projects.md \
      || { echo "partial-sync mutant: the half-commit did not take"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
    yes_ 'clean-worktree row refuses a sync whose derived docs half never reached HEAD' \
         "$([ -n "$(sync_drift "$psroot")" ] && printf yes || printf no)"
    # Control: the same sync, committed whole.
    git -C "$psroot" "${gcfg[@]}" commit -q -a -m 'sync: the docs half too' >/dev/null 2>&1
    yes_ 'clean-worktree row accepts that sync committed whole (control is sound)' \
         "$([ -z "$(sync_drift "$psroot")" ] && printf yes || printf no)"
    # Scope: a dirty file no sync arm writes is not this row's business, so the row cannot be a
    # blanket "never work dirty" demand.
    printf 'scratch\n' >> "$psroot/README.md"
    yes_ 'clean-worktree row stays silent on dirt outside the sync write-set' \
         "$([ -z "$(sync_drift "$psroot")" ] && printf yes || printf no)"
  fi
fi

# ------------------------------------------------------------- vendor maintenance
if [ "$MODE" = sync ]; then
  [ -d "$LIVE" ] || { echo "sync-vendor: no live campaign repo at $LIVE"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 1; }
  mkdir -p "$VEND/stale_pre_patch"
  scrub_cp "$LIVE/receipts.json" "$VEND/receipts.json"
  scrub_cp "$LIVE/stale_pre_patch/manifest.json" "$VEND/stale_pre_patch/manifest.json"
  ( cd "$VEND" && sha256sum receipts.json stale_pre_patch/manifest.json ) > "$SUMS"
  [ -d "$CGLIVE" ] || { echo "sync-vendor: no live chemgym repo at $CGLIVE"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 1; }
  mkdir -p "$CGVEND"
  scrub_cp "$CGLIVE/receipts.json" "$CGVEND/receipts.json"
  ( cd "$CGVEND" && sha256sum receipts.json ) > "$CGSUMS"
  yes_ 'synced receipts.json parses'    "$(parses "$VEND/receipts.json")"
  yes_ 'synced manifest.json parses'    "$(parses "$VEND/stale_pre_patch/manifest.json")"
  yes_ 're-pinned SHA256SUMS verifies'  "$( (cd "$VEND" && yesrc sha256sum -c --status "$REPO/$SUMS") )"
  yes_ 'synced chemgym receipts.json parses'   "$(parses "$CGVEND/receipts.json")"
  yes_ 're-pinned chemgym SHA256SUMS verifies' "$( (cd "$CGVEND" && yesrc sha256sum -c --status "$REPO/$CGSUMS") )"
  [ -d "$G5LIVE" ] || { echo "sync-vendor: no live guppi_gate5 repo at $G5LIVE"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 1; }
  mkdir -p "$G5VEND"
  scrub_cp "$G5LIVE/receipts.json" "$G5VEND/receipts.json"
  scrub_cp "$G5LIVE/g05_gate_receipt.json" "$G5VEND/g05_gate_receipt.json"
  ( cd "$G5VEND" && sha256sum receipts.json g05_gate_receipt.json ) > "$G5SUMS"
  yes_ 'synced guppi5 receipts.json parses'   "$(parses "$G5VEND/receipts.json")"
  yes_ 're-pinned guppi5 SHA256SUMS verifies' "$( (cd "$G5VEND" && yesrc sha256sum -c --status "$REPO/$G5SUMS") )"
  [ -d "$G6LIVE" ] || { echo "sync-vendor: no live guppi_gate6 repo at $G6LIVE"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 1; }
  mkdir -p "$G6VEND"
  for f in $G6FILES; do scrub_cp "$G6LIVE/$f" "$G6VEND/$f"; done
  ( cd "$G6VEND" && sha256sum $G6FILES ) > "$G6SUMS"
  yes_ 'synced guppi6 gate receipt parses'    "$(parses "$G6VEND/g06_voyager2020_gate_receipt.json")"
  yes_ 're-pinned guppi6 SHA256SUMS verifies' "$( (cd "$G6VEND" && yesrc sha256sum -c --status "$REPO/$G6SUMS") )"
  # guppi_gate9 re-pin: G9LIVE is the receipts dir, so the one narrative artifact is
  # resolved one level up through g9live_path rather than assumed to sit beside them.
  [ -d "$G9LIVE" ] || { echo "sync-vendor: no live guppi_gate9 receipts at $G9LIVE"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 1; }
  mkdir -p "$G9VEND"
  for f in $G9FILES; do scrub_cp "$(g9live_path "$f")" "$G9VEND/$f"; done
  ( cd "$G9VEND" && sha256sum $G9FILES ) > "$G9SUMS"
  yes_ 'synced guppi9 closure receipt parses'  "$(parses "$G9VEND/g09_closure.json")"
  yes_ 're-pinned guppi9 SHA256SUMS verifies'  "$( (cd "$G9VEND" && yesrc sha256sum -c --status "$REPO/$G9SUMS") )"
fi

# ------------------------ six-pilot gallery mutant controls (--mutant-*-six)
# The hub, both tracks, the derived regions and the six figures come off five
# vendored pilot snapshots plus one figure manifest. Five arms: a flipped receipt
# byte, a rewritten pin tree digest, a stale committed PNG, a hand-edited page
# numeral, and a planted home path hidden behind a consistent sums/pin rewrite.
# Each requires the matching refusal, and each keeps its untouched control green.
sixcopy() {  # writable copy of the five vendored snapshots + figure manifest
  rm -rf "$TMP/six"; mkdir -p "$TMP/six"
  cp -a harness/vendor/vg2_pra_pilot harness/vendor/lotss_dr3_pilot \
        harness/vendor/seam01_pilot harness/vendor/seam02_pilot \
        harness/vendor/seti_plasma_pilot harness/vendor/six_pilots "$TMP/six/"
}

if [ "$MODE" = sixvendor ]; then
  sixcopy
  python3 - "$TMP/six/vg2_pra_pilot/run/leg1.json" <<'PY' || { echo "six mutant: no numeral to flip"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import pathlib, re, sys
f = pathlib.Path(sys.argv[1]); t = f.read_text()
m = re.search(r'([0-9]+\.[0-9]{4,})', t)
if not m:
    raise SystemExit(1)
w = str(float(m.group(1)) + 1.0)
if w == m.group(1):
    raise SystemExit(1)
f.write_text(t[:m.start(1)] + w + t[m.end(1):])
PY
  yes=no
  out="$(python3 "$SIXV" --verify-vendor --root "$TMP/six" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"VENDOR-DRIFT"* ]] && yes=yes || yes=no
  yes_ 'six_pilot_vendor refuses a vendored receipt whose bytes drifted from its pin' "$yes"
  yes=no
  out="$(python3 "$SIXV" --verify-vendor 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"VERIFY-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed six-pilot snapshots match pins, sums and live pilots' "$yes"
fi

if [ "$MODE" = sixpin ]; then
  sixcopy
  python3 - "$TMP/six/vg2_pra_pilot/pin.json" <<'PY' || { echo "six mutant: no pin tree digest to rewrite"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import json, pathlib, sys
f = pathlib.Path(sys.argv[1]); d = json.loads(f.read_text())
t = d.get('tree_digest') or ''
if len(t) != 64:
    raise SystemExit(1)
d['tree_digest'] = ('0' if t[0] != '0' else '1') + t[1:]
f.write_bytes(json.dumps(d, sort_keys=True, indent=2, allow_nan=False).encode('utf-8') + b'\n')
PY
  yes=no
  out="$(python3 "$SIXV" --verify-vendor --root "$TMP/six" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"PIN-STALE"* ]] && yes=yes || yes=no
  yes_ 'six_pilot_vendor refuses a pin whose tree digest contradicts the tree' "$yes"
  yes=no
  out="$(python3 "$SIXV" --verify-vendor 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"VERIFY-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed six-pilot pins match the trees they vouch for' "$yes"
fi

if [ "$MODE" = sixfig ]; then
  rm -rf "$TMP/fr"; mkdir -p "$TMP/fr/docs/assets/pilots" "$TMP/fr/harness/vendor/six_pilots"
  cp docs/assets/pilots/*.png "$TMP/fr/docs/assets/pilots/"
  cp harness/vendor/six_pilots/fig_manifest.json "$TMP/fr/harness/vendor/six_pilots/"
  python3 - "$TMP/fr/docs/assets/pilots/fig_00_six_pilot_scorecard.png" <<'PY' || { echo "six mutant: no committed figure to flip"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import pathlib, sys
f = pathlib.Path(sys.argv[1]); b = bytearray(f.read_bytes())
if len(b) < 64:
    raise SystemExit(1)
b[len(b) // 2] ^= 0xFF
f.write_bytes(bytes(b))
PY
  yes=no
  out="$(python3 "$SPFIG" --check --root "$TMP/fr" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"FIG-STALE"* ]] && yes=yes || yes=no
  yes_ 'build_pilot_figures refuses a committed PNG that no longer matches its manifest' "$yes"
  yes=no
  out="$(python3 "$SPFIG" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"CHECK-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed six-pilot figures match their manifest digests' "$yes"
fi

if [ "$MODE" = exofigbytes ]; then
  rm -rf "$TMP/xf"; mkdir -p "$TMP/xf/docs/assets/pilots" "$TMP/xf/harness/vendor"
  cp "docs/$EXOFIGREL" "$TMP/xf/docs/assets/pilots/"
  cp -r "$EXOVEND" "$TMP/xf/harness/vendor/"
  python3 - "$TMP/xf/docs/$EXOFIGREL" <<'PY' || { echo "exoipm mutant: no committed figure to flip"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import pathlib, sys
f = pathlib.Path(sys.argv[1]); b = bytearray(f.read_bytes())
if len(b) < 64:
    raise SystemExit(1)
b[len(b) // 2] ^= 0xFF
f.write_bytes(bytes(b))
PY
  yes=no
  out="$(python3 "$EXOFIG" --check --root "$TMP/xf" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"FIG-STALE-PIXELS"* ]] && yes=yes || yes=no
  yes_ 'make_exoipm_figure refuses served pixels its figure manifest does not pin' "$yes"
  yes=no
  out="$(python3 "$EXOFIG" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"CHECK-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed exoipm figure matches its pinned pixels' "$yes"
fi

if [ "$MODE" = exofigdata ]; then
  rm -rf "$TMP/xd"; mkdir -p "$TMP/xd/docs/assets/pilots" "$TMP/xd/harness/vendor"
  cp "docs/$EXOFIGREL" "$TMP/xd/docs/assets/pilots/"
  cp -r "$EXOVEND" "$TMP/xd/harness/vendor/"
  # Move a drawn gain 2%, then re-vendor honestly so SHA256SUMS and pin.json stay true: hash
  # and pin checks both keep passing, so only the drawn-number pin can fire. That is the
  # false green this arm kills - a receipt edited to taste, re-pinned by the sanctioned tool.
  python3 - "$TMP/xd/$EXOVEND/run/receipts/G6_gaussian_mf.json" <<'PY' || { echo "exoipm mutant: no drawn gain to perturb"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import json, pathlib, sys
f = pathlib.Path(sys.argv[1]); d = json.loads(f.read_text(encoding="utf-8"))
n = 0
for row in d["rows"]:
    if row["fdot_ch_per_samp"] == 0.0:
        row["gain"] = float(row["gain"]) * 1.02
        n += 1
if not n:
    raise SystemExit(1)
f.write_text(json.dumps(d, indent=1, sort_keys=True) + "\n", encoding="utf-8")
PY
  yes=no
  out="$(python3 "$EXOFIG" --sync-vendor --source "$TMP/xd/$EXOVEND" --root "$TMP/xd" 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"VENDOR-"* ]] && yes=yes || yes=no
  yes_ 're-vendoring re-pins the perturbed receipt by the sanctioned path' "$yes"
  yes=no
  out="$(python3 "$EXOFIG" --verify-vendor --root "$TMP/xd" 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"VERIFY-OK"* ]] && yes=yes || yes=no
  yes_ 'receipt hashes and the pin tree digest both stay true over the perturbed gain' "$yes"
  yes=no
  out="$(python3 "$EXOFIG" --check --root "$TMP/xd" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"FIG-STALE-DATA"* ]] && yes=yes || yes=no
  yes_ 'make_exoipm_figure refuses a served picture whose receipts now draw other numbers' "$yes"
  yes=no
  out="$(python3 "$EXOFIG" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"CHECK-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed exoipm figure still matches the numbers it was pinned to' "$yes"
fi

if [ "$MODE" = exofigpin ]; then
  rm -rf "$TMP/xp"; mkdir -p "$TMP/xp/harness/vendor"; cp -r "$EXOVEND" "$TMP/xp/harness/vendor/"
  python3 - "$TMP/xp/$EXOVEND/pin.json" <<'PY' || { echo "exoipm mutant: no pin to rewrite"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import json, pathlib, sys
f = pathlib.Path(sys.argv[1]); d = json.loads(f.read_text(encoding="utf-8"))
d["tree_digest"] = "0" * 64
f.write_text(json.dumps(d, indent=2, sort_keys=True) + "\n", encoding="utf-8")
PY
  yes=no
  out="$(python3 "$EXOFIG" --verify-vendor --root "$TMP/xp" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"PIN-STALE"* ]] && yes=yes || yes=no
  yes_ 'make_exoipm_figure refuses a pin whose tree digest contradicts the receipts' "$yes"
  yes=no
  out="$(python3 "$EXOFIG" --verify-vendor 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"VERIFY-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed exoipm pin vouches for the receipts it names' "$yes"
fi

if [ "$MODE" = exofact ]; then
  rm -rf "$TMP/xe"; cp -a "$DOCS" "$TMP/xe"
  # Derive the quoted exponent from the receipt, never from the page, then move every
  # occurrence: a page that keeps a stale numeral while the data moved must fail here.
  python3 - "$EXOVEND" "$TMP/xe" <<'PY' || { echo "exoipm mutant: no quoted exponent to move"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import json, pathlib, sys
vend, docs = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
exp = float(json.loads((vend / "run/receipts/G6_gaussian_mf.json").read_text(encoding="utf-8"))["gain_exponent_r3_r30"])
want = f"{exp:.3f}"
f = docs / "engineering/seti-exoipm-opendata.md"
t = f.read_text(encoding="utf-8")
if want not in t:
    raise SystemExit(1)
last = want[-1]
alt = str(int(last) + 1) if last not in "89" else str(int(last) - 1)
f.write_text(t.replace(want, want[:-1] + alt), encoding="utf-8")
PY
  yes=no
  out="$(exo_fact_ok "$TMP/xe" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && yes=yes || yes=no
  yes_ 'the exoipm fact row refuses a page whose quoted exponent drifted from the receipt' "$yes"
  yes=no
  out="$(exo_fact_ok "$DOCS" 2>&1)"; rc=$?
  [ $rc -eq 0 ] && yes=yes || yes=no
  yes_ 'control: the committed exoipm page quotes the exponent the receipt yields' "$yes"
fi

# ------------- Milky Way 21 cm rotation-curve vendor maintenance and mutant controls
# The audit repo is local-only (commit 41eac90, no git remote), so the vendored snapshot is the only
# copy this site can grade. Five arms: a re-sampled served figure, a manifest pinned to different
# receipt bytes, a vendored receipt off its pin, a page numeral the receipt no longer yields, and a
# manifest whose G4 binding contradicts G4 itself. Each fires on its perturbation and keeps its
# untouched control green.

if [ "$MODE" = mwsync ]; then
  [ -d "$MWSRC/run/receipts" ] \
    || { echo "sync-milkyway: no live audit repo at $MWSRC"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  python3 "$MWTOL" --sync-vendor --source "$MWSRC" --root "$REPO" >/dev/null \
    || { echo "sync-milkyway: sync refused"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  python3 src/tools/bundle_docs.py >/dev/null \
    || { echo "sync-milkyway: bundle rebuild failed"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  yes_ 'freshly vendored 21 cm snapshot verifies against sums, pin and cross-pins' \
       "$(yesrc python3 "$MWTOL" --verify-vendor)"
  yes_ 'served 21 cm figures match the re-pinned bytes and their drawn numbers' \
       "$(yesrc python3 "$MWTOL" --check)"
  yes_ 'the re-vendored 21 cm snapshot carries no machine-local path' \
       "$(yesrc python3 "$VSCRUB" --check "$MWVEND")"
  site_currency
  echo " commit harness/vendor/milkyway_21cm and the re-spliced docs/ artifacts"
fi

# mwdir sets MWR to a writable copy of the tree the 21 cm checks read: vendored snapshot, both
# pages, all three served figures. Called as a plain statement, never in a command substitution, so
# the cleanup trap lands on the main shell and the fixture outlives the call.
mwdir(){
  MWT="$(mktemp -d)"; trap 'rm -rf "$MWT"' EXIT
  mkdir -p "$MWT/r/$MWVEND" "$MWT/r/docs/assets/pilots" \
           "$MWT/r/docs/engineering" "$MWT/r/docs/plain-english"
  cp -a "$MWVEND"/. "$MWT/r/$MWVEND/"
  cp "$DOCS/engineering/milkyway-21cm-rotation-curve.md" "$MWT/r/docs/engineering/"
  cp "$DOCS/plain-english/milkyway-21cm-rotation-curve.md" "$MWT/r/docs/plain-english/"
  for g in "$MWFIG1" "$MWFIG2" "$MWFIG3"; do cp "$DOCS/$g" "$MWT/r/docs/$g"; done
  MWR="$MWT/r"
}

if [ "$MODE" = mwfigbytes ]; then
  mwdir; root="$MWR"
  python3 - "$root/docs/$MWFIG2" <<'PY'
import pathlib, sys
f = pathlib.Path(sys.argv[1]); b = bytearray(f.read_bytes()); b[len(b) // 2] ^= 0x01
f.write_bytes(bytes(b))
PY
  yes=no
  out="$(python3 "$MWTOL" --check --root "$root" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"FIG-STALE-PIXELS"* ]] && yes=yes || yes=no
  yes_ 'the 21 cm figure row refuses a served PNG whose bytes left the pinned sample' "$yes"
  yes=no
  out="$(python3 "$MWTOL" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"CHECK-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed 21 cm figures are the audit sample' "$yes"
fi

if [ "$MODE" = mwfigdata ]; then
  mwdir; root="$MWR"
  python3 - "$root/$MWVEND/fig_manifest.json" <<'PY'
import pathlib, sys
f = pathlib.Path(sys.argv[1]); t = f.read_text(encoding="utf-8")
i = t.index('"data_sha256"'); h = t.index(':', i) + 1
d = t.index('"', h) + 1; e = t.index('"', d)
alt = "0" if t[d:e][-1] != "0" else "1"
f.write_text(t[:e - 1] + alt + t[e:], encoding="utf-8")
PY
  yes=no
  out="$(python3 "$MWTOL" --verify-vendor --root "$root" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"FIG-STALE-DATA"* ]] && yes=yes || yes=no
  yes_ 'the 21 cm manifest row refuses a pin tied to a different rotation receipt' "$yes"
  yes=no
  out="$(python3 "$MWTOL" --verify-vendor 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"VERIFY-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed 21 cm manifest vouches for the receipt it names' "$yes"
fi

if [ "$MODE" = mwfigpin ]; then
  mwdir; root="$MWR"
  python3 - "$root/$MWVEND/run/receipts/G0_env.json" <<'PY'
import pathlib, sys
f = pathlib.Path(sys.argv[1]); b = bytearray(f.read_bytes()); b[-3] ^= 0x02
f.write_bytes(bytes(b))
PY
  yes=no
  out="$(python3 "$MWTOL" --verify-vendor --root "$root" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"PIN-MISMATCH"* || "$out" == *"PIN-STALE"* ]] && yes=yes || yes=no
  yes_ 'the 21 cm pin row refuses a vendored receipt that left its digest' "$yes"
  yes=no
  out="$(python3 "$MWTOL" --verify-vendor 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"VERIFY-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed 21 cm pin vouches for the receipts it names' "$yes"
fi

if [ "$MODE" = mwfact ]; then
  mwdir; root="$MWR"
  python3 - "$root/docs/engineering/milkyway-21cm-rotation-curve.md" <<'PY'
import pathlib, sys
f = pathlib.Path(sys.argv[1])
f.write_text(f.read_text(encoding="utf-8").replace("138.435", "138.436"), encoding="utf-8")
PY
  yes=no
  out="$(mw_fact_ok "$root/docs" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"FACT-DRIFT"* ]] && yes=yes || yes=no
  yes_ 'the 21 cm fact row refuses a page whose quoted anchor drifted from the receipt' "$yes"
  yes=no
  out="$(mw_fact_ok "$DOCS" 2>&1)"; rc=$?
  [ $rc -eq 0 ] && yes=yes || yes=no
  yes_ 'control: the committed 21 cm pages quote the numerals the receipt yields' "$yes"
fi

if [ "$MODE" = mwg4cross ]; then
  mwdir; root="$MWR"
  python3 - "$root/$MWVEND/fig_manifest.json" <<'PY'
import json, pathlib, sys
p = pathlib.Path(sys.argv[1]); man = json.loads(p.read_text(encoding="utf-8"))
rel = sorted(man["g4_binding"])[0]
v = man["g4_binding"][rel]
man["g4_binding"][rel] = ("0" if v[-1] != "0" else "1") + v[1:]
p.write_text(json.dumps(man, indent=2, sort_keys=True) + "\n", encoding="utf-8")
PY
  yes=no
  out="$(python3 "$MWTOL" --verify-vendor --root "$root" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"FIG-RECEIPT-CROSS"* ]] && yes=yes || yes=no
  yes_ 'the 21 cm manifest row refuses a G4 binding G4 itself denies' "$yes"
  yes=no
  out="$(python3 "$MWTOL" --verify-vendor 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"VERIFY-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed 21 cm G4 binding matches the figure receipt' "$yes"
fi

# ---- Galaxy Morphology Grad-CAM: three served figures plus the vendored receipts of a
# LOCAL-ONLY audit repo (no git remote), so the vendored snapshot is the only copy this site can
# grade. Five arms: a re-sampled served figure, a manifest pinned to different eval receipt bytes,
# a vendored receipt off its pin, a page numeral the receipt no longer yields, and a manifest
# whose G4 binding contradicts G4 itself. Each fires on its perturbation and keeps its untouched
# control green.

if [ "$MODE" = galsync ]; then
  [ -d "$GALSRC/run/receipts" ] \
    || { echo "sync-galaxy: no live audit repo at $GALSRC"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  python3 "$GALTOL" --sync-vendor --source "$GALSRC" --root "$REPO" >/dev/null \
    || { echo "sync-galaxy: sync refused"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  python3 src/tools/bundle_docs.py >/dev/null \
    || { echo "sync-galaxy: bundle rebuild failed"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  yes_ 'freshly vendored Grad-CAM snapshot verifies against sums, pin and cross-pins' \
       "$(yesrc python3 "$GALTOL" --verify-vendor)"
  yes_ 'served Grad-CAM figures match the re-pinned bytes and their drawn numbers' \
       "$(yesrc python3 "$GALTOL" --check)"
  yes_ 'the re-vendored Grad-CAM snapshot carries no machine-local path' \
       "$(yesrc python3 src/tools/vendor_scrub.py --check "$GALVEND")"
  site_currency
  echo " commit harness/vendor/galaxy_gradcam and the re-spliced docs/ artifacts"
fi

# galfix sets GALR to a writable copy of the tree the Grad-CAM checks read: vendored snapshot, both
# pages, all three served figures. Called as a plain statement, never in a command substitution, so
# the cleanup trap lands on the main shell and the fixture outlives the call.
galfix(){
  GALT="$(mktemp -d)"; trap 'rm -rf "$GALT"' EXIT
  mkdir -p "$GALT/r/$GALVEND" "$GALT/r/docs/assets/pilots" \
           "$GALT/r/docs/engineering" "$GALT/r/docs/plain-english"
  cp -a "$GALVEND"/. "$GALT/r/$GALVEND/"
  cp "$DOCS/engineering/galaxy-morphology-gradcam.md" "$GALT/r/docs/engineering/"
  cp "$DOCS/plain-english/galaxy-morphology-gradcam.md" "$GALT/r/docs/plain-english/"
  for g in "$GALFIG1" "$GALFIG2" "$GALFIG3"; do cp "$DOCS/$g" "$GALT/r/docs/$g"; done
  GALR="$GALT/r"
}

if [ "$MODE" = galfigbytes ]; then
  galfix; root="$GALR"
  python3 - "$root/docs/$GALFIG2" <<'PY'
import pathlib, sys
f = pathlib.Path(sys.argv[1]); b = bytearray(f.read_bytes()); b[len(b) // 2] ^= 0x01
f.write_bytes(bytes(b))
PY
  yes=no
  out="$(python3 "$GALTOL" --check --root "$root" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"FIG-STALE-PIXELS"* ]] && yes=yes || yes=no
  yes_ 'the Grad-CAM figure row refuses a served PNG whose bytes left the pinned sample' "$yes"
  yes=no
  out="$(python3 "$GALTOL" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"CHECK-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed Grad-CAM figures are the audit sample' "$yes"
fi

if [ "$MODE" = galfigdata ]; then
  galfix; root="$GALR"
  python3 - "$root/$GALVEND/fig_manifest.json" <<'PY'
import pathlib, sys
f = pathlib.Path(sys.argv[1]); t = f.read_text(encoding="utf-8")
i = t.index('"data_sha256"'); h = t.index(':', i) + 1
d = t.index('"', h) + 1; e = t.index('"', d)
alt = "0" if t[d:e][-1] != "0" else "1"
f.write_text(t[:e - 1] + alt + t[e:], encoding="utf-8")
PY
  yes=no
  out="$(python3 "$GALTOL" --verify-vendor --root "$root" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"FIG-STALE-DATA"* ]] && yes=yes || yes=no
  yes_ 'the Grad-CAM manifest row refuses a pin tied to different eval receipt bytes' "$yes"
  yes=no
  out="$(python3 "$GALTOL" --verify-vendor 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"VERIFY-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed Grad-CAM manifest vouches for the receipts it names' "$yes"
fi

if [ "$MODE" = galfigpin ]; then
  galfix; root="$GALR"
  python3 - "$root/$GALVEND/run/receipts/G3_eval_physics.json" <<'PY'
import json, pathlib, sys
p = pathlib.Path(sys.argv[1]); rec = json.loads(p.read_text(encoding="utf-8"))
rec["test"]["n"] = rec["test"]["n"] + 1
p.write_text(json.dumps(rec, indent=2) + "\n", encoding="utf-8")
PY
  yes=no
  out="$(python3 "$GALTOL" --verify-vendor --root "$root" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"PIN-MISMATCH"* || "$out" == *"PIN-STALE"* ]] && yes=yes || yes=no
  yes_ 'the Grad-CAM pin row refuses a vendored receipt that left its digest' "$yes"
  yes=no
  out="$(python3 "$GALTOL" --verify-vendor 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"VERIFY-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed Grad-CAM pin vouches for the receipts it names' "$yes"
fi

if [ "$MODE" = galfact ]; then
  galfix; root="$GALR"
  python3 - "$root/docs/engineering/galaxy-morphology-gradcam.md" <<'PY'
import pathlib, sys
f = pathlib.Path(sys.argv[1])
t = f.read_text(encoding="utf-8")
assert "0.8072" in t, "no committed accuracy to perturb"
f.write_text(t.replace("0.8072", "0.8071"), encoding="utf-8")
PY
  yes=no
  out="$(gal_fact_ok "$root/docs" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"FACT-DRIFT"* ]] && yes=yes || yes=no
  yes_ 'the Grad-CAM fact row refuses a page whose quoted accuracy drifted from the receipt' "$yes"
  yes=no
  out="$(gal_fact_ok "$DOCS" 2>&1)"; rc=$?
  [ $rc -eq 0 ] && yes=yes || yes=no
  yes_ 'control: the committed Grad-CAM pages quote the numerals the receipt yields' "$yes"
fi

if [ "$MODE" = galg4cross ]; then
  galfix; root="$GALR"
  python3 - "$root/$GALVEND/fig_manifest.json" <<'PY'
import json, pathlib, sys
p = pathlib.Path(sys.argv[1]); man = json.loads(p.read_text(encoding="utf-8"))
rel = sorted(man["g4_binding"])[0]
v = man["g4_binding"][rel]
man["g4_binding"][rel] = ("0" if v[-1] != "0" else "1") + v[1:]
p.write_text(json.dumps(man, indent=2, sort_keys=True) + "\n", encoding="utf-8")
PY
  yes=no
  out="$(python3 "$GALTOL" --verify-vendor --root "$root" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"FIG-RECEIPT-CROSS"* ]] && yes=yes || yes=no
  yes_ 'the Grad-CAM manifest row refuses a G4 binding G4 itself denies' "$yes"
  yes=no
  out="$(python3 "$GALTOL" --verify-vendor 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"VERIFY-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed Grad-CAM G4 binding matches the figure receipt' "$yes"
fi

if [ "$MODE" = sbfsync ]; then
  [ -d "$SBFSRC/run/receipts" ] \
    || { echo "sync-seti-far: no live audit repo at $SBFSRC"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  python3 "$SBFTOL" --sync-vendor --source "$SBFSRC" --root "$REPO" >/dev/null \
    || { echo "sync-seti-far: sync refused"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  python3 src/tools/bundle_docs.py >/dev/null \
    || { echo "sync-seti-far: bundle rebuild failed"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  yes_ 'freshly vendored SETI broadband snapshot verifies against sums, pin and cross-pins' \
       "$(yesrc python3 "$SBFTOL" --verify-vendor)"
  yes_ 'served SETI broadband figures match the re-pinned bytes and their drawn numbers' \
       "$(yesrc python3 "$SBFTOL" --check)"
  yes_ 'the re-vendored SETI broadband snapshot carries no machine-local path' \
       "$(yesrc python3 src/tools/vendor_scrub.py --check "$SBFVEND")"
  site_currency
  echo " commit harness/vendor/seti_far and the re-spliced docs/ artifacts"
fi

# sbffix sets SBFt to a writable copy of the tree the SETI broadband checks read: vendored snapshot,
# both pages, all three served figures. Called as a plain statement, never in a command
# substitution, so the cleanup trap lands on the main shell and the fixture outlives the call.
sbffix(){
  SBFt="$(mktemp -d)"; trap 'rm -rf "$SBFt"' EXIT
  mkdir -p "$SBFt/r/$SBFVEND" "$SBFt/r/docs/assets/pilots" \
           "$SBFt/r/docs/engineering" "$SBFt/r/docs/plain-english"
  cp -a "$SBFVEND"/. "$SBFt/r/$SBFVEND/"
  cp "$DOCS/engineering/seti-broadband-far-bakeoff.md" "$SBFt/r/docs/engineering/"
  cp "$DOCS/plain-english/seti-broadband-far-bakeoff.md" "$SBFt/r/docs/plain-english/"
  for g in "$SBFFIG1" "$SBFFIG2" "$SBFFIG3"; do cp "$DOCS/$g" "$SBFt/r/docs/$g"; done
  SBFR="$SBFt/r"
}

if [ "$MODE" = sbffigbytes ]; then
  sbffix; root="$SBFR"
  python3 - "$root/docs/$SBFFIG2" <<'PY'
import pathlib, sys
f = pathlib.Path(sys.argv[1]); b = bytearray(f.read_bytes()); b[len(b) // 2] ^= 0x01
f.write_bytes(bytes(b))
PY
  yes=no
  out="$(python3 "$SBFTOL" --check --root "$root" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"FIG-STALE-PIXELS"* ]] && yes=yes || yes=no
  yes_ 'the SETI broadband figure row refuses a served PNG whose bytes left the pinned sample' "$yes"
  yes=no
  out="$(python3 "$SBFTOL" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"CHECK-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed SETI broadband figures are the audit sample' "$yes"
fi

if [ "$MODE" = sbffigdata ]; then
  sbffix; root="$SBFR"
  python3 - "$root/$SBFVEND/fig_manifest.json" <<'PY'
import pathlib, sys
f = pathlib.Path(sys.argv[1]); t = f.read_text(encoding="utf-8")
i = t.index('"data_sha256"'); h = t.index(':', i) + 1
d = t.index('"', h) + 1; e = t.index('"', d)
alt = "0" if t[d:e][-1] != "0" else "1"
f.write_text(t[:e - 1] + alt + t[e:], encoding="utf-8")
PY
  yes=no
  out="$(python3 "$SBFTOL" --verify-vendor --root "$root" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"FIG-STALE-DATA"* ]] && yes=yes || yes=no
  yes_ 'the SETI broadband manifest row refuses a pin tied to different bake-off receipt bytes' "$yes"
  yes=no
  out="$(python3 "$SBFTOL" --verify-vendor 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"CHECK-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed SETI broadband manifest vouches for the receipts it names' "$yes"
fi

if [ "$MODE" = sbffigpin ]; then
  sbffix; root="$SBFR"
  python3 - "$root/$SBFVEND/run/receipts/G3_bakeoff_physics.json" <<'PY'
import json, pathlib, sys
p = pathlib.Path(sys.argv[1]); rec = json.loads(p.read_text(encoding="utf-8"))
rec["val"]["n_pos_per_class"] = rec["val"]["n_pos_per_class"] + 1
p.write_text(json.dumps(rec, indent=2) + "\n", encoding="utf-8")
PY
  yes=no
  out="$(python3 "$SBFTOL" --verify-vendor --root "$root" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"PIN-MISMATCH"* || "$out" == *"PIN-STALE"* ]] && yes=yes || yes=no
  yes_ 'the SETI broadband pin row refuses a vendored receipt that left its digest' "$yes"
  yes=no
  out="$(python3 "$SBFTOL" --verify-vendor 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"CHECK-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed SETI broadband pin vouches for the receipts it names' "$yes"
fi

if [ "$MODE" = sbffact ]; then
  sbffix; root="$SBFR"
  python3 - "$root/docs/engineering/seti-broadband-far-bakeoff.md" <<'PY'
import pathlib, sys
f = pathlib.Path(sys.argv[1])
t = f.read_text(encoding="utf-8")
assert "0.975023" in t, "no committed ROC-AUC to perturb"
f.write_text(t.replace("0.975023", "0.975022"), encoding="utf-8")
PY
  yes=no
  out="$(sbf_fact_ok "$root/docs" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"FACT-DRIFT"* ]] && yes=yes || yes=no
  yes_ 'the SETI broadband fact row refuses a page whose quoted ROC-AUC drifted from the receipt' "$yes"
  yes=no
  out="$(sbf_fact_ok "$DOCS" 2>&1)"; rc=$?
  [ $rc -eq 0 ] && yes=yes || yes=no
  yes_ 'control: the committed SETI broadband pages quote the numerals the receipt yields' "$yes"
fi

if [ "$MODE" = sbfg4cross ]; then
  sbffix; root="$SBFR"
  python3 - "$root/$SBFVEND/fig_manifest.json" <<'PY'
import json, pathlib, sys
p = pathlib.Path(sys.argv[1]); man = json.loads(p.read_text(encoding="utf-8"))
rel = sorted(man["g4_binding"])[0]
v = man["g4_binding"][rel]
man["g4_binding"][rel] = ("0" if v[-1] != "0" else "1") + v[1:]
p.write_text(json.dumps(man, indent=2, sort_keys=True) + "\n", encoding="utf-8")
PY
  yes=no
  out="$(python3 "$SBFTOL" --verify-vendor --root "$root" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"FIG-RECEIPT-CROSS"* ]] && yes=yes || yes=no
  yes_ 'the SETI broadband manifest row refuses a G4 binding G4 itself denies' "$yes"
  yes=no
  out="$(python3 "$SBFTOL" --verify-vendor 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"CHECK-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed SETI broadband G4 binding matches the figure receipt' "$yes"
fi

if [ "$MODE" = cpsync ]; then
  [ -d "$CPSRC/run/receipts" ] \
    || { echo "sync-commensal: no live audit repo at $CPSRC"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  python3 "$CPTOL" --sync-vendor --source "$CPSRC" --root "$REPO" >/dev/null \
    || { echo "sync-commensal: sync refused"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  python3 src/tools/bundle_docs.py >/dev/null \
    || { echo "sync-commensal: bundle rebuild failed"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  yes_ 'freshly vendored commensal-pointing snapshot verifies against sums, pin and cross-pins' \
       "$(yesrc python3 "$CPTOL" --verify-vendor)"
  yes_ 'served commensal-pointing figures match the re-pinned bytes and their recorded geometry' \
       "$(yesrc python3 "$CPTOL" --check)"
  yes_ 'the re-vendored commensal-pointing snapshot carries no machine-local path' \
       "$(yesrc python3 src/tools/vendor_scrub.py --check "$CPVEND")"
  site_currency
  echo " commit harness/vendor/commensal_pointing and the re-spliced docs/ artifacts"
fi

# cpfix sets CPt to a writable copy of the tree the commensal checks read: vendored snapshot,
# both pages, all three served figures. Called as a plain statement, never in a command
# substitution, so the cleanup trap lands on the main shell and the fixture outlives the call.
cpfix(){
  CPt="$(mktemp -d)"; trap 'rm -rf "$CPt"' EXIT
  mkdir -p "$CPt/r/$CPVEND" "$CPt/r/docs/assets/pilots" \
           "$CPt/r/docs/engineering" "$CPt/r/docs/plain-english"
  cp -a "$CPVEND"/. "$CPt/r/$CPVEND/"
  cp "$DOCS/engineering/commensal-pointing-rfi-ranker.md" "$CPt/r/docs/engineering/"
  cp "$DOCS/plain-english/commensal-pointing-rfi-ranker.md" "$CPt/r/docs/plain-english/"
  for g in "$CPFIG1" "$CPFIG2" "$CPFIG3"; do cp "$DOCS/$g" "$CPt/r/docs/$g"; done
  CPR="$CPt/r"
}

if [ "$MODE" = cpfigbytes ]; then
  cpfix; root="$CPR"
  python3 - "$root/docs/$CPFIG2" <<'PY'
import pathlib, sys
f = pathlib.Path(sys.argv[1]); b = bytearray(f.read_bytes()); b[len(b) // 2] ^= 0x01
f.write_bytes(bytes(b))
PY
  yes=no
  out="$(python3 "$CPTOL" --check --root "$root" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"FIG-STALE-DATA"* ]] && yes=yes || yes=no
  yes_ 'the commensal-pointing figure row refuses a served PNG whose bytes left the pinned sample' "$yes"
  yes=no
  out="$(python3 "$CPTOL" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"CHECK-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed commensal-pointing figures are the audit sample' "$yes"
fi

if [ "$MODE" = cpfigdata ]; then
  cpfix; root="$CPR"
  python3 - "$root/$CPVEND/fig_manifest.json" <<'PY'
import pathlib, sys
f = pathlib.Path(sys.argv[1]); t = f.read_text(encoding="utf-8")
i = t.index('"data_sha256"'); h = t.index(':', i) + 1
d = t.index('"', h) + 1; e = t.index('"', d)
alt = "0" if t[d:e][-1] != "0" else "1"
f.write_text(t[:e - 1] + alt + t[e:], encoding="utf-8")
PY
  yes=no
  out="$(python3 "$CPTOL" --check --root "$root" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"receipt facts no longer match fig_manifest.json"* ]] && yes=yes || yes=no
  yes_ 'the commensal-pointing manifest row refuses a data pin tied to different receipt bytes' "$yes"
  yes=no
  out="$(python3 "$CPTOL" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"CHECK-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed commensal-pointing data pin vouches for the receipts it names' "$yes"
fi

if [ "$MODE" = cppin ]; then
  cpfix; root="$CPR"
  python3 - "$root/$CPVEND/download_receipts.json" <<'PY'
import json, pathlib, sys
p = pathlib.Path(sys.argv[1]); rec = json.loads(p.read_text(encoding="utf-8"))
rec["download_budget_bytes"] = rec["download_budget_bytes"] + 1
p.write_text(json.dumps(rec, indent=2) + "\n", encoding="utf-8")
PY
  yes=no
  out="$(python3 "$CPTOL" --check --root "$root" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"PIN-STALE"* ]] && yes=yes || yes=no
  yes_ 'the commensal-pointing pin row refuses a vendored receipt that left its digest' "$yes"
  yes=no
  out="$(python3 "$CPTOL" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"CHECK-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed commensal-pointing pin vouches for the receipts it names' "$yes"
fi

if [ "$MODE" = cpfact ]; then
  cpfix; root="$CPR"
  python3 - "$root/docs/engineering/commensal-pointing-rfi-ranker.md" <<'PY'
import pathlib, sys
f = pathlib.Path(sys.argv[1])
t = f.read_text(encoding="utf-8")
assert "0.970339" in t, "no committed ROC-AUC to perturb"
f.write_text(t.replace("0.970339", "0.970338"), encoding="utf-8")
PY
  yes=no
  out="$(cp_fact_ok "$root/docs" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"FACT-DRIFT"* ]] && yes=yes || yes=no
  yes_ 'the commensal-pointing fact row refuses a page whose quoted ROC-AUC drifted from the receipt' "$yes"
  yes=no
  out="$(cp_fact_ok "$DOCS" 2>&1)"; rc=$?
  [ $rc -eq 0 ] && yes=yes || yes=no
  yes_ 'control: the committed commensal-pointing pages quote the numerals the receipt yields' "$yes"
fi

if [ "$MODE" = cpg4cross ]; then
  cpfix; root="$CPR"
  python3 - "$root/$CPVEND/fig_manifest.json" <<'PY'
import json, pathlib, sys
p = pathlib.Path(sys.argv[1]); man = json.loads(p.read_text(encoding="utf-8"))
fig = sorted(man["figures"], key=lambda x: x["key"])[0]
fig["g4_bytes"] = fig["g4_bytes"] + 1
p.write_text(json.dumps(man, indent=2, sort_keys=True) + "\n", encoding="utf-8")
PY
  yes=no
  out="$(python3 "$CPTOL" --check --root "$root" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"FIG-RECEIPT-CROSS"* ]] && yes=yes || yes=no
  yes_ 'the commensal-pointing manifest row refuses a G4 binding G4 itself denies' "$yes"
  yes=no
  out="$(python3 "$CPTOL" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"CHECK-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed commensal-pointing G4 binding matches the figure receipt' "$yes"
fi

if [ "$MODE" = cgnsync ]; then
  [ -d "$CGNSRC/run/receipts" ] \
    || { echo "sync-commensal-gen: no live audit repo at $CGNSRC"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  python3 "$CGNTOOL" --sync-vendor --source "$CGNSRC" --root "$REPO" >/dev/null \
    || { echo "sync-commensal-gen: sync refused"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  python3 src/tools/bundle_docs.py >/dev/null \
    || { echo "sync-commensal-gen: bundle rebuild failed"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  yes_ 'freshly vendored commensal generalization snapshot verifies against sums, pin and cross-pins' \
       "$(yesrc python3 "$CGNTOOL" --verify-vendor)"
  yes_ 'the re-derived contract cross-binding still matches the vendored contract and G3 bytes' \
       "$(yesrc python3 "$CGNTOOL" --check)"
  yes_ 'the re-vendored commensal generalization snapshot carries no machine-local path' \
       "$(yesrc python3 src/tools/vendor_scrub.py --check "$CGNVEND")"
  yes_ 'the re-vendored commensal generalization pages still quote the receipt numerals' \
       "$(yesrc cgn_fact_ok "$REPO")"
  site_currency
  echo " commit harness/vendor/commensal_gen and the re-spliced docs/ artifacts"
fi

# cgnfix sets CGNt to a writable copy of the tree the generalization checks read: the vendored
# snapshot and both pages. Called as a plain statement, never in a command substitution, so the
# cleanup trap lands on the main shell and the fixture outlives the call.
cgnfix(){
  CGNt="$(mktemp -d)"; trap 'rm -rf "$CGNt"' EXIT
  mkdir -p "$CGNt/r/$CGNVEND" "$CGNt/r/docs/engineering" "$CGNt/r/docs/plain-english"
  cp -a "$CGNVEND"/. "$CGNt/r/$CGNVEND/"
  for pg in $CGNPAGES; do cp "$DOCS/$pg" "$CGNt/r/docs/$pg"; done
  CGNR="$CGNt/r"
}

if [ "$MODE" = cgnpin ]; then
  cgnfix; root="$CGNR"
  python3 - "$root/$CGNVEND/run/receipts/G3_evaluation.json" <<'PY'
import json, pathlib, sys
p = pathlib.Path(sys.argv[1]); rec = json.loads(p.read_text(encoding="utf-8"))
assert isinstance(rec["dataset"]["nchans"], int), "no committed channel count to perturb"
rec["dataset"]["nchans"] = rec["dataset"]["nchans"] + 1
p.write_text(json.dumps(rec, indent=2, sort_keys=True) + "\n", encoding="utf-8")
PY
  yes=no
  out="$(python3 "$CGNTOOL" --verify-vendor --root "$root" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"PIN-MISMATCH"* ]] && yes=yes || yes=no
  yes_ 'the commensal generalization pin row refuses a vendored receipt that left its digest' "$yes"
  yes=no
  out="$(python3 "$CGNTOOL" --verify-vendor 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"VERIFY-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed commensal generalization snapshot is the receipt bytes it pins' "$yes"
fi

if [ "$MODE" = cgncontract ]; then
  cgnfix; root="$CGNR"
  python3 - "$root/$CGNVEND/contract_manifest.json" <<'PY'
import json, pathlib, sys
p = pathlib.Path(sys.argv[1]); man = json.loads(p.read_text(encoding="utf-8"))
h = man["dev_source_head"]
man["dev_source_head"] = ("0" if h[0] != "0" else "1") + h[1:]
p.write_text(json.dumps(man, indent=2, sort_keys=True) + "\n", encoding="utf-8")
PY
  yes=no
  out="$(python3 "$CGNTOOL" --check --root "$root" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"CONTRACT-CROSS"* ]] && yes=yes || yes=no
  yes_ 'the commensal generalization cross-binding row refuses a manifest whose dev provenance left the contract' "$yes"
  yes=no
  out="$(python3 "$CGNTOOL" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"CHECK-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed commensal generalization manifest binds contract, dev HEAD and G3 outcome' "$yes"
fi

if [ "$MODE" = cgnfact ]; then
  cgnfix; root="$CGNR"
  python3 - "$root/docs/engineering/commensal-pointing-rfi-generalization.md" <<'PY'
import pathlib, sys
f = pathlib.Path(sys.argv[1])
t = f.read_text(encoding="utf-8")
assert "0.861" in t, "no committed unseen-band recall to perturb"
f.write_text(t.replace("0.861", "0.862"), encoding="utf-8")
PY
  yes=no
  out="$(cgn_fact_ok "$root" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"FACT-DRIFT"* ]] && yes=yes || yes=no
  yes_ 'the commensal generalization fact row refuses a page whose quoted recall drifted from the receipt' "$yes"
  yes=no
  out="$(cgn_fact_ok "$REPO" 2>&1)"; rc=$?
  [ $rc -eq 0 ] && yes=yes || yes=no
  yes_ 'control: the committed commensal generalization pages quote the numerals the receipt yields' "$yes"
fi

if [ "$MODE" = cgnprereg ]; then
  cgnfix; root="$CGNR"
  python3 - "$root/$CGNVEND/PREREGISTRATION.md" <<'PY'
import pathlib, sys
f = pathlib.Path(sys.argv[1])
t = f.read_text(encoding="utf-8")
f.write_text(t + "\n<!-- governance line added after the audit closed -->\n", encoding="utf-8")
PY
  yes=no
  out="$(python3 "$CGNTOOL" --check --root "$root" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"PREREG-DRIFT"* ]] && yes=yes || yes=no
  yes_ 'the commensal generalization preregistration row refuses governance text that left its pin' "$yes"
  yes=no
  out="$(python3 "$CGNTOOL" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"CHECK-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed commensal generalization preregistration matches the pin its manifest records' "$yes"
fi


if [ "$MODE" = hpsync ]; then
  [ -f "$HTSRC/run/module2/audit_manifest.json" ] \
    || { echo "sync-htru2: no live audit repo at $HTSRC"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  python3 "$HTVTOOL" --sync-vendor --source "$HTSRC" --root "$REPO" >/dev/null \
    || { echo "sync-htru2: sync refused"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  python3 "$HTDOCGEN" --write --root "$REPO" >/dev/null \
    || { echo "sync-htru2: page regeneration refused"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  python3 src/tools/bundle_docs.py >/dev/null \
    || { echo "sync-htru2: bundle rebuild failed"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  yes_ 'freshly vendored HTRU2 snapshot verifies against sums, pin and the score-stream digests' \
       "$(yesrc python3 "$HTVTOOL" --verify-vendor)"
  yes_ 'the re-vendored HTRU2 manifest re-derives the lock, protocol and mutant bindings' \
       "$(yesrc python3 "$HTVTOOL" --check)"
  yes_ 'the served HTRU2 pages match the re-vendored receipts byte-for-byte' \
       "$(yesrc python3 "$HTDOCGEN" --check)"
  yes_ 'the re-vendored HTRU2 pages still quote the receipt numerals' \
       "$(yesrc htru2_fact_ok "$REPO")"
  yes_ 'the re-vendored HTRU2 snapshot carries no machine-local path' \
       "$(yesrc python3 src/tools/vendor_scrub.py --check "$HTVEND")"
  site_currency
  echo " commit harness/vendor/htru2 and the re-spliced docs/ artifacts"
fi

if [ "$MODE" = cpsync ]; then
  [ -f "$CSRC/run/preflight/SHA256SUMS" ] \
    || { echo "sync-chime: no live audit repo at $CSRC"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  python3 "$CVTOOL" --sync-vendor --source "$CSRC" --root "$REPO" >/dev/null \
    || { echo "sync-chime: sync refused"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  python3 "$CDOCGEN" --write --root "$REPO" >/dev/null \
    || { echo "sync-chime: page regeneration refused"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  python3 src/tools/bundle_docs.py >/dev/null \
    || { echo "sync-chime: bundle rebuild failed"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  yes_ 'freshly vendored CHIME snapshot verifies against sums, pin and the audit digests' \
       "$(yesrc python3 "$CVTOOL" --verify-vendor --root "$REPO")"
  yes_ 'the re-vendored CHIME manifest re-derives the seam, both sweeps, the packet and marginals' \
       "$(yesrc python3 "$CVTOOL" --check --root "$REPO")"
  yes_ 'the re-vendored CHIME pages match the re-spliced pages byte-for-byte' \
       "$(yesrc python3 "$CDOCGEN" --check --root "$REPO")"
  yes_ 'the re-vendored CHIME pages still quote the receipt numerals' \
       "$(yesrc chime_fact_ok "$REPO")"
  yes_ 'the re-vendored CHIME snapshot carries no machine-local path' \
       "$(yesrc python3 src/tools/vendor_scrub.py --check "$CVEND")"
  site_currency
  echo " commit harness/vendor/chime_frb_cat2 and the re-spliced docs/ artifacts"
fi

# htru2fix sets HPR to a writable copy of everything the HTRU2 checks read: the vendored snapshot,
# both pages and the three site files. Called as a plain statement, never in a command substitution,
# so the cleanup trap lands on the main shell and the fixture outlives the call.
htru2fix(){
  HPT="$(mktemp -d)"; trap 'rm -rf "$HPT"' EXIT
  mkdir -p "$HPT/r/$HTVEND" "$HPT/r/docs/engineering" "$HPT/r/docs/plain-english"
  cp -a "$HTVEND"/. "$HPT/r/$HTVEND/"
  for pg in $HTPAGES; do cp "$DOCS/$pg" "$HPT/r/docs/$pg"; done
  cp docs/index.html "$HPT/r/docs/index.html"
  cp docs/llms.txt "$HPT/r/docs/llms.txt"
  cp README.md "$HPT/r/README.md"
  HPR="$HPT/r"
}

if [ "$MODE" = hppin ]; then
  htru2fix; root="$HPR"
  python3 - "$root/$HTVEND/run/preflight/splits.json" <<'PY' || { echo "htru2 scores arm: no split numeral to perturb"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import json, pathlib, sys
p = pathlib.Path(sys.argv[1]); d = json.loads(p.read_text(encoding="utf-8"))
assert isinstance(d.get("max_group_size"), int), "no committed group size to perturb"
d["max_group_size"] = d["max_group_size"] + 1
p.write_text(json.dumps(d, indent=2, sort_keys=True) + "\n", encoding="utf-8")
PY
  yes=no
  out="$(python3 "$HTVTOOL" --verify-vendor --root "$root" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"DATA-CROSS"* ]] && [[ "$out" == *"max_group_size"* ]] \
    && yes=yes || yes=no
  yes_ 'the HTRU2 score-stream row refuses a vendored split definition the duplicate audit denies' "$yes"
  yes=no
  out="$(python3 "$HTVTOOL" --verify-vendor 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"VERIFY-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed HTRU2 snapshot is the receipt and float64 bytes it pins' "$yes"
fi

if [ "$MODE" = hpmanifest ]; then
  htru2fix; root="$HPR"
  python3 - "$root/$HTVEND/audit_manifest.json" <<'PY' || { echo "htru2 manifest arm: no verdict field to perturb"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import json, pathlib, sys
p = pathlib.Path(sys.argv[1]); d = json.loads(p.read_text(encoding="utf-8"))
assert d.get("outcome", "").startswith("M2G PASS="), "no committed outcome tally to perturb"
d["outcome"] = d["outcome"].replace("PASS=13 FAIL=0", "PASS=12 FAIL=1", 1)
p.write_text(json.dumps(d, indent=2, sort_keys=True) + "\n", encoding="utf-8")
PY
  yes=no
  out="$(python3 "$HTVTOOL" --verify-vendor --root "$root" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"PIN-MISMATCH"* ]] && yes=yes || yes=no
  yes_ 'the HTRU2 manifest row refuses an audit verdict the pin does not carry' "$yes"
  yes=no
  out="$(python3 "$HTVTOOL" --verify-vendor 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"VERIFY-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed HTRU2 manifest is the verdict its pin digests' "$yes"
fi

if [ "$MODE" = hpfact ]; then
  htru2fix; root="$HPR"
  python3 - "$root/docs/engineering/htru2-pulsar-governance.md" <<'PY' || { echo "htru2 fact arm: no numeral to perturb"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import pathlib, re, sys
f = pathlib.Path(sys.argv[1]); t = f.read_text(encoding="utf-8")
if "0.8689" not in t:
    raise SystemExit(1)
f.write_text(t.replace("0.8689", "0.8688"), encoding="utf-8")
PY
  yes=no
  out="$(python3 "$HTVTOOL" --facts --root "$root" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"FACT-DRIFT"* ]] && yes=yes || yes=no
  yes_ 'the HTRU2 fact row refuses a page whose quoted test recall drifted from the receipt' "$yes"
  yes=no
  out="$(python3 "$HTVTOOL" --facts 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"FACT-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed HTRU2 pages quote the numerals the receipts yield' "$yes"
fi

if [ "$MODE" = hpprereg ]; then
  htru2fix; root="$HPR"
  python3 - "$root/$HTVEND/PREREGISTRATION.md" <<'PY' || { echo "htru2 prereg arm: no pinned pre-registration to stale"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import pathlib, sys
f = pathlib.Path(sys.argv[1])
f.write_text(f.read_text(encoding="utf-8") + "\n<!-- governance line added after the audit closed -->\n", encoding="utf-8")
PY
  yes=no
  out="$(python3 "$HTVTOOL" --check --root "$root" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"AUDIT-CROSS"* ]] && [[ "$out" == *"docs_sha256"* ]] \
    && yes=yes || yes=no
  yes_ 'the HTRU2 pre-registration row refuses governance text that left its pin' "$yes"
  yes=no
  out="$(python3 "$HTVTOOL" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"CHECK-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed HTRU2 pre-registration matches the digest its manifest records' "$yes"
fi

if [ "$MODE" = hpmutok ]; then
  htru2fix; root="$HPR"
  python3 - "$root/$HTVEND/run/mutants/m4_label_shuffle.json" <<'PY' || { echo "htru2 mutant arm: no shuffled draw to lift"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import json, pathlib, sys
p = pathlib.Path(sys.argv[1]); d = json.loads(p.read_text(encoding="utf-8"))
assert isinstance(d.get("max_cap"), float) and d["arms"], "no collapse cap to lower"
d["max_cap"] = min(a["max"] for a in d["arms"].values()) - 0.05
p.write_text(json.dumps(d, indent=2, sort_keys=True) + "\n", encoding="utf-8")
PY
  yes=no
  out="$(python3 "$HTVTOOL" --check --root "$root" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"MUTANT-CROSS"* ]] && [[ "$out" == *"collapsed flag disagrees"* ]] \
    && yes=yes || yes=no
  yes_ 'the HTRU2 mutant row refuses a shuffle receipt whose band denies its own collapse cap' "$yes"
  yes=no
  out="$(python3 "$HTVTOOL" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"CHECK-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed HTRU2 label-shuffle receipt is inside the collapse band it claims' "$yes"
fi

if [ "$MODE" = hpleak ]; then
  htru2fix; root="$HPR"
  python3 - "$root/$HTVEND/run/mutants/m6_feature_leak.json" <<'PY' || { echo "htru2 leak arm: no csv digest to rewrite"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import json, pathlib, sys
p = pathlib.Path(sys.argv[1]); d = json.loads(p.read_text(encoding="utf-8"))
green = json.loads((p.parent.parent / "module2/bakeoff_receipt.json").read_text(encoding="utf-8"))
hits = [c for c in d["cells"] if "label_leak" in c["features"]]
assert len(hits) == 1 and len(green.get("csv_sha256", "")) == 64, "no injected leak cell to re-anchor"
hits[0]["csv_sha256"] = green["csv_sha256"]
p.write_text(json.dumps(d, indent=2, sort_keys=True) + "\n", encoding="utf-8")
PY
  yes=no
  out="$(python3 "$HTVTOOL" --check --root "$root" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"MUTANT-CROSS"* ]] && [[ "$out" == *"no out-of-band CSV"* ]] \
    && yes=yes || yes=no
  yes_ 'the HTRU2 leak row refuses an injected arm claiming the pinned table it never scored on' "$yes"
  yes=no
  out="$(python3 "$HTVTOOL" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"CHECK-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed HTRU2 leaked-feature run reports on the csv its pin seals' "$yes"
fi

if [ "$MODE" = hpsite ]; then
  htru2fix; root="$HPR"
  python3 - "$root/docs/index.html" <<'PY' || { echo "htru2 site arm: no headline numeral to perturb"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import pathlib, sys
f = pathlib.Path(sys.argv[1]); t = f.read_text(encoding="utf-8")
if "17,898" not in t:
    raise SystemExit(1)
f.write_text(t.replace("17,898", "17,897", 1), encoding="utf-8")
PY
  yes=no
  out="$(python3 "$HTVTOOL" --site --root "$root" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"SITE-DRIFT"* ]] && yes=yes || yes=no
  yes_ 'the HTRU2 site row refuses an index card quoting a row count the receipts do not print' "$yes"
  yes=no
  out="$(python3 "$HTVTOOL" --site 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"SITE-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed index card, README row and llms.txt entry match the receipts' "$yes"
fi


# vffix copies the VectorFall snapshot, its two generated pages, the three site files and the tool
# tree into one writable root: a VectorFall mutant perturbs exactly one artifact in one copy, and the
# control grades the committed tree, so a red blames the perturbation and not the rule.
vffix(){
  VFT="$(mktemp -d)"; trap 'rm -rf "$VFT" "$TMP"' EXIT
  mkdir -p "$VFT/r/$VFVEND" "$VFT/r/docs/engineering" "$VFT/r/docs/plain-english"
  cp -a "$VFVEND"/. "$VFT/r/$VFVEND/"
  for pg in $VFPAGES; do cp "$DOCS/$pg" "$VFT/r/docs/$pg"; done
  cp docs/index.html "$VFT/r/docs/index.html"
  cp docs/llms.txt "$VFT/r/docs/llms.txt"
  cp README.md "$VFT/r/README.md"
  VFR="$VFT/r"
}

if [ "$MODE" = vffact ]; then
  # The false green this arm kills is a page that keeps its prose and its row count while one figure
  # stops being what the receipts say: a hand-edited digest or verdict still renders as a clean page,
  # because every other row matches the manifest.
  vffix
  python3 - "$VFR/docs/engineering/vectorfall-promotion-gate.md" <<'PY' || { echo "vf fact arm: no derived value to perturb"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import pathlib, sys
p = pathlib.Path(sys.argv[1]); t = p.read_text(encoding="utf-8")
for val, alt in (("34cc3c872dcd", "34cc3c872dce"), ("e565d488f0cc", "e565d488f0cd"),
                 ("INDETERMINATE", "INDETERMINATX")):
    if val in t:
        # Every occurrence, not one: the table row and the prose quote the same digest, and editing
        # only the row leaves the other copy to satisfy the law while the page already lies.
        p.write_text(t.replace(val, alt), encoding="utf-8")
        raise SystemExit(0)
raise SystemExit(1)
PY
  yes=no
  out="$(python3 "$VFTOOL" --facts --root "$VFR" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"FACT-DRIFT"* ]] && yes=yes || yes=no
  yes_ 'the VectorFall fact law refuses a page quoting a digest its receipts never printed' "$yes"
  yes=no
  out="$(vf_fact_ok "$REPO" 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"FACT-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed VectorFall pages quote the figures their receipts yield' "$yes"
fi

if [ "$MODE" = vfvendor ]; then
  # The false green this arm kills is a vendored byte that moved after the pin was written: the pages
  # stay a faithful reading of the snapshot, and the snapshot is no longer the bytes the studies sealed.
  vffix
  python3 - "$VFR/$VFVEND/eval01/receipts/step3_official_grade_report.json" <<'PY' || { echo "vf vendor arm: no vendored grade report to perturb"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import json, pathlib, sys
p = pathlib.Path(sys.argv[1])
d = json.loads(p.read_text(encoding="utf-8"))
dig = str(d.get("receipts_sha256") or "")
if not dig.startswith("sha256:") or len(dig) < 16:
    raise SystemExit(1)
tail = "0" if dig[-1] != "0" else "1"
p.write_text(json.dumps({**d, "receipts_sha256": dig[:-1] + tail},
                        sort_keys=True, indent=1) + "\n", encoding="utf-8")
PY
  yes=no
  out="$(python3 "$VFTOOL" --verify-vendor --root "$VFR" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"SUMS-DRIFT"* ]] && yes=yes || yes=no
  yes_ 'the VectorFall snapshot law refuses a vendored grade report that no longer hashes to its sums' "$yes"
  yes=no
  out="$(python3 "$VFTOOL" --verify-vendor 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"VERIFY-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed VectorFall snapshot hashes to its own sums and pin' "$yes"
fi

if [ "$MODE" = vfpin ]; then
  # The false green this arm kills is a pin whose bytes no longer hash to its own signature: every
  # vendored file still verifies, so the snapshot reads as sealed while the record naming the freeze
  # it came from is forged.
  vffix
  python3 - "$VFR/$VFVEND/pin.json" <<'PY' || { echo "vf pin arm: pin.json's own hash is already zeroed"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import json, pathlib, sys
p = pathlib.Path(sys.argv[1])
d = json.loads(p.read_text(encoding="utf-8"))
if d["pin_sha256"] == "0" * 64:
    raise SystemExit(1)
p.write_text(json.dumps({**d, "pin_sha256": "0" * 64}, sort_keys=True, indent=1) + "\n", encoding="utf-8")
PY
  yes=no
  out="$(python3 "$VFTOOL" --verify-vendor --root "$VFR" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"PIN-FORMAT"* ]] && yes=yes || yes=no
  yes_ 'the VectorFall snapshot law refuses a pin whose bytes do not hash to its own signature' "$yes"
  yes=no
  out="$(python3 "$VFTOOL" --verify-vendor 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"VERIFY-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed VectorFall pin still covers its own bytes' "$yes"
fi

if [ "$MODE" = vfmanifest ]; then
  # The false green this arm kills is an audit manifest whose verdict no longer follows from the
  # receipts it summarises: every digest matches, the pages quote the kept verdict, and nothing on the
  # surface says the verdict was hand-edited after the run.
  vffix
  python3 - "$VFR/$VFVEND/audit_manifest.json" <<'PY' || { echo "vf manifest arm: no verdict to perturb"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import pathlib, sys
p = pathlib.Path(sys.argv[1]); t = p.read_text(encoding="utf-8")
if "INDETERMINATE" not in t:
    raise SystemExit(1)
p.write_text(t.replace("INDETERMINATE", "INDETERMINATX"), encoding="utf-8")
PY
  yes=no
  out="$(python3 "$VFTOOL" --check --root "$VFR" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"MANIFEST-STALE"* ]] && yes=yes || yes=no
  yes_ 'the VectorFall manifest law refuses a verdict the vendored receipts do not re-derive' "$yes"
  yes=no
  out="$(python3 "$VFTOOL" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"CHECK-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed VectorFall manifest re-derives from the vendored bytes' "$yes"
fi

if [ "$MODE" = vfsealed ]; then
  # The false green this arm kills is the answer key riding into the snapshot: every row in
  # SHA256SUMS still matches its file, so the site would serve the graded answers of a sealed holdout
  # while every integrity row reads green.
  vffix
  mkdir -p "$VFR/$VFVEND/eval01/holdout_eval"
  printf '{\n "synthetic": "graded answer material planted by the gate, never a study file"\n}\n' \
    > "$VFR/$VFVEND/eval01/holdout_eval/ORACLE_LABELS.json"
  yes=no
  out="$(python3 "$VFTOOL" --verify-vendor --root "$VFR" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"SEALED-LEAK"* ]] && yes=yes || yes=no
  yes_ 'the VectorFall snapshot law refuses staged holdout answer material' "$yes"
  yes=no
  out="$(python3 "$VFTOOL" --verify-vendor 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"VERIFY-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed VectorFall snapshot ships no graded answer material' "$yes"
fi

if [ "$MODE" = vfsite ]; then
  # The false green this arm kills is hand-written site prose whose numerals drifted away from the
  # receipts: the generated pages re-derive, so they stay honest, and only the card lies.
  vffix
  python3 - "$VFR/README.md" <<'PY' || { echo "vf site arm: no derived numeral to perturb in README.md"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import pathlib, sys
p = pathlib.Path(sys.argv[1]); t = p.read_text(encoding="utf-8")
if "48 model calls" not in t:
    raise SystemExit(1)
p.write_text(t.replace("48 model calls", "47 model calls"), encoding="utf-8")
PY
  yes=no
  out="$(python3 "$VFTOOL" --site --root "$VFR" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"SITE-DRIFT"* ]] && yes=yes || yes=no
  yes_ 'the VectorFall site row refuses prose quoting a trial count its receipts do not print' "$yes"
  yes=no
  out="$(python3 "$VFTOOL" --site 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"SITE-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed index card, README section and llms.txt entry match the receipts' "$yes"
fi

if [ "$MODE" = vfleak ]; then
  # The false green this arm kills is a snapshot that passes every digest, pin and sums row while
  # serving the operator's own disk: the path rides inside a receipt the study wrote, so the integrity
  # rows cannot see it and only the leak law can.
  mkdir -p "$TMP/vf"
  cp -a "$VFVEND"/. "$TMP/vf/" || { echo "vf leak arm: cannot copy the VectorFall snapshot"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  victim="$(awk '$2 ~ /\.json$/ {print $2; exit}' "$VFVEND/SHA256SUMS")"
  [ -n "$victim" ] || { echo "vf leak arm: SHA256SUMS lists no JSON file to carry the host path"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  mkdir -p "$TMP/vf/$(dirname "$victim")"
  PLANT="$(mktemp)"
  awk -v tag='"leak": "/home/snoop/ghost/instr.cfg",' '
    { print }
    NR==1 && /^[[:space:]]*\{/ { print "  " tag }
  ' "$VFVEND/$victim" > "$PLANT" && mv "$PLANT" "$TMP/vf/$victim"
  grep -q '/home/snoop/' "$TMP/vf/$victim" \
    || { echo "vf leak arm: the planted host path did not survive into the copy of $victim"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  yes=no
  out="$(python3 "$VSCRUB" --check "$TMP/vf" 2>&1)"; rc=$?
  [ $rc -eq 5 ] && [[ "$out" == *"HOME-LEAK"* ]] && yes=yes || yes=no
  yes_ 'vendor_scrub refuses a VectorFall receipt carrying the operator home directory' "$yes"
  yes=no
  out="$(python3 "$VSCRUB" --check docs harness/vendor 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"CHECK-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed docs and every vendored snapshot carry no machine-local path' "$yes"
fi

if [ "$MODE" = vfsync ]; then
  # --sync-vf is the only sanctioned writer for this snapshot. Both study directories are local-only,
  # so refuse when either is absent instead of re-pinning a partial pair.
  [ -d "$VF01SRC" ] && [ -d "$VF02SRC" ] \
    || { echo "sync-vf: no live study directories at $VF01SRC and $VF02SRC (set VF_EVAL01_SRC / VF_EVAL02_SRC)"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  python3 "$VFTOOL" --sync --root "$REPO" --eval01 "$VF01SRC" --eval02 "$VF02SRC" >/dev/null \
    || { echo "sync-vf: sync refused"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  python3 "$VFDOCGEN" --write --root "$REPO" >/dev/null \
    || { echo "sync-vf: page regeneration refused"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  python3 src/tools/bundle_docs.py >/dev/null \
    || { echo "sync-vf: bundle rebuild failed"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  yes_ 'freshly vendored VectorFall snapshot verifies against sums, pin and both study freeze digests' \
       "$(yesrc python3 "$VFTOOL" --verify-vendor --eval01 "$VF01SRC" --eval02 "$VF02SRC")"
  yes_ 'the re-vendored VectorFall manifest re-derives the frozen verdict and the shared-cost law' \
       "$(yesrc python3 "$VFTOOL" --check)"
  yes_ 'the served VectorFall pages match the re-vendored receipts byte-for-byte' \
       "$(yesrc python3 "$VFDOCGEN" --check)"
  yes_ 'the re-vendored VectorFall pages still quote the receipt figures' \
       "$(yesrc vf_fact_ok "$REPO")"
  yes_ 'the re-vendored VectorFall site surface still quotes only derived figures' \
       "$(yesrc python3 "$VFTOOL" --site)"
  yes_ 'the re-vendored VectorFall snapshot carries no machine-local path' \
       "$(yesrc python3 "$VSCRUB" --check "$VFVEND")"
  site_currency
  echo " commit harness/vendor/omp_vf_eval and the re-spliced docs/ artifacts"
fi

# chimefix sets CPR to a writable copy of everything the CHIME checks read: the vendored snapshot,
# both pages and the three site files. Called as a plain statement, never in a command
# substitution, so the cleanup trap lands on the main shell and the fixture outlives the call.
chimefix(){
  CPT="$(mktemp -d)"; trap 'rm -rf "$CPT"' EXIT
  mkdir -p "$CPT/r/$CVEND" "$CPT/r/docs/engineering" "$CPT/r/docs/plain-english"
  cp -a "$CVEND"/. "$CPT/r/$CVEND/"
  for pg in $CPAGES; do cp "$DOCS/$pg" "$CPT/r/docs/$pg"; done
  cp docs/index.html "$CPT/r/docs/index.html"
  cp docs/llms.txt "$CPT/r/docs/llms.txt"
  cp README.md "$CPT/r/README.md"
  CPR="$CPT/r"
}

# chime_resign rewrites one vendored file's SHA256SUMS line in the fixture, so an arm that fakes a
# consistent re-signature is rejected by the semantic cross-check it claims to test, not by the
# byte pin it walks past.
chime_resign(){
  python3 - "$1/$CVEND/run/preflight/SHA256SUMS" "$2" <<'PY'
import hashlib, pathlib, sys
sums, rel = pathlib.Path(sys.argv[1]), sys.argv[2]
vend = sums.parent.parent.parent
lines = sums.read_text(encoding="utf-8").splitlines()
hit = [i for i, l in enumerate(lines) if l.split(None, 1)[1].strip().lstrip("*") == rel]
assert len(hit) == 1, f"{rel} pinned once, found {len(hit)}"
lines[hit[0]] = hashlib.sha256((vend / rel).read_bytes()).hexdigest() + "  " + lines[hit[0]].split(None, 1)[1].strip()
sums.write_text("\n".join(lines) + "\n", encoding="utf-8")
PY
}

if [ "$MODE" = cpscores ]; then
  chimefix; root="$CPR"
  python3 - "$root/$CVEND/run/module2/bakeoff_receipt.json" <<'PY' || { echo "chime scores arm: no head operating point to perturb"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import json, pathlib, sys
p = pathlib.Path(sys.argv[1]); d = json.loads(p.read_text(encoding="utf-8"))
cell = [c for c in d["cells"] if (c["group"], c["arm"]) == ("full", "A4")]
assert len(cell) == 1, "no full/A4 bake-off cell"
ops = [o for o in cell[0]["operating_points"] if abs(o["alpha"] - 0.10) < 1e-12]
assert len(ops) == 1, "no head-alpha operating point to perturb"
ops[0]["test_tp_count"] = ops[0]["test_tp_count"] + 1
p.write_text(json.dumps(d, indent=2, sort_keys=True) + "\n", encoding="utf-8")
PY
  chime_resign "$root" run/module2/bakeoff_receipt.json
  yes=no
  out="$(python3 "$CVTOOL" --check --root "$root" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"OP-DRIFT"* ]] && [[ "$out" == *"module 2"* ]] && [[ "$out" == *"module 4"* ]] && yes=yes || yes=no
  yes_ 'the CHIME bake-off arm refuses a module 2 recall count the module 4 sweep denies' "$yes"
  yes=no
  out="$(python3 "$CVTOOL" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"CHECK-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed module 2 bake-off and module 4 sweep report one operating point' "$yes"
fi

if [ "$MODE" = cpmarg ]; then
  chimefix; root="$CPR"
  python3 - "$root/$CVEND/run/module4/fpr_sweep_receipt.json" <<'PY' || { echo "chime marginal arm: no head row table to perturb"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import json, pathlib, sys
p = pathlib.Path(sys.argv[1]); d = json.loads(p.read_text(encoding="utf-8"))
row = [t for t in d["ablation"] if t["level"] == "row" and t["arm"] == "A4"
       and t["pair"] == ["morphology", "observational"] and abs(t["alpha"] - 0.10) < 1e-12]
assert len(row) == 1, "no head row-level marginal to perturb"
row[0]["caught_a"] = row[0]["caught_a"] + 1
p.write_text(json.dumps(d, indent=2, sort_keys=True) + "\n", encoding="utf-8")
PY
  chime_resign "$root" run/module4/fpr_sweep_receipt.json
  yes=no
  out="$(python3 "$CVTOOL" --check --root "$root" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"MARGINAL-CROSS"* ]] && [[ "$out" == *"1/63"* ]] && yes=yes || yes=no
  yes_ 'the CHIME marginal arm refuses a row-level McNemar count the operating point denies' "$yes"
  yes=no
  out="$(python3 "$CVTOOL" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"marginals 0/63"* ]] && yes=yes || yes=no
  yes_ 'control: the committed row-level marginals equal the operating-point recall counts' "$yes"
fi


if [ "$MODE" = cpfact ]; then
  chimefix; root="$CPR"
  grep -qF '0.7830' "$root/docs/$CENG" || { echo "chime fact arm: no pinned numeral to drift"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  sed -i 's/0\.7830/0.7831/g' "$root/docs/$CENG"
  yes=no
  out="$(python3 "$CVTOOL" --facts --root "$root" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"FACT-DRIFT"* ]] && [[ "$out" == *"0.7830"* ]] && yes=yes || yes=no
  yes_ 'the CHIME fact arm refuses a page that quotes a numeral the receipts do not yield' "$yes"
  yes=no
  out="$(chime_fact_ok "$REPO" 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"FACT-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed CHIME pages quote only receipt-derived numerals' "$yes"
fi

if [ "$MODE" = cpprereg ]; then
  chimefix; root="$CPR"
  python3 - "$root/$CVEND/PREREGISTRATION.md" <<'PY' || { echo "chime prereg arm: no title to stale"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import pathlib, sys
f = pathlib.Path(sys.argv[1]); lines = f.read_text(encoding="utf-8").splitlines(keepends=True)
hit = [i for i, l in enumerate(lines) if l.startswith("# ")]
assert hit, "no title line"
lines[hit[0]] = lines[hit[0]].rstrip("\n") + " (stale)\n"
f.write_text("".join(lines), encoding="utf-8")
PY
  chime_resign "$root" PREREGISTRATION.md
  yes=no
  out="$(python3 "$CVTOOL" --check --root "$root" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"PREREG-DRIFT"* ]] && yes=yes || yes=no
  yes_ 'the CHIME prereg arm refuses a rulebook whose bytes no longer match its sealed digest' "$yes"
  # WAIVED: this control inherits the C1 PIN-STALE red documented above the chime_vendor
  # verify arm; it is the sole reason --mutant-prereg-stale-chime rejects with 0 until lift.
  yes=no
  out="$(python3 "$CVTOOL" --verify-vendor 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"VERIFY-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed vendored rulebook and record match their sealed digests' "$yes"
fi

if [ "$MODE" = cpsite ]; then
  chimefix; root="$CPR"
  grep -qF '0.7830' "$root/docs/index.html" || { echo "chime site arm: no pinned numeral to drift"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  sed -i 's/0\.7830/0.7831/g' "$root/docs/index.html"
  yes=no
  out="$(python3 "$CVTOOL" --site --root "$root" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"SITE-DRIFT"* ]] && [[ "$out" == *"docs/index.html"* ]] && yes=yes || yes=no
  yes_ 'the CHIME site arm refuses an index card quoting a numeral the receipts do not support' "$yes"
  yes=no
  out="$(python3 "$CVTOOL" --site 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"SITE-OK"* ]] && yes=yes || yes=no
  yes_ 'control: the committed site files quote only receipt-derived CHIME numerals' "$yes"
fi


if [ "$MODE" = cptable ]; then
  # kramdown opens a table only on a blank-line-separated block: a header glued to the sentence
  # above it publishes as literal pipes, and fresh-generation parity cannot see the fault because
  # the generator wrote exactly those bytes. The renderer, not the generator, drops the structure,
  # so the control grades the published surface (check_docs_assets.py TABLE-GLUE).
  cp -a "$DOCS" "$TMP/m"
  r=0; python3 - "$TMP/m" >"$TMP/glue.log" 2>&1 <<'PYM' || r=$?
import pathlib, re, sys
is_row = lambda s: bool(re.match(r'(?:<!--[\s\S]*?-->)*\s*\|', s))
for name in ("plain-english/chime-frb-cat2-repeater-governance.md",
             "engineering/chime-frb-cat2-repeater-governance.md"):
    f = pathlib.Path(sys.argv[1]) / name
    lines = f.read_text().splitlines()
    fence = False
    for i, ln in enumerate(lines):
        if ln.startswith('```'):
            fence = not fence
        if fence:
            continue                       # pipes inside a code sample are not rows
        if not is_row(ln) or not i or lines[i - 1].strip():
            continue                       # not the first row of a separated block
        if i < 2 or not lines[i - 2].strip():
            continue                       # nothing above the blank line to glue onto
        del lines[i - 1]                   # drop the blank that opens the table block
        f.write_text('\n'.join(lines) + '\n')
        print(f"glued {name} line {i}")
        sys.exit(0)
sys.exit("no CHIME table separated from prose")
PYM
  yes_ 'perturbation glued a CHIME table onto the prose above it' \
       "$([ "$r" = 0 ] && grep -q '^glued ' "$TMP/glue.log" && printf yes || printf no)"
  out="$TMP/cptable.out"; r=0; python3 "$ASSET" --docs "$TMP/m" >"$out" 2>&1 || r=$?
  yes_ 'the asset check refuses the unrendered CHIME table' \
       "$([ "$r" = 1 ] && grep -q 'TABLE-GLUE' "$out" && printf yes || printf no)"
  yes_ 'control: the asset check accepts the committed docs' \
       "$(yesrc python3 "$ASSET" --docs "$DOCS")"
fi


if [ "$MODE" = afig ]; then
  # The false-green this arm exists to kill: the vendored catalog, the pinned receipts and both
  # served PNGs all stay untouched while one fig_manifest.json digest is rewritten, so a sums
  # check and a page scan both sail past pixels nothing vouches for any more. The arm rewrites
  # one digest inside a copy of the vendor tree; the control arm keeps the untouched tree green.
  AROOT="$TMP/afig"
  mkdir -p "$AROOT/harness" "$AROOT/docs/assets"
  cp -a harness/vendor "$AROOT/harness/vendor"
  cp -a docs/assets/askap "$AROOT/docs/assets/askap"
  r=0; python3 - "$AROOT/harness/vendor/askap_racs_low2/fig_manifest.json" >"$TMP/afigmut.log" 2>&1 <<'PYM' || r=$?
import json, pathlib, sys
f = pathlib.Path(sys.argv[1]); d = json.loads(f.read_text(encoding="utf-8"))
figs = d.get("figures") or {}
if not figs:
    sys.exit("no figure pins to rewrite")
name = sorted(figs)[0]
h = figs[name]
d["figures"][name] = ("0" if h[0] != "0" else "1") + h[1:]
f.write_text(json.dumps(d, indent=2, sort_keys=True) + "\n", encoding="utf-8")
print(f"rewrote {name}")
PYM
  yes_ 'perturbation rewrote one served ASKAP figure digest' \
       "$([ "$r" = 0 ] && grep -q '^rewrote ' "$TMP/afigmut.log" && printf yes || printf no)"
  out="$TMP/afig.out"; r=0; python3 "$APLOTGEN" --check --root "$AROOT" >"$out" 2>&1 || r=$?
  yes_ 'askap_plots_gen refuses a figure pin that contradicts the bytes it serves' \
       "$([ "$r" = 1 ] && grep -q 'FIG-DIGEST' "$out" && printf yes || printf no)"
  yes=no
  out="$(python3 "$APLOTGEN" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"PLOT-OK"* ]] && yes=yes
  yes_ 'control: the untouched ASKAP figure pins still grade green' "$yes"
fi

if [ "$MODE" = atable ]; then
  # Same kramdown boundary law as the CHIME arm, on the ASKAP pair: a header glued to the
  # sentence above it publishes as literal pipes, and fresh-generation parity cannot see the
  # fault because the generator wrote exactly those bytes. The control grades the published
  # surface (check_docs_assets.py TABLE-GLUE) and stays green on the pinned vendor.
  cp -a "$DOCS" "$TMP/m"
  r=0; python3 - "$TMP/m" >"$TMP/gluea.log" 2>&1 <<'PYM' || r=$?
import pathlib, re, sys
is_row = lambda s: bool(re.match(r'(?:<!--[\s\S]*?-->)*\s*\|', s))
for name in ("plain-english/askap-racs-low2-stokesv-governance.md",
             "engineering/askap-racs-low2-stokesv-governance.md"):
    f = pathlib.Path(sys.argv[1]) / name
    lines = f.read_text().splitlines()
    fence = False
    for i, ln in enumerate(lines):
        if ln.startswith('```'):
            fence = not fence
        if fence:
            continue                       # pipes inside a code sample are not rows
        if not is_row(ln) or not i or lines[i - 1].strip():
            continue                       # not the first row of a separated block
        if i < 2 or not lines[i - 2].strip():
            continue                       # nothing above the blank line to glue onto
        del lines[i - 1]                   # drop the blank that opens the table block
        f.write_text('\n'.join(lines) + '\n')
        print(f"glued {name} line {i}")
        sys.exit(0)
sys.exit("no ASKAP table separated from prose")
PYM
  yes_ 'perturbation glued an ASKAP table onto the prose above it' \
       "$([ "$r" = 0 ] && grep -q '^glued ' "$TMP/gluea.log" && printf yes || printf no)"
  out="$TMP/atable.out"; r=0; python3 "$ASSET" --docs "$TMP/m" >"$out" 2>&1 || r=$?
  yes_ 'the asset check refuses the unrendered ASKAP table' \
       "$([ "$r" = 1 ] && grep -q 'TABLE-GLUE' "$out" && printf yes || printf no)"
  yes_ 'control: the asset check accepts the committed docs' \
       "$(yesrc python3 "$ASSET" --docs "$DOCS")"
  yes_ 'control: the vendored ASKAP receipts stay pinned while the page mutates' \
       "$(yesrc python3 "$AVTOOL" --verify-vendor)"
  yes_ 'control: the ASKAP site files quote only receipt-derived numerals' \
       "$(yesrc python3 "$AVTOOL" --site)"
fi

if [ "$MODE" = tfig ]; then
  # The false-green this arm exists to kill: the vendored receipts and both served PNGs stay
  # untouched while one fig_manifest.json digest is rewritten, so a sums check and a page scan
  # both sail past pixels nothing vouches for any more. The arm rewrites one digest inside a
  # copy of the vendor tree; the control arm keeps the untouched tree green.
  TROOT="$TMP/tfig"
  mkdir -p "$TROOT/harness"
  cp -a harness/vendor "$TROOT/harness/vendor"
  cp -a docs "$TROOT/docs"
  r=0; python3 - "$TROOT/harness/vendor/tess_toi_gaia_dr4/fig_manifest.json" >"$TMP/tfigmut.log" 2>&1 <<'PYM' || r=$?
import json, pathlib, sys
f = pathlib.Path(sys.argv[1]); d = json.loads(f.read_text(encoding="utf-8"))
figs = d.get("figures") or {}
if not figs:
    sys.exit("no figure pins to rewrite")
name = sorted(figs)[0]
h = figs[name]
d["figures"][name] = ("0" if h[0] != "0" else "1") + h[1:]
f.write_text(json.dumps(d, indent=2, sort_keys=True) + "\n", encoding="utf-8")
print(f"rewrote {name}")
PYM
  yes_ 'perturbation rewrote one served TESS figure digest' \
       "$([ "$r" = 0 ] && grep -q '^rewrote ' "$TMP/tfigmut.log" && printf yes || printf no)"
  out="$TMP/tfig.out"; r=0; python3 "$TPLOTGEN" --check --root "$TROOT" >"$out" 2>&1 || r=$?
  yes_ 'tess_plots_gen refuses a figure pin that contradicts the bytes it serves' \
       "$([ "$r" = 1 ] && grep -q 'FIGURE-DIGEST' "$out" && printf yes || printf no)"
  yes=no
  out="$(python3 "$TPLOTGEN" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"PLOT-OK"* ]] && yes=yes
  yes_ 'control: the untouched TESS figure pins still grade green' "$yes"
fi

if [ "$MODE" = sfig ]; then
  # The transfer figure manifest pins the two PNG digests both served pages quote. Rewriting a
  # digit of one digest through os.replace() inside a throwaway clone must stop
  # synthesis_plots_gen.py --check; S4G grades the mutant and its untouched twin, and the
  # authoritative tree is never the victim.
  out="$TMP/sfig.out"; r=0; python3 "$SGATE" --arm figure_digest >"$out" 2>&1 || r=$?
  yes_ 'synthesis_plots_gen refuses a transfer figure pin that contradicts the bytes it serves' \
       "$([ "$r" = 0 ] && grep -q '^MUTANT-REFUSED arm=figure_digest' "$out" && printf yes || printf no)"
  yes_ 'control: the untouched transfer figure pins still grade green' \
       "$(grep -q '^CONTROL-OK arm=figure_digest' "$out" && printf yes || printf no)"
fi

if [ "$MODE" = sdoc ]; then
  # One numeral edited inside the served plain-English transfer page: a hand-edit that the
  # pinned receipts no longer support must stop synthesis_docs_gen.py --check, while the twin
  # copy rebuilt from the same receipts stays green.
  out="$TMP/sdoc.out"; r=0; python3 "$SGATE" --arm doc_parity >"$out" 2>&1 || r=$?
  yes_ 'synthesis_docs_gen refuses a served transfer page whose numeral the receipts contradict' \
       "$([ "$r" = 0 ] && grep -q '^MUTANT-REFUSED arm=doc_parity' "$out" && printf yes || printf no)"
  yes_ 'control: the untouched transfer page pair still rebuilds byte-identically' \
       "$(grep -q '^CONTROL-OK arm=doc_parity' "$out" && printf yes || printf no)"
fi

if [ "$MODE" = ttable ]; then
  # Same kramdown boundary law as the ASKAP arm, on the TESS pair: a header glued to the
  # sentence above it publishes as literal pipes, and fresh-generation parity cannot see the
  # fault because the generator wrote exactly those bytes. The control grades the published
  # surface (check_docs_assets.py TABLE-GLUE) and stays green on the pinned vendor.
  cp -a "$DOCS" "$TMP/m"
  r=0; python3 - "$TMP/m" >"$TMP/gluet.log" 2>&1 <<'PYM' || r=$?
import pathlib, re, sys
is_row = lambda s: bool(re.match(r'(?:<!--[\s\S]*?-->)*\s*\|', s))
for name in ("plain-english/tess-toi-gaia-dr4-governance.md",
             "engineering/tess-toi-gaia-dr4-governance.md"):
    f = pathlib.Path(sys.argv[1]) / name
    lines = f.read_text().splitlines()
    fence = False
    for i, ln in enumerate(lines):
        if ln.startswith('```'):
            fence = not fence
        if fence:
            continue                       # pipes inside a code sample are not rows
        if not is_row(ln) or not i or lines[i - 1].strip():
            continue                       # not the first row of a separated block
        if i < 2 or not lines[i - 2].strip():
            continue                       # nothing above the blank line to glue onto
        del lines[i - 1]                   # drop the blank that opens the table block
        f.write_text('\n'.join(lines) + '\n')
        print(f"glued {name} line {i}")
        sys.exit(0)
sys.exit("no TESS table separated from prose")
PYM
  yes_ 'perturbation glued a TESS table onto the prose above it' \
       "$([ "$r" = 0 ] && grep -q '^glued ' "$TMP/gluet.log" && printf yes || printf no)"
  out="$TMP/ttable.out"; r=0; python3 "$ASSET" --docs "$TMP/m" >"$out" 2>&1 || r=$?
  yes_ 'the asset check refuses the unrendered TESS table' \
       "$([ "$r" = 1 ] && grep -q 'TABLE-GLUE' "$out" \
         && grep -q 'tess-toi-gaia-dr4-governance.md' "$out" && printf yes || printf no)"
  yes_ 'control: the asset check accepts the committed docs' \
       "$(yesrc python3 "$ASSET" --docs "$DOCS")"
  yes_ 'control: the vendored TESS receipts stay pinned while the page mutates' \
       "$(yesrc python3 "$TTOOL" --verify)"
  yes_ 'control: the TESS site files quote only receipt-derived numerals' \
       "$(yesrc python3 "$TTOOL" --site)"
fi

if [ "$MODE" = sixpage ]; then
  rm -rf "$TMP/dr"; mkdir -p "$TMP/dr"; cp -a docs "$TMP/dr/docs"
  python3 - "$TMP/dr/docs/plain-english/seam-01.md" <<'PY' || { echo "six mutant: no numeral to perturb"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import pathlib, re, sys
f = pathlib.Path(sys.argv[1]); t = f.read_text()
m = re.search(r'([0-9]+\.[0-9]{2,})', t)
if not m:
    raise SystemExit(1)
v = m.group(1); w = v[:-1] + (str(int(v[-1]) + 1) if v[-1] not in '89' else str(int(v[-1]) - 1))
if w == v:
    raise SystemExit(1)
f.write_text(t[:m.start(1)] + w + t[m.end(1):])
PY
  yes=no
  out="$(python3 "$SPDOC" --check --root "$TMP/dr" 2>&1)"; rc=$?
  [ $rc -ne 0 ] && [[ "$out" == *"drift"* ]] && yes=yes || yes=no
  yes_ 'build_six_pilot_docs refuses a published page whose numeral was hand-edited' "$yes"
  yes=no
  out="$(python3 "$SPDOC" --check 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"CHECK-OK"* ]] && yes=yes || yes=no
  yes_ 'control: every committed six-pilot page equals its regeneration' "$yes"
fi

if [ "$MODE" = sixleak ]; then
  sixcopy
  # Plant a home path in a receipt AND keep sums, pin.files and the tree digest
  # consistent, so only the privacy scan can fire: the false-green this row kills
  # is a snapshot that passes every integrity row while serving a personal path.
  python3 - "$TMP/six/seam02_pilot" <<'PY' || { echo "six mutant: cannot plant leak consistently"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import hashlib, json, pathlib, sys
root = pathlib.Path(sys.argv[1])
f = root / 'run' / 'leg1.json'
data = f.read_bytes()
i = data.index(b'{')
f.write_bytes(data[:i + 1] + b'"leak": "/home/snoop/ghost",' + data[i + 1:])
entries = {str(q.relative_to(root)): hashlib.sha256(q.read_bytes()).hexdigest()
           for q in root.rglob('*') if q.is_file() and q.name not in ('SHA256SUMS', 'pin.json')}
(root / 'SHA256SUMS').write_text(''.join(f'{entries[r]}  {r}\n' for r in sorted(entries)), encoding='utf-8')
pin = json.loads((root / 'pin.json').read_text())
pin['files'] = entries
h = hashlib.sha256()
for r in sorted(entries):
    h.update(f'{r} {entries[r]}\n'.encode('utf-8'))
pin['tree_digest'] = h.hexdigest()
(root / 'pin.json').write_bytes(json.dumps(pin, sort_keys=True, indent=2, allow_nan=False).encode('utf-8') + b'\n')
PY
  yes=no
  out="$(python3 "$SIXV" --verify-vendor --root "$TMP/six" 2>&1)"; rc=$?
  [ $rc -eq 5 ] && [[ "$out" == *"HOME-LEAK"* ]] && yes=yes || yes=no
  yes_ 'six_pilot_vendor refuses a snapshot carrying a personal home path under intact pins' "$yes"
  yes=no
  out="$(python3 "$SIXV" --verify-vendor 2>&1)"; rc=$?
  [ $rc -eq 0 ] && [[ "$out" == *"VERIFY-OK"* ]] && yes=yes || yes=no
  yes_ 'control: no personal path appears in any committed vendored byte' "$yes"
fi

if [ "$MODE" = homeleak ]; then
  # The false green this arm kills is a snapshot that passes every digest, pin and sums row
  # while serving the operator's own disk: the leak rides inside a receipt the campaign wrote,
  # so integrity rows cannot see it. Plant both spellings in a scratch copy, scan the copy, and
  # show the committed trees are clean, so a refusal blames the leak and not the rule.
  mkdir -p "$TMP/hl"
  cp -r harness/vendor "$TMP/hv" || { echo "homeleak mutant: cannot copy the vendor trees"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 1; }
  victim="$(find "$TMP/hv" -type f -name '*.json' | sort | awk 'NR==1{print}')"
  [ -n "$victim" ] || { echo "homeleak mutant: no vendored receipt to plant in"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 1; }
  python3 - "$victim" <<'PLANT'
import pathlib, sys
p = pathlib.Path(sys.argv[1]); t = p.read_text()
i = t.index('{') + 1
p.write_text(t[:i] + chr(10) + '  "leak": "/home/snoop/ghost/instr.cfg",' + chr(10) + t[i:])
PLANT
  yes=no
  out="$(python3 "$VSCRUB" --check "$TMP/hv" 2>&1)"; rc=$?
  [ $rc -eq 5 ] && [[ "$out" == *"HOME-LEAK"* ]] && yes=yes || yes=no
  yes_ 'vendor_scrub refuses a vendored receipt that carries a home path' "$yes"
  # Second spelling: a credential URL hosted on the operator name, no /home/ anywhere in it.
  logf="$TMP/hl/creds.log"
  printf 'fetch https://snoop:hunter2@archive.example/dataset\n' > "$logf"
  yes=no
  out="$(python3 "$VSCRUB" --check "$logf" 2>&1)"; rc=$?
  [ $rc -eq 5 ] && [[ "$out" == *"HOME-LEAK"* ]] && yes=yes || yes=no
  yes_ 'vendor_scrub refuses a credential URL hosted on the operator name' "$yes"
  # Controls: the rule fires on the planted bytes only, and scrubbing costs nothing when clean.
  yes_ 'control: committed docs and every vendor tree carry no machine-local identity' \
       "$(yesrc python3 "$VSCRUB" --check docs harness/vendor)"
  clean="$(find harness/vendor -type f -name '*.json' | sort | awk 'NR==1{print}')"
  python3 "$VSCRUB" --emit "$clean" > "$TMP/hl/neutral.json"
  yes_ 'control: the sync scrub is byte-identical on clean bytes' \
       "$([ -s "$TMP/hl/neutral.json" ] && cmp -s "$clean" "$TMP/hl/neutral.json" && printf yes || printf no)"
fi

if [ "$MODE" = sixclaim ]; then
  # The false green this arm kills: a vendored pilot whose receipt claims the manuscript
  # contradicts itself while the pinned anchor arithmetic proves it agrees -- or claims a
  # contradiction with the visual sign-off deleted, or vouches for a crop whose bytes no
  # longer match the digest the receipt pins. printed_form_check grades vendored bytes
  # alone, so a clean clone refuses the same way. Each mutation first restores the receipt
  # from the pre-mutation backup, so M1 cannot leak into M2's verdict or M2 into M3's.
  sixcopy
  REC="$TMP/six/seti_plasma_pilot/run/receipts/harness_receipt.json"
  CLEAN="$TMP/sixclaim-clean.json"
  [ -f "$REC" ] || { echo "sixclaim mutant: no printed-form receipt to mutate"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
  cp "$REC" "$CLEAN"
  pf() { cp "$CLEAN" "$REC"; }
  pf
  python3 - "$REC" <<'PY' || { echo "sixclaim mutant: cannot plant M1"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import json, pathlib, sys
f = pathlib.Path(sys.argv[1]); d = json.loads(f.read_text())
pfm = d['printed_form']
if pfm.get('status') != 'retracted':
    raise SystemExit(1)
pfm['status'] = 'active'
pfm['agreement'] = False
pfm.pop('visual_verified_by', None)
f.write_text(json.dumps(d, sort_keys=True, indent=2, allow_nan=False) + '\n')
PY
  yes=no
  out="$(python3 "$PDFCHK" --check "$TMP/six/seti_plasma_pilot" 2>&1)"; rc=$?
  [ $rc -eq 7 ] && [[ "$out" == *"PRINTED-CLAIM-UNVERIFIED"* ]] && yes=yes
  yes_ 'printed_form_check refuses an active contradiction whose visual sign-off was dropped' "$yes"
  pf
  python3 - "$REC" <<'PY' || { echo "sixclaim mutant: cannot plant M2"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import json, pathlib, sys
f = pathlib.Path(sys.argv[1]); d = json.loads(f.read_text())
t = d['printed_form'].get('crop_sha256') or ''
if len(t) != 64:
    raise SystemExit(1)
d['printed_form']['crop_sha256'] = ('0' if t[0] != '0' else '1') + t[1:]
f.write_text(json.dumps(d, sort_keys=True, indent=2, allow_nan=False) + '\n')
PY
  yes=no
  out="$(python3 "$PDFCHK" --check "$TMP/six/seti_plasma_pilot" 2>&1)"; rc=$?
  [ $rc -eq 7 ] && [[ "$out" == *"PRINTED-CLAIM-STALE"* ]] && yes=yes
  yes_ 'printed_form_check refuses a crop whose pinned digest contradicts the vendored bytes' "$yes"
  pf
  python3 - "$REC" <<'PY' || { echo "sixclaim mutant: cannot plant M3"; echo "passed: 0 failed: 1"; echo "checks: 1"; exit 2; }
import json, pathlib, sys
f = pathlib.Path(sys.argv[1]); d = json.loads(f.read_text())
pfm = d['printed_form']
pfm['status'] = 'active'
pfm['agreement'] = False
f.write_text(json.dumps(d, sort_keys=True, indent=2, allow_nan=False) + '\n')
PY
  yes=no
  out="$(python3 "$PDFCHK" --check "$TMP/six/seti_plasma_pilot" 2>&1)"; rc=$?
  [ $rc -eq 7 ] && [[ "$out" == *"PRINTED-CLAIM-NO-CONTRADICTION"* ]] && yes=yes
  yes_ 'printed_form_check refuses an agreement-false the anchor arithmetic disproves' "$yes"
  # Controls: the committed snapshot carries its claim verified; a JSON-only pilot without
  # a printed_form block carries none and passes vacuously.
  yes=no
  python3 "$PDFCHK" --check harness/vendor/seti_plasma_pilot >/dev/null 2>&1; rc=$?
  [ $rc -eq 0 ] && yes=yes
  yes_ 'control: the committed seti snapshot carries its printed-form claim verified' "$yes"
  yes=no
  python3 "$PDFCHK" --check "$TMP/six/vg2_pra_pilot" >/dev/null 2>&1; rc=$?
  [ $rc -eq 0 ] && yes=yes
  yes_ 'control: a JSON-only pilot without a printed_form block passes vacuously' "$yes"
fi

# The other half of the guard: re-hash the exact paths pinned above. A write-through is a hard
# defect in every mode, mutant arms included - an arm that damaged the authoritative tree proves
# nothing - so it fails closed here rather than riding the arm's own exit convention below.
if [ -f "$RCSNAP" ]; then
  python3 "$RIGUARD" --verify "$RCSNAP" >"$TMP/rcguard_after.log" 2>&1; rcrc=$?
  chk 'vendored receipts survived every arm byte-identical (immutability guard)' \
      "$([ "$rcrc" = 0 ] && printf yes || printf no)" yes
  if [ "$rcrc" -ne 0 ]; then
    cat "$TMP/rcguard_after.log"
    echo "passed: $PASS failed: $FAIL"
    echo "checks: $N"
    exit 1
  fi
fi

# earth-reference radio observability manifest: dual-track pages rendered from vendored
# audit receipts with zero hand-typed numerals; the ERMG oracle gate runs from this repo
# with --json-out pointed at $TMP so it never writes into harness/vendor/earth-radio-manifest.
# VENDOR-NO-HEAD: the gate re-reads the four source verdicts fresh and re-derives the
# head-free tally on every run; byte-identity to the source receipts is asserted below.
ermv_before="$(find harness/vendor/earth-radio-manifest -type f -exec sha256sum {} + | sort | sha256sum)"
yes_ 'ERMG passes every check: ledger anchors resolve, receipt-to-page numeral parity, paired numeral-drift and decision-flip mutants' \
     "$(yesrc python3 src/tools/gates_earth_manifest.py --json-out "$TMP/ermg_verdict.json")"
yes_ 'the ERMG verdict reports PASS with zero failed checks, both paired mutants caught and both controls accepted' \
     "$(yesrc python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); sys.exit(0 if d["verdict"]=="PASS" and not d["checks_failed"] and d["artifact"]=="ERMG" and d["paired_mutants"]==2 and len(d["mutants_caught"])==2 and len(d["controls_ok"])==2 else 1)' "$TMP/ermg_verdict.json")"
yes_ 'ERMG leaves harness/vendor/earth-radio-manifest byte-identical (external --json-out guard)' \
     "$([ "$(find harness/vendor/earth-radio-manifest -type f -exec sha256sum {} + | sort | sha256sum)" = "$ermv_before" ] && printf yes || printf no)"
yes_ 'the ERM publisher regenerates both served manifest pages byte-for-byte from the vendored receipts' \
     "$(yesrc python3 src/tools/erm_publish.py --check)"
yes_ 'the ERM figure tool re-renders both served manifest figures byte-identically' \
     "$(yesrc python3 src/tools/erm_figures.py --check)"
yes_ 'the ERM index cards and llms.txt entries wire both manifest tracks' \
     "$(n=0; for f in "$DOCS/index.html" "$DOCS/llms.txt"; do m=$(grep -c 'earth-radio-manifest' "$f"); [ "${m:-0}" -eq 2 ] && n=$((n + 1)); done; [ "$n" -eq 2 ] && printf yes || printf no)"
yes_ 'llms-full.txt carries both served manifest page bodies' \
     "$(python3 - <<'PYM'
import pathlib
full = pathlib.Path("docs/llms-full.txt").read_text(encoding="utf-8")
ok = all(pathlib.Path("docs/" + p).read_text(encoding="utf-8") in full
         for p in ("plain-english/earth-radio-observability-manifest.md",
                   "engineering/earth-radio-observability-manifest.md"))
print("yes" if ok else "no")
PYM
)"
yes_ 'both manifest figures are live on both served tracks with zero raw <img> tags' \
     "$(n=0; for g in erm_detectability_ladder.png erm_drift_recovery_ladder.png; do for p in engineering/earth-radio-observability-manifest.md plain-english/earth-radio-observability-manifest.md; do grep -q "$g" "$DOCS/$p" && n=$((n + 1)); done; done; m=$(grep -c '<img' "$DOCS/engineering/earth-radio-observability-manifest.md" "$DOCS/plain-english/earth-radio-observability-manifest.md" | awk -F: '{s+=$2} END {print s}'); [ "$n" -eq 4 ] && [ "${m:-0}" -eq 0 ] && printf yes || printf no)"

# hi21cm dwarf kinematics + BTFR audit: the external HIPG gate runs from the audit repo with
# --json-out pointed at $TMP, so it never writes into harness/vendor/hi21cm-dwarf-kinematics-audit here;
# HIPG refuses self-mutation of the run/preflight pin file internally (graded by its own rc) and
# keeps its mutant receipts in its own repo. The digest below proves the vendored receipts, figure
# manifest and SHA256SUMS are byte-identical across the gate run.
hipv_before="$(find harness/vendor/hi21cm-dwarf-kinematics-audit -type f -exec sha256sum {} + | sort | sha256sum)"
yes_ 'HIPG passes every check: deterministic figures and dual-track pages, receipt-to-page numeral parity, paired numeral-drift and decision-flip mutants' \
     "$(yesrc python3 "$HIPROOT/src/gates_hip.py" --json-out "$TMP/hipg_verdict.json")"
yes_ 'the HIPG verdict reports PASS with zero failed checks, both paired mutants caught, the identity control clean and zero path leaks' \
     "$(yesrc python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); sys.exit(0 if d["verdict"]=="PASS" and d["rc"]==0 and not d["checks_failed"] and d["artifact"]=="HIPG" and d["paired_mutants"]==2 and len(d["mutants_caught"])==2 and len(d["controls_ok"])==1 and d["path_leaks"]==0 else 1)' "$TMP/hipg_verdict.json")"
yes_ 'HIPG leaves harness/vendor/hi21cm-dwarf-kinematics-audit byte-identical (external --json-out guard)' \
     "$([ "$(find harness/vendor/hi21cm-dwarf-kinematics-audit -type f -exec sha256sum {} + | sort | sha256sum)" = "$hipv_before" ] && printf yes || printf no)"
yes_ 'the HIPG vendor holds exactly four receipts, the figure manifest and SHA256SUMS: no verdict JSON is published' \
     "$(python3 - <<'PYH'
import pathlib
vend = pathlib.Path("harness/vendor/hi21cm-dwarf-kinematics-audit")
names = sorted(p.name for p in vend.iterdir() if p.is_file())
want = sorted(["hi1_kinematics_receipt.json", "hi2_wallaby_receipt.json",
               "hi3_btfr_receipt.json", "hi32_btfr_receipt.json",
               "hip_fig_manifest.json", "SHA256SUMS"])
print("yes" if names == want and not [n for n in names if n.endswith("_verdict.json")] else "no")
PYH
)"
yes_ 'the HIPG index card and llms.txt entry wire both dwarf kinematics tracks' \
     "$(n=0; for h in "${HIPPLAIN%.md}.html" "${HIPENG%.md}.html"; do for f in "$DOCS/index.html" "$DOCS/llms.txt"; do grep -q "$h" "$f" && n=$((n + 1)); done; done; [ "$n" -eq 4 ] && printf yes || printf no)"
yes_ 'llms-full.txt carries both served dwarf kinematics page bodies' \
     "$(python3 - <<'PYH'
import pathlib
full = pathlib.Path("docs/llms-full.txt").read_text(encoding="utf-8")
ok = all(pathlib.Path("docs/" + p).read_text(encoding="utf-8") in full
         for p in ("plain-english/hi21cm-dwarf-kinematics-audit.md",
                   "engineering/hi21cm-dwarf-kinematics-audit.md"))
print("yes" if ok else "no")
PYH
)"
yes_ 'all six dwarf kinematics figure embeds are live on both served tracks with zero raw <img> tags' \
     "$(n=0; for g in hi_kinematics_hygiene_funnel.png hi_btfr_plane_matched_80.png hi_error_budget_attribution_scorecard.png; do for p in "$HIPENG" "$HIPPLAIN"; do grep -q "$g" "$DOCS/$p" && n=$((n + 1)); done; done; m=$(grep -c '<img' "$DOCS/$HIPENG" "$DOCS/$HIPPLAIN" | awk -F: '{s+=$2} END {print s}'); [ "$n" -eq 6 ] && [ "${m:-0}" -eq 0 ] && printf yes || printf no)"
# CHIME/FRB Cat2 repeater audit: the external C2PG gate runs from the audit repo with
# --json-out pointed at $TMP, so it never writes into harness/vendor/chime-frb-cat2-repeater-audit
# here; its two paired mutants (NUMERAL-DRIFT, DECISION-FLIP) execute against sandbox copies in
# an ephemeral .c2pg-* directory inside the audit repo that the gate removes on exit. The digest
# below proves the vendored receipts, figure manifest and SHA256SUMS are byte-identical across
# the gate run.
c2pv_before="$(find harness/vendor/chime-frb-cat2-repeater-audit -type f -exec sha256sum {} + | sort | sha256sum)"
yes_ 'C2PG passes every check: publish parity, receipt-to-page numeral universe, vendor parity, preflight pins, paired numeral-drift and decision-flip mutants' \
     "$(yesrc python3 "$C2PROOT/src/gates_c2p.py" --json-out "$TMP/c2pg_verdict.json")"
yes_ 'the C2PG verdict reports PASS with zero failed checks, both paired mutants caught, both controls ok and zero path leaks' \
     "$(yesrc python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); sys.exit(0 if d["verdict"]=="PASS" and d["rc"]==0 and d["checks_failed"]==0 and d["artifact"]=="C2PG" and d["n_mutants"]==2 and len(d["mutants_caught"])==2 and all(c["ok"] for c in d["controls"]) and d["path_leaks"]==0 else 1)' "$TMP/c2pg_verdict.json")"
yes_ 'C2PG leaves harness/vendor/chime-frb-cat2-repeater-audit byte-identical (external --json-out guard)' \
     "$([ "$(find harness/vendor/chime-frb-cat2-repeater-audit -type f -exec sha256sum {} + | sort | sha256sum)" = "$c2pv_before" ] && printf yes || printf no)"
yes_ 'the C2PG vendor holds exactly four receipts, the figure manifest and SHA256SUMS: no verdict JSON is published' \
     "$(python3 - <<'PYC'
import pathlib
vend = pathlib.Path("harness/vendor/chime-frb-cat2-repeater-audit")
names = sorted(p.name for p in vend.iterdir() if p.is_file())
want = sorted(["c2m1_catalog_receipt.json", "c2m2_repeater_receipt.json",
               "c2m3_morphology_receipt.json", "c2m4_external_receipt.json",
               "c2p_fig_manifest.json", "SHA256SUMS"])
print("yes" if names == want and not [n for n in names if "verdict" in n] else "no")
PYC
)"
yes_ 'the C2PG index card and llms.txt entry wire both repeater-audit tracks' \
     "$(n=0; for h in "${C2PPLAIN%.md}.html" "${C2PENG%.md}.html"; do for f in "$DOCS/index.html" "$DOCS/llms.txt"; do grep -q "$h" "$f" && n=$((n + 1)); done; done; [ "$n" -eq 4 ] && printf yes || printf no)"
yes_ 'llms-full.txt carries both served repeater-audit page bodies' \
     "$(python3 - <<'PYC'
import pathlib
full = pathlib.Path("docs/llms-full.txt").read_text(encoding="utf-8")
ok = all(pathlib.Path("docs/" + p).read_text(encoding="utf-8") in full
         for p in ("plain-english/chime-frb-cat2-repeater-audit.md",
                   "engineering/chime-frb-cat2-repeater-audit.md"))
print("yes" if ok else "no")
PYC
)"
yes_ 'all ten repeater-audit figure embeds are live on both served tracks with zero raw <img> tags' \
     "$(n=0; for g in c2p_fig1_hygiene_funnel.png c2p_fig2_spectral_scattering.png c2p_fig3_coverage_selection.png c2p_fig4_morph_confound.png c2p_fig5_epoch_coverage.png; do for p in "$C2PENG" "$C2PPLAIN"; do grep -q "$g" "$DOCS/$p" && n=$((n + 1)); done; done; m=$(grep -c '<img' "$DOCS/$C2PENG" "$DOCS/$C2PPLAIN" | awk -F: '{s+=$2} END {print s}'); [ "$n" -eq 10 ] && [ "${m:-0}" -eq 0 ] && printf yes || printf no)"
yes_ 'the C2PG sandbox leaves zero .c2pg-* strays in the audit repo after the gate run' \
     "$([ -z "$(find "$C2PROOT" -maxdepth 1 -name '.c2pg-*' 2>/dev/null)" ] && printf yes || printf no)"



echo "passed: $PASS failed: $FAIL"
echo "checks: $N"
if [ "$MODE" = numeral ] || [ "$MODE" = bundle ] || [ "$MODE" = asset ] \
   || [ "$MODE" = radio ] || [ "$MODE" = live ] || [ "$MODE" = render ] \
   || [ "$MODE" = glue ] || [ "$MODE" = href ] || [ "$MODE" = idx ] \
   || [ "$MODE" = rrat ] || [ "$MODE" = rratregion ] || [ "$MODE" = rratllms ] \
   || [ "$MODE" = rratvendor ] || [ "$MODE" = rratpin ] || [ "$MODE" = rratfact ] \
   || [ "$MODE" = mdwarf ] || [ "$MODE" = mdwarfregion ] || [ "$MODE" = mdwarllms ] \
   || [ "$MODE" = mdwarfvendor ] || [ "$MODE" = mdwarfpin ] || [ "$MODE" = mdwarffact ] \
   || [ "$MODE" = mdwarfblind ] || [ "$MODE" = mdwarfmarker ] \
   || [ "$MODE" = scint ] || [ "$MODE" = scintfact ] || [ "$MODE" = scintblind ] \
   || [ "$MODE" = scintregion ] || [ "$MODE" = scintllms ] || [ "$MODE" = scintmarker ] \
   || [ "$MODE" = scintvendor ] || [ "$MODE" = scintpin ] || [ "$MODE" = scintfig ] \
   || [ "$MODE" = euc ] || [ "$MODE" = eucfact ] || [ "$MODE" = eucblind ] \
   || [ "$MODE" = eucregion ] || [ "$MODE" = eucllms ] || [ "$MODE" = eucmarker ] \
   || [ "$MODE" = eucvendor ] || [ "$MODE" = eucpin ] \
   || [ "$MODE" = eucfig ] || [ "$MODE" = eucarr ] \
   || [ "$MODE" = a1fact ] \
   || [ "$MODE" = sp ] || [ "$MODE" = spfact ] || [ "$MODE" = spblind ] \
   || [ "$MODE" = spregion ] || [ "$MODE" = spllms ] || [ "$MODE" = spmarker ] \
   || [ "$MODE" = spvendor ] || [ "$MODE" = sppin ] || [ "$MODE" = spfig ] \
   || [ "$MODE" = sparr ] || [ "$MODE" = splive ] \
   || [ "$MODE" = spembed ] || [ "$MODE" = afig ] \
   || [ "$MODE" = sixvendor ] || [ "$MODE" = sixpin ] \
   || [ "$MODE" = sixfig ] || [ "$MODE" = sixpage ] || [ "$MODE" = sixleak ] \
   || [ "$MODE" = exofigbytes ] || [ "$MODE" = exofigdata ] \
   || [ "$MODE" = exofigpin ] || [ "$MODE" = exofact ] \
   || [ "$MODE" = mwfigbytes ] || [ "$MODE" = mwfigdata ] \
   || [ "$MODE" = mwfigpin ] || [ "$MODE" = mwfact ] || [ "$MODE" = mwg4cross ] \
   || [ "$MODE" = galfigbytes ] || [ "$MODE" = galfigdata ] \
   || [ "$MODE" = galfigpin ] || [ "$MODE" = galfact ] || [ "$MODE" = galg4cross ] \
   || [ "$MODE" = sbffigbytes ] || [ "$MODE" = sbffigdata ] \
   || [ "$MODE" = sbffigpin ] || [ "$MODE" = sbffact ] || [ "$MODE" = sbfg4cross ] \
   || [ "$MODE" = cpfigbytes ] || [ "$MODE" = cpfigdata ] \
   || [ "$MODE" = cppin ] || [ "$MODE" = cpfact ] || [ "$MODE" = cpg4cross ] \
   || [ "$MODE" = cgnpin ] || [ "$MODE" = cgncontract ] \
   || [ "$MODE" = cgnfact ] || [ "$MODE" = cgnprereg ] \
   || [ "$MODE" = hppin ] || [ "$MODE" = hpmanifest ] \
   || [ "$MODE" = hpfact ] || [ "$MODE" = hpprereg ] \
   || [ "$MODE" = hpmutok ] || [ "$MODE" = hpleak ] \
   || [ "$MODE" = hpsite ] \
   || [ "$MODE" = vffact ] || [ "$MODE" = vfvendor ] || [ "$MODE" = vfpin ] \
   || [ "$MODE" = vfmanifest ] || [ "$MODE" = vfsealed ] || [ "$MODE" = vfsite ] \
   || [ "$MODE" = vfleak ] \
   || [ "$MODE" = cpsync ] || [ "$MODE" = cpscores ] || [ "$MODE" = cpmarg ] \
   || [ "$MODE" = cpfact ] || [ "$MODE" = cpprereg ] || [ "$MODE" = cpsite ] \
   || [ "$MODE" = cptable ] \
   || [ "$MODE" = atable ] \
   || [ "$MODE" = ttable ] || [ "$MODE" = tfig ] \
   || [ "$MODE" = sfig ] || [ "$MODE" = sdoc ] \
   || [ "$MODE" = vfsync ] \
   || [ "$MODE" = homeleak ] \
   || [ "$MODE" = sixclaim ] \
   || [ "$MODE" = partialsync ]; then
  # A mutant arm exits 1 only when its control fired. A control that did not fire
  # exits 0: a blind control certifies a proof out of nothing, and the positive arm
  # reads rc=0 as "the negative arm did not fail" and refuses to pass.
  [ "$FAIL" -eq 0 ] && exit 1
  exit 0
fi
if [ "$PUSHGATE" = 1 ]; then
  waived_ok ${FAILDESC[@]+"${FAILDESC[@]}"} || exit 1
  exit 0
fi
[ "$FAIL" -eq 0 ] || exit 1
exit 0
