---
layout: default
title: "Six-Pilot Audit Surface: Vendor, Pins, Figures, Gate"
---

# Audit surface - how these numbers stay honest
## Vendored receipts
Five new pilots ship sanitized receipts under `harness/vendor/`: `lotss_dr3_pilot`, `seam01_pilot`, `seam02_pilot`, `seti_plasma_pilot`, `vg2_pra_pilot`. Every file is listed in the pilot's `pin.json` (keys: files, generated_utc, pilot, scaffold_commit, tree_digest) with its SHA-256, and the directory carries a `SHA256SUMS` manifest; together the pins cover 37 files.
## Sanitization contract
- Whitelist extraction or recursive scrub: any string containing the workstation home path, username, or hostname is replaced by its basename before vendoring.
- Oversized artifacts stay out: the LoTSS full candidate table (`leg2_candidates.json`, ~6 MB) is replaced by the summary receipt; its digest remains in `harness_receipt.json`.
- The gate greps the entire tracked tree for the home path and fails on any hit.
## Figure pipeline
`src/tools/build_pilot_figures.py` renders the 8 PNGs deterministically (fixed DPI, fonts, metadata); byte-sha256s are pinned in `harness/vendor/six_pilots/fig_manifest.json` (tool: `build_pilot_figures.py`). The gate re-renders into a temp dir and fails on any byte drift.
## Docs pipeline
`src/tools/build_six_pilot_docs.py --check` re-renders every page on this track and diffs bytes; `--sync` regenerates. Numerals are interpolated from the vendored receipts (never hand-typed) and wrapped in `<!--fact:key-->` markers so the gate can mutate any one of them and prove the staleness check fires.
## Gate rows
- vendor verify (per-file SHA vs pin.json + SHA256SUMS)
- pin schema + tree-digest verify
- figure byte-parity vs manifest
- docs regen byte-parity (`--check`)
- llms.txt region consistency
- zero home-path leaks across the tracked tree
Mutant arms: `--mutant-vendor-drift-six`, `--mutant-pin-stale-six`, `--mutant-stale-six-figure`, `--mutant-stale-six-page`, `--mutant-six-path-leak`.
## One-page ledger

| Pilot | Verdict | Claims | Bytes moved | Harness |
|---|---|---|---|---|
| [Euclid DR1 strong lenses](../plain-english/euclid-dr1.html) | `HONEST NULL` | <!--fact:euclid-claims-->0<!--/fact--> | <!--fact:euclid-bytes-->16,126,609<!--/fact--> B | n/a |
| [SPHEREx DR1 interstellar ice](../plain-english/spherex-dr1.html) | `HONEST NULL` | <!--fact:spherex-claims-->0<!--/fact--> | <!--fact:spherex-bytes-->430,079,564<!--/fact--> B | n/a |
| [VG2 Uranus partial-release audit](../plain-english/vg2-uranus-pra.html) | `HONEST NULL` | <!--fact:vg2-claims-->0<!--/fact--> | <!--fact:vg2-bytes-->87,067,996<!--/fact--> B | <!--fact:vg2-checks-->8<!--/fact--> |
| [LoTSS DR3 low-frequency survey](../plain-english/lotss-dr3-low.html) | `HONEST NULL` | <!--fact:lotss-claims-->0<!--/fact--> | <!--fact:lotss-bytes-->324,500,000<!--/fact--> B | <!--fact:lotss-checks-->7<!--/fact--> |
| [SEAM-01 stat-seam refutation](../plain-english/seam-01.html) | `SEAM-FALSIFIED` | <!--fact:seam01-claims-->0<!--/fact--> | <!--fact:seam01-bytes-->0<!--/fact--> B | <!--fact:seam01-checks-->4<!--/fact--> |
| [SEAM-02 RFI-clip sidechannel](../plain-english/seam-02.html) | `SIDECHANNEL-FALSIFIED` | <!--fact:seam02-claims-->0<!--/fact--> | <!--fact:seam02-bytes-->0<!--/fact--> B | <!--fact:seam02-checks-->9<!--/fact--> |
| [SETI Exo-IPM plasma broadening](../plain-english/seti-plasma.html) | `ERRATUM-ISSUED: PHYSICS HOLDS, EXTRACTION RETRACTED` | <!--fact:seti-claims-->0<!--/fact--> | <!--fact:seti-bytes-->218,446,012<!--/fact--> B | <!--fact:seti-checks-->11<!--/fact--> |
