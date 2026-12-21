---
title: "SETI Exo-IPM Plasma Broadening: Engineering Surface"
description: "Vendor provenance, gate-by-gate binding, cliff grid, thresholds and declared deviations for the Exo-IPM plasma-broadening audit of Gajjar and Brown."
---

# SETI Exo-IPM plasma broadening: engineering surface

## Provenance
- Paper: Exo–IPM Scattering as a Hidden Gatekeeper of Narrowband Technosignatures, doi:<!--fact:seti-edoi-->10.3847/1538-4357/ae3d33<!--/fact-->, <!--fact:seti-eyear-->2,026<!--/fact-->.
- Vendored under `harness/vendor/seti_plasma_pilot/` (receipts, sweep CSVs, preflight metadata, `docs/FINDING.md`); `pin.json` records `SHA256SUMS` and gate `G10` re-verifies <!--fact:seti-e10-->63<!--/fact--> entries per run.
- Slice `<!--fact:seti-eslice-->askap_sb64345<!--/fact-->` (Zenodo <!--fact:seti-zen-->17708754<!--/fact-->): <!--fact:seti-evalid-->2,832<!--/fact--> valid non-overlapping integrations across <!--fact:seti-ewin-->942<!--/fact--> windows; <!--fact:seti-ebytes-->218,446,012<!--/fact--> of <!--fact:seti-ecap-->524,288,000<!--/fact--> bytes on disk.
- Seed <!--fact:seti-seed-->20261220<!--/fact-->; sweep mode `declared_full_grid`; receipt flag `all_pass: true`.

## Detector and grid
Channelised detector: <!--fact:seti-echan-->128<!--/fact--> channels, integrate <!--fact:seti-ekin-->3<!--/fact-->, persist over <!--fact:seti-epers-->2<!--/fact--> frames at z >= <!--fact:seti-epz-->3.0<!--/fact-->, veto cells knocking out <= <!--fact:seti-eveto-->8<!--/fact--> channels. Sweep: <!--fact:seti-enu-->6<!--/fact--> frequencies x <!--fact:seti-ebro-->8<!--/fact--> broadening scalings x <!--fact:seti-ecw-->5<!--/fact--> channel widths x <!--fact:seti-esn-->8<!--/fact--> SNR rungs up to <!--fact:seti-eshi-->20<!--/fact--> dB = <!--fact:seti-ecl-->1,920<!--/fact--> cells per leg, <!--fact:seti-erows-->3,840<!--/fact--> cliff-map rows, <!--fact:seti-etot-->42,017,280<!--/fact--> trials total (<!--fact:seti-eg-->38,400,000<!--/fact--> Gaussian plus <!--fact:seti-er-->3,617,280<!--/fact--> real at <!--fact:seti-erp-->1,884<!--/fact--> per cell against <!--fact:seti-edc-->20,000<!--/fact--> declared - the slice caps the real leg).

## Gate binding

![Printed law versus channelised physics](../assets/pilots/fig_07_seti_law_vs_physics.png)

| Gate | Binds | Receipt evidence |
|---|---|---|
| `G1` | printed equations reimplemented | <!--fact:seti-g1e-->14<!--/fact--> checks; mutant arms `M1_freq_exponent_5_6`, `M1b_c2_exponent_6_5`, `M1c_r_over_5_argument`, `M5_piecewise_break_at_5Rstar` flip results |
| `G2` | F11 worked anchor | printed arc-squared <!--fact:seti-g2a-->0.9934<!--/fact--> percent vs quoted anchor <!--fact:seti-g2b-->6<!--/fact--> percent |
| `G3` | positive control | recovery <!--fact:seti-g3a-->1.00<!--/fact--> vs target <!--fact:seti-g3b-->0.99<!--/fact--> at <!--fact:seti-g3c-->12<!--/fact--> dB injected |
| `G4` | nu ordering + broadening clamp | recovery gain low-to-high nu <!--fact:seti-g4a-->0.3615<!--/fact-->; clamp flat <!--fact:seti-g4b-->0.0145<!--/fact--> |
| `G5` | channelised law, Monte Carlo vs analytic | <!--fact:seti-g5a-->0.0578<!--/fact--> vs <!--fact:seti-g5b-->0.0578<!--/fact--> (rel err <!--fact:seti-g5c-->0.00072<!--/fact-->); x<!--fact:seti-g5d-->5.82<!--/fact--> vs printed curve |
| `G6` | null control, Gaussian noise | FAR <!--fact:seti-g6a-->0.0<!--/fact--> over <!--fact:seti-g6b-->2,000<!--/fact--> trials vs ceiling <!--fact:seti-g6c-->0.0045<!--/fact--> |
| `G7` | null control, real RFI | naive-Gaussian FAR <!--fact:seti-g7a-->17.8<!--/fact--> (x<!--fact:seti-g7b-->178<!--/fact--> inflation); mitigated FAR <!--fact:seti-g7c-->0.0<!--/fact--> vs band <!--fact:seti-g7d-->0.0021<!--/fact-->; background penalty <!--fact:seti-g7e-->12.72<!--/fact--> dB / <!--fact:seti-g7f-->21.8<!--/fact--> sigma; calibrated threshold z = <!--fact:seti-g7g-->26.09<!--/fact--> |
| `G8` | declared-grid bookkeeping smoke | <!--fact:seti-g8a-->2<!--/fact--> micro rows; declared grid <!--fact:seti-g8b-->1,920<!--/fact--> cells / <!--fact:seti-g8c-->38,400,000<!--/fact--> trials |
| `G9` | data budget | <!--fact:seti-g9a-->186.7<!--/fact--> downloaded vs <!--fact:seti-g9b-->524.3<!--/fact--> cap |
| `G10` | receipt integrity | <!--fact:seti-g10a-->63<!--/fact--> pinned entries; digest mutants `M3a_drifted_digest`, `M3b_dropped_entry`, `M3c_missing_root` fail |
| `G11` | cliff structure | origin-forced slope <!--fact:seti-g11a-->0.574<!--/fact--> dB/dB over <!--fact:seti-g11b-->7<!--/fact--> bound points (<!--fact:seti-g11c-->8<!--/fact--> arms); clean-tone cliff <!--fact:seti-g11d-->1.59<!--/fact--> dB Gaussian / <!--fact:seti-g11e-->14.31<!--/fact--> dB real; worst unbound requirement <!--fact:seti-g11f-->61.92<!--/fact--> dB |

