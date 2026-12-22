---
title: "SETI Exo-IPM Plasma Broadening: Engineering Surface"
description: "Vendor provenance, dated erratum and retraction record, gate-by-gate binding, retention conventions, cliff grid, thresholds and declared deviations for the Exo-IPM plasma-broadening audit of Gajjar and Brown."
---

# SETI exo-IPM plasma broadening: engineering surface

> **Erratum (<!--fact:seti-eerr-date-->2026-12-21<!--/fact-->).** Retracted: `<!--fact:seti-eerr-ids-->`F7`, `F11`<!--/fact-->`. The published page prints `<!--fact:seti-eerr-law-->A × (2/π)·arctan(W0/Δν_sb)<!--/fact-->` (pp. 3, 13, 14); direct visual verification of the crop `<!--fact:seti-eerr-crop-->run/receipts/crops/p13_arctan-13.png<!--/fact-->` shows no square. Cause: <!--fact:seti-eerr-cause-->pdftotext/OCR dropped the Symbol-font pi glyph and linearised the raised numerator 2, manufacturing an arctan^2 the page never printed<!--/fact-->. Consequence: no paper-internal peak-loss contradiction survives, because the printed law returns <!--fact:seti-eerr-pct-->6.35<!--/fact--> percent against the paper's quoted <!--fact:seti-eerr-anchor-->6.0<!--/fact--> percent. Gate `G2` now pins the printed form and reports the retracted value only as the mutant that must not match the anchor.

## Verdict as the audit records it

Reproduced from the vendored `docs/FINDING.md` verdict table, so the gallery cannot drift from the audit it vendors: <!--fact:seti-vt-c-->3<!--/fact--> confirmed rows, <!--fact:seti-vt-b-->1<!--/fact--> bounded row, <!--fact:seti-vt-k-->1<!--/fact--> row carrying a normalisation caveat, <!--fact:seti-vt-r-->1<!--/fact--> retracted row.

| element of the claim | result | strongest evidence |
|---|---|---|
| narrowband tones are broadened by exo-IPM / stellar-wind plasma | **confirmed** | Eq. (<!--fact:seti-vt-1-->18<!--/fact-->)/(<!--fact:seti-vt-2-->21<!--/fact-->) reproduced to <!--fact:seti-vt-3-->14<!--/fact-->/<!--fact:seti-vt-4-->14<!--/fact--> equation checks; a <!--fact:seti-vt-5-->10<!--/fact--> Hz channel at <!--fact:seti-vt-6-->0.1<!--/fact--> GHz, r = <!--fact:seti-vt-7-->10<!--/fact--> R★ loses <!--fact:seti-vt-8-->18.1<!--/fact--> dB of analytic peak SNR |
| effect is stronger around active M-dwarfs | **confirmed** | `dM_max` broadening ≥ solar and its cliff ≥ solar's at every ν (gate `G<!--fact:seti-vt-9-->11<!--/fact-->`) |
| effect weakens at higher observing frequency | **confirmed** | Δν_pred <!--fact:seti-vt-10-->28.09<!--/fact--> Hz at <!--fact:seti-vt-11-->0.1<!--/fact--> GHz → <!--fact:seti-vt-12-->0.042<!--/fact--> Hz at <!--fact:seti-vt-13-->22.5<!--/fact--> GHz (ν^(−<!--fact:seti-vt-14-->6<!--/fact-->/<!--fact:seti-vt-15-->5<!--/fact-->), fact F<!--fact:seti-vt-16-->1<!--/fact-->) |
| broadening pushes tones below narrowband SETI thresholds | **true but bounded** | measured cliff ≤ <!--fact:seti-vt-17-->9.49<!--/fact--> dB inside the declared <!--fact:seti-vt-18-->0<!--/fact-->–<!--fact:seti-vt-19-->20<!--/fact--> dB ladder; the printed (<!--fact:seti-vt-20-->2<!--/fact-->/π)·arctan law implies at most <!--fact:seti-vt-21-->7.4<!--/fact--> dB (power) more peak loss than the channelised retention anywhere on the grid, while the structured background alone costs +<!--fact:seti-vt-22-->12.72<!--/fact--> dB |
| printed peak-loss law usable as a detector prediction | **yes, with a normalisation caveat** | the printed `(<!--fact:seti-vt-23-->2<!--/fact-->/π)·arctan(W<!--fact:seti-vt-24-->0<!--/fact-->/Δν_sb)` reproduces its own <!--fact:seti-vt-25-->6<!--/fact-->% anchor (<!--fact:seti-vt-26-->6.35<!--/fact-->%) and stays within <!--fact:seti-vt-27-->7.4<!--/fact--> dB (power) of the channelised retention over the whole grid, but it is a continuous peak-density ratio: read as channel power it is <!--fact:seti-vt-28-->1.6940<!--/fact-->× low against the bin-centred convention at the anchor (see the conventions table) |
| our original `arctan²` reading of that law | **retracted <!--fact:seti-vt-29-->2026<!--/fact-->-<!--fact:seti-vt-30-->12<!--/fact-->-<!--fact:seti-vt-31-->21<!--/fact-->, our extraction artifact** | the artifact exceeds <!--fact:seti-vt-32-->1<!--/fact--> above ν = <!--fact:seti-vt-33-->2.33<!--/fact--> GHz (grid: <!--fact:seti-vt-34-->5<!--/fact--> GHz onward, max <!--fact:seti-vt-35-->2.34<!--/fact--> at <!--fact:seti-vt-36-->22.5<!--/fact--> GHz) and disagrees with the channelised retention by up to <!--fact:seti-vt-37-->241<!--/fact-->× — <!--fact:seti-vt-38-->23.8<!--/fact--> dB (<!--fact:seti-vt-39-->48<!--/fact--> dB amplitude) at <!--fact:seti-vt-40-->0.1<!--/fact--> GHz — an absurdity that belonged to our extraction, not to the paper |