All <!--fact:seti-egates-->11<!--/fact--> gates pass (`all_pass: true`).

## F11 anchor arithmetic
Anchor inputs: broadening <!--fact:seti-fdnu-->10<!--/fact--> Hz, channel <!--fact:seti-fw0-->1<!--/fact--> Hz (ratio <!--fact:seti-fratio-->0.1<!--/fact-->). Printed arctan-squared un-normalised: <!--fact:seti-fu-->0.9934<!--/fact-->; normalised: <!--fact:seti-fn-->0.4026<!--/fact-->; linear Lorentzian: <!--fact:seti-fl-->6.3451<!--/fact-->; channelised convolution: <!--fact:seti-fc-->9.7969<!--/fact-->; anchor quoted: <!--fact:seti-fa-->6<!--/fact-->. The vendored `FINDING.md` line: `F11: printed arctan^2 cannot produce the paper's own 6% anchor`.

## Cliff grid, real leg, <!--fact:seti-echz-->10<!--/fact--> Hz channel

![Cliff map](../assets/pilots/fig_06_seti_plasma_cliff.png)

| class | nu (GHz) | broadening (Hz) | SNR cost (dB) | required SNR (dB) |
|---|---|---|---|---|
| `<!--fact:seti-er-solar-0.1-k-->solar<!--/fact-->` | <!--fact:seti-er-solar-0.1-n-->0.1<!--/fact--> | <!--fact:seti-er-solar-0.1-d-->28.087<!--/fact--> | <!--fact:seti-er-solar-0.1-l-->-18.135<!--/fact--> | never |
| `<!--fact:seti-er-dM_max-0.1-k-->dM_max<!--/fact-->` | <!--fact:seti-er-dM_max-0.1-n-->0.1<!--/fact--> | <!--fact:seti-er-dM_max-0.1-d-->4542.03<!--/fact--> | <!--fact:seti-er-dM_max-0.1-l-->-61.9235<!--/fact--> | never |
| `<!--fact:seti-er-solar-0.3-k-->solar<!--/fact-->` | <!--fact:seti-er-solar-0.3-n-->0.3<!--/fact--> | <!--fact:seti-er-solar-0.3-d-->7.5155<!--/fact--> | <!--fact:seti-er-solar-0.3-l-->-8.2553<!--/fact--> | never |
| `<!--fact:seti-er-dM_max-0.3-k-->dM_max<!--/fact-->` | <!--fact:seti-er-dM_max-0.3-n-->0.3<!--/fact--> | <!--fact:seti-er-dM_max-0.3-d-->1215.36<!--/fact--> | <!--fact:seti-er-dM_max-0.3-l-->-50.4778<!--/fact--> | never |
| `<!--fact:seti-er-solar-1.42-k-->solar<!--/fact-->` | <!--fact:seti-er-solar-1.42-n-->1.42<!--/fact--> | <!--fact:seti-er-solar-1.42-d-->1.1635<!--/fact--> | <!--fact:seti-er-solar-1.42-l-->-1.4486<!--/fact--> | <!--fact:seti-er-solar-1.42-c-->17.7036<!--/fact--> |
| `<!--fact:seti-er-dM_max-1.42-k-->dM_max<!--/fact-->` | <!--fact:seti-er-dM_max-1.42-n-->1.42<!--/fact--> | <!--fact:seti-er-dM_max-1.42-d-->188.15<!--/fact--> | <!--fact:seti-er-dM_max-1.42-l-->-34.3147<!--/fact--> | never |
| `<!--fact:seti-er-solar-5-k-->solar<!--/fact-->` | <!--fact:seti-er-solar-5-n-->5<!--/fact--> | <!--fact:seti-er-solar-5-d-->0.2569<!--/fact--> | <!--fact:seti-er-solar-5-l-->-0.3148<!--/fact--> | <!--fact:seti-er-solar-5-c-->15.2096<!--/fact--> |
| `<!--fact:seti-er-dM_max-5-k-->dM_max<!--/fact-->` | <!--fact:seti-er-dM_max-5-n-->5<!--/fact--> | <!--fact:seti-er-dM_max-5-d-->41.5418<!--/fact--> | <!--fact:seti-er-dM_max-5-l-->-21.3926<!--/fact--> | never |
| `<!--fact:seti-er-solar-10-k-->solar<!--/fact-->` | <!--fact:seti-er-solar-10-n-->10<!--/fact--> | <!--fact:seti-er-solar-10-d-->0.1118<!--/fact--> | <!--fact:seti-er-solar-10-l-->-0.1365<!--/fact--> | <!--fact:seti-er-solar-10-c-->14.6179<!--/fact--> |
| `<!--fact:seti-er-dM_max-10-k-->dM_max<!--/fact-->` | <!--fact:seti-er-dM_max-10-n-->10<!--/fact--> | <!--fact:seti-er-dM_max-10-d-->18.0821<!--/fact--> | <!--fact:seti-er-dM_max-10-l-->-14.5822<!--/fact--> | never |
| `<!--fact:seti-er-solar-22.5-k-->solar<!--/fact-->` | <!--fact:seti-er-solar-22.5-n-->22.5<!--/fact--> | <!--fact:seti-er-solar-22.5-d-->0.0423<!--/fact--> | <!--fact:seti-er-solar-22.5-l-->-0.0515<!--/fact--> | <!--fact:seti-er-solar-22.5-c-->14.3655<!--/fact--> |
| `<!--fact:seti-er-dM_max-22.5-k-->dM_max<!--/fact-->` | <!--fact:seti-er-dM_max-22.5-n-->22.5<!--/fact--> | <!--fact:seti-er-dM_max-22.5-d-->6.8333<!--/fact--> | <!--fact:seti-er-dM_max-22.5-l-->-7.6673<!--/fact--> | never |