## Provenance
- Paper: Exo–IPM Scattering as a Hidden Gatekeeper of Narrowband Technosignatures, doi:<!--fact:seti-edoi-->10.3847/1538-4357/ae3d33<!--/fact-->, <!--fact:seti-eyear-->2,026<!--/fact-->.
- Erratum `<!--fact:seti-eerr-date2-->2026-12-21<!--/fact-->` recorded in the vendored `docs/FINDING.md` and in gate `G2` (`erratum.date`, `erratum.crop`, `erratum.printed_form`); the retracted findings are `<!--fact:seti-eerr-ids2-->`F7`, `F11`<!--/fact-->` and the confirmed physical claims are `<!--fact:seti-eerr-conf-->narrowband tones are broadened by exo-IPM / stellar-wind plasma; effect is stronger around active M-dwarfs; effect weakens at higher observing frequency<!--/fact-->`.
- Vendored under `harness/vendor/seti_plasma_pilot/` (receipts, sweep CSVs, preflight metadata, `docs/FINDING.md`); `pin.json` records `SHA256SUMS` and gate `G10` re-verifies <!--fact:seti-e10-->63<!--/fact--> entries per run.
- Slice `<!--fact:seti-eslice-->askap_sb64345<!--/fact-->` (Zenodo <!--fact:seti-zen-->17708754<!--/fact-->): <!--fact:seti-evalid-->2,832<!--/fact--> valid non-overlapping integrations across <!--fact:seti-ewin-->942<!--/fact--> windows; <!--fact:seti-ebytes-->218,446,012<!--/fact--> of <!--fact:seti-ecap-->524,288,000<!--/fact--> bytes on disk.
- Seed <!--fact:seti-seed-->20261220<!--/fact-->; sweep mode `declared_full_grid`; receipt flag `all_pass: true`.

## Detector and grid
Channelised detector: <!--fact:seti-echan-->128<!--/fact--> channels, integrate <!--fact:seti-ekin-->3<!--/fact-->, persist over <!--fact:seti-epers-->2<!--/fact--> frames at z >= <!--fact:seti-epz-->3.0<!--/fact-->, veto cells knocking out <= <!--fact:seti-eveto-->8<!--/fact--> channels. Sweep: <!--fact:seti-enu-->6<!--/fact--> frequencies x <!--fact:seti-ebro-->8<!--/fact--> broadening scalings x <!--fact:seti-ecw-->5<!--/fact--> channel widths x <!--fact:seti-esn-->8<!--/fact--> SNR rungs up to <!--fact:seti-eshi-->20<!--/fact--> dB = <!--fact:seti-ecl-->1,920<!--/fact--> cells per leg, <!--fact:seti-erows-->3,840<!--/fact--> cliff-map rows, <!--fact:seti-etot-->42,017,280<!--/fact--> trials total (<!--fact:seti-eg-->38,400,000<!--/fact--> Gaussian plus <!--fact:seti-er-->3,617,280<!--/fact--> real at <!--fact:seti-erp-->1,884<!--/fact--> per cell against <!--fact:seti-edc-->20,000<!--/fact--> declared - the slice caps the real leg).

## Gate binding

![Printed law, retention conventions and the retracted artifact](../assets/pilots/fig_07_seti_law_vs_physics.png)