The `dM_max` cells never cross (worst requirement <!--fact:seti-ewdm-->61.92<!--/fact--> dB); solar cells cross between <!--fact:seti-erc1-->14.3655<!--/fact--> and <!--fact:seti-erc2-->17.7036<!--/fact--> dB - the RFI background sets the envelope, plasma tilts it. Grid-wide required-SNR brackets: <!--fact:seti-eb1-->32.55<!--/fact-->-<!--fact:seti-eb2-->63.51<!--/fact--> dB (power) vs <!--fact:seti-eb3-->45.28<!--/fact-->-<!--fact:seti-eb4-->76.24<!--/fact--> dB (amplitude).

## Declared deviations (section 10)

| Deviation | Basis |
|---|---|
| nu-first sweep ordering | atomic per-nu rewrites; an interrupted run leaves a consistent partial map |
| real leg capped at <!--fact:seti-dva-->1,884<!--/fact--> trials per cell against <!--fact:seti-dvb-->20,000<!--/fact--> declared | slice supplies <!--fact:seti-dvc-->2,832<!--/fact--> non-overlapping integrations; windows are never reused |
| real-leg trial count <!--fact:seti-dvg-->3,617,280<!--/fact--> vs declared-grid bookkeeping <!--fact:seti-dvh-->38,400,000<!--/fact--> | both legs share one cliff map of <!--fact:seti-dvi-->3,840<!--/fact--> rows |
| required-SNR headline published as a convention bracket | retention-loss slope <!--fact:seti-dvd-->0.574<!--/fact--> dB/dB makes single-number answers convention-dependent |
| gate `G11` added at run time (ten gates to <!--fact:seti-dve-->11<!--/fact-->) | cliff-structure assertions absent from the plan; <!--fact:seti-dvf-->11<!--/fact--> passes |

## Limits
- One sky slice (`<!--fact:seti-l1-->askap_sb64345<!--/fact-->`); the Gaussian leg carries the declared grid, the real leg is slice-bounded.
- `[E]`: normalised versus un-normalised intent of the printed arctan-squared is unresolved in the source; both readings fail the anchor (x<!--fact:seti-l4-->6.4<!--/fact--> and x<!--fact:seti-l5-->15.8<!--/fact-->).
- No code release (`GAP-3`): every curve is an audit re-derivation, bound by `G1` reimplementation checks and the `G5` Monte-Carlo agreement.

## Reproduce
Vendor pin `harness/vendor/seti_plasma_pilot/pin.json` re-verifies `SHA256SUMS` (<!--fact:seti-r1-->63<!--/fact--> entries); the sweep receipts carry <!--fact:seti-r2-->42,017,280<!--/fact--> trials over <!--fact:seti-r3-->3,840<!--/fact--> cells. Verdict `LAW-FALSIFIED`: the printed law fails its own anchor; <!--fact:seti-r4-->0<!--/fact--> of the paper's quantitative claims survive. Plain-English: [seti-plasma](../plain-english/seti-plasma.html); audit method: [six-pilot audit](six-pilots-audit.html).