| Gate | Binds | Receipt evidence |
|---|---|---|
| `G1` | printed equations reimplemented | <!--fact:seti-g1e-->14<!--/fact--> checks; mutant arms `M1_freq_exponent_5_6`, `M1b_c2_exponent_6_5`, `M1c_r_over_5_argument`, `M5_piecewise_break_at_5Rstar` flip results |
| `G2` | anchor plus erratum | printed law <!--fact:seti-g2a-->6.35<!--/fact--> percent vs quoted anchor <!--fact:seti-g2b-->6<!--/fact--> percent; retracted squared form <!--fact:seti-g2c-->0.99<!--/fact--> percent; crop `<!--fact:seti-g2d-->run/receipts/crops/p13_arctan-13.png<!--/fact-->` |
| `G3` | positive control | recovery <!--fact:seti-g3a-->1.00<!--/fact--> vs target <!--fact:seti-g3b-->0.99<!--/fact--> at <!--fact:seti-g3c-->12<!--/fact--> dB injected |
| `G4` | nu ordering + broadening clamp | recovery gain low-to-high nu <!--fact:seti-g4a-->0.3615<!--/fact-->; clamp flat <!--fact:seti-g4b-->0.0145<!--/fact--> |
| `G5` | absolute peak-channel fraction, Monte Carlo vs analytic | <!--fact:seti-g5a-->0.0578<!--/fact--> vs <!--fact:seti-g5b-->0.0578<!--/fact--> (rel err <!--fact:seti-g5c-->0.00072<!--/fact-->); x<!--fact:seti-g5d-->5.82<!--/fact--> against the retracted squared form, x<!--fact:seti-g5e-->0.911<!--/fact--> against the printed law |
| `G6` | null control, Gaussian noise | FAR <!--fact:seti-g6a-->0.0<!--/fact--> over <!--fact:seti-g6b-->2,000<!--/fact--> trials vs ceiling <!--fact:seti-g6c-->0.0045<!--/fact--> |
| `G7` | null control, real RFI | naive-Gaussian FAR <!--fact:seti-g7a-->17.8<!--/fact--> (x<!--fact:seti-g7b-->178<!--/fact--> inflation); mitigated FAR <!--fact:seti-g7c-->0.0<!--/fact--> vs band <!--fact:seti-g7d-->0.0021<!--/fact-->; background penalty <!--fact:seti-g7e-->12.72<!--/fact--> dB / <!--fact:seti-g7f-->21.8<!--/fact--> sigma; calibrated threshold z = <!--fact:seti-g7g-->26.09<!--/fact--> |
| `G8` | declared-grid bookkeeping smoke | <!--fact:seti-g8a-->2<!--/fact--> micro rows; declared grid <!--fact:seti-g8b-->1,920<!--/fact--> cells / <!--fact:seti-g8c-->38,400,000<!--/fact--> trials |
| `G9` | data budget | <!--fact:seti-g9a-->186.7<!--/fact--> downloaded vs <!--fact:seti-g9b-->524.3<!--/fact--> cap |
| `G10` | receipt integrity | <!--fact:seti-g10a-->63<!--/fact--> pinned entries; digest mutants `M3a_drifted_digest`, `M3b_dropped_entry`, `M3c_missing_root` fail |
| `G11` | cliff structure | origin-forced slope <!--fact:seti-g11a-->0.574<!--/fact--> dB/dB over <!--fact:seti-g11b-->7<!--/fact--> bound points (<!--fact:seti-g11c-->8<!--/fact--> arms); clean-tone cliff <!--fact:seti-g11d-->1.59<!--/fact--> dB Gaussian / <!--fact:seti-g11e-->14.31<!--/fact--> dB real; worst unbound requirement <!--fact:seti-g11f-->61.92<!--/fact--> dB |

All <!--fact:seti-egates-->11<!--/fact--> gates pass (`all_pass: true`); erratum bookkeeping lives in `G2`, which fails if the printed form, the crop or the retracted list drifts.

## Peak-retention conventions
Three retention values are reported for the same anchor (W0 = <!--fact:seti-ecw-->1<!--/fact--> Hz, Delta-nu_SB = <!--fact:seti-ecd-->10<!--/fact--> Hz, Lorentzian HWHM Gamma = W0 + c = <!--fact:seti-ecg-->11<!--/fact--> Hz) because the paper quotes a density ratio and the channelised model returns a windowed fraction; `pin.json` and the harness receipt carry all three so no page can quote one as another.

| Convention | Value | Definition |
|---|---|---|
| continuous peak density | <!--fact:seti-ecv1-->6.35<!--/fact--> | `(2/π)·arctan(W0/Δν_sb)`; no channel window |
| analytic bin-centered convolution (`G2`) | <!--fact:seti-ecv2-->9.80<!--/fact--> | `<!--fact:seti-ecv2d-->conv(W0,Dnu_sb)/f(0)<!--/fact-->` with a <!--fact:seti-ecv2c-->1<!--/fact--> Hz top-hat channel, normalised `f(Δν_sb)/f(0)` against the unbroadened line's peak `f(0) = <!--fact:seti-ecv2f-->0.59033<!--/fact-->`; ratio <!--fact:seti-ecv2r-->1.6940<!--/fact--> = `1/f(0)` |
| absolute peak-channel fraction (`G5`) | <!--fact:seti-ecv3-->5.78<!--/fact--> analytic, <!--fact:seti-ecv3m-->5.78<!--/fact--> Monte Carlo (<!--fact:seti-ecv3n-->2,000<!--/fact--> draws, rel err <!--fact:seti-ecv3e-->0.00072<!--/fact-->) | power in the brightest <!--fact:seti-ecv3c-->1<!--/fact--> Hz channel under uniform sub-bin scalloping of plus or minus <!--fact:seti-ecv3h-->0.5<!--/fact--> Hz |

The two channelised conventions differ by exactly <!--fact:seti-ecrd-->1.6940<!--/fact-->, the reciprocal of `f(0)`; neither is what the paper prints, and the paper's <!--fact:seti-ecrp-->6.35<!--/fact--> percent is consistent with its own text.

## Anchor arithmetic and the retracted artifact
Anchor inputs: broadening <!--fact:seti-fdnu-->10<!--/fact--> Hz, channel <!--fact:seti-fw0-->1<!--/fact--> Hz (ratio <!--fact:seti-fratio-->0.1<!--/fact-->). Printed law (continuous density): <!--fact:seti-fl-->6.3451<!--/fact-->; analytic channel convolution: <!--fact:seti-fc-->9.7969<!--/fact-->; absolute peak-channel fraction: <!--fact:seti-fap-->5.7835<!--/fact-->; anchor quoted: <!--fact:seti-fa-->6<!--/fact-->. Retracted squared form, un-normalised: <!--fact:seti-fu-->0.9934<!--/fact--> (x<!--fact:seti-fu2-->6<!--/fact--> below the printed law) and normalised: <!--fact:seti-fn-->0.4026<!--/fact--> (x<!--fact:seti-fn2-->147<!--/fact--> below the channel-normalisation reference f(0)); the un-normalised artifact crosses unity above nu = <!--fact:seti-fx1-->2.33<!--/fact--> GHz and reaches <!--fact:seti-fx2-->2.34<!--/fact--> at nu = <!--fact:seti-fx3-->22.5<!--/fact--> GHz, which is why it could never have been the published law. The vendored `docs/FINDING.md` line: `erratum 2026-12-21: the printed law (2/pi) arctan(W0/Dnu_sb) reproduces the paper's own 6% anchor (6.35%), so no paper-internal peak-loss contradiction survives; the arctan^2 form was our extraction artifact`.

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
- `[E]` erratum `<!--fact:seti-l4-->2026-12-21<!--/fact-->`: the `arctan^2` reading was this audit's PDF text-extraction artifact (dropped `π` glyph, linearised raised `2`); it is retained in `G2` and in the cliff grid only as the mutant that must not match the anchor, never as a property of the paper. Which convention the paper's own detector used stays unresolved until a companion code release exists (`GAP-3`).
- No code release (`GAP-3`): every curve is an audit re-derivation, bound by `G1` reimplementation checks and the `G5` Monte-Carlo agreement.

## Reproduce
Vendor pin `harness/vendor/seti_plasma_pilot/pin.json` re-verifies `SHA256SUMS` (<!--fact:seti-r1-->63<!--/fact--> entries); the sweep receipts carry <!--fact:seti-r2-->42,017,280<!--/fact--> trials over <!--fact:seti-r3-->3,840<!--/fact--> cells. Verdict `ERRATUM-ISSUED: PHYSICS HOLDS, EXTRACTION RETRACTED`: the confirmed physical claims are `<!--fact:seti-r4-->narrowband tones are broadened by exo-IPM / stellar-wind plasma; effect is stronger around active M-dwarfs; effect weakens at higher observing frequency<!--/fact-->`, the retracted extraction findings are `<!--fact:seti-r5-->`F7`, `F11`<!--/fact-->`, and the peak-loss law is usable as a detector prediction only with the normalisation caveat recorded above. Plain-English: [seti-plasma](../plain-english/seti-plasma.html); audit method: [six-pilot audit](six-pilots-audit.html). The open-data follow-up on this same paper: [engineering report](seti-exoipm-opendata.html) / [plain English](../plain-english/seti-exoipm-opendata.html).
