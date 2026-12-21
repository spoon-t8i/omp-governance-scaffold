---
title: "SETI Plasma Broadening: A Printed Law Against Its Own Anchor"
description: "Plain-English account of auditing a published claim that exo-IPM plasma scattering gates narrowband technosignatures: the channelised detector physics survived, the printed peak-retention law contradicts the paper's own worked example."
---

# SETI plasma broadening: a formula that fails its own example

![Printed law versus channelised physics](../assets/pilots/fig_07_seti_law_vs_physics.png)

Gajjar and Brown (<!--fact:seti-eyear-->2,026<!--/fact-->) argue that scattering in the local interstellar medium ("exo-IPM") broadens artificial narrowband signals, with a width falling as nu^<!--fact:seti-c2exp-->(6/5)<!--/fact--> toward low frequencies, and that this broadening can push technosignatures under the detection thresholds of real SETI searches. The paper even works a numeric anchor: a tone smeared to <!--fact:seti-anchor-dnu-->10<!--/fact--> Hz wide observed through a <!--fact:seti-anchor-w0-->1<!--/fact--> Hz channel should retain <!--fact:seti-anchor-ret-->6<!--/fact--> percent of its peak.

| Question | Answer |
|---|---|
| What held up | The physics and the detector arithmetic: the nu^<!--fact:seti-c2exp2-->(6/5)<!--/fact--> decay, the ordering of mild against violent scattering cells, and the full channelised convolution - matched by <!--fact:seti-trials-->42,017,280<!--/fact--> Monte Carlo trials. |
| What collapsed | The printed peak-retention curve: at the paper's own anchor it returns <!--fact:seti-arc2pct-->0.9934<!--/fact--> percent where the paper quotes <!--fact:seti-anchor-ret2-->6<!--/fact-->, and elsewhere it is off by up to x<!--fact:seti-f11x-->241<!--/fact--> (<!--fact:seti-f11db-->23.8<!--/fact--> dB) - and it predicts a peak-retention fraction above one. |
| What really sets the cliff | Human interference: on the real <!--fact:seti-slice-->askap_sb64345<!--/fact--> slice the radio-frequency background alone costs <!--fact:seti-bgpen-->12.72<!--/fact--> dB - more than every plasma penalty except the most violent cells. |
| Verdict | `LAW-FALSIFIED` - the printed law fails its own anchor; <!--fact:seti-claims-->0<!--/fact--> of the paper's quantitative claims survive this audit, and <!--fact:seti-checks-->11<!--/fact--> independent gates bind every number here. |

## The anchor test

The audit re-implemented the paper's printed equations and checked them <!--fact:seti-g1-->14<!--/fact--> ways before touching data, then evaluated the printed arctan-squared peak-retention law at the paper's own anchor. Three things have to agree: the number the text quotes, the formula as printed, and the honest channelised convolution.

| Question | Answer |
|---|---|
| Anchor the paper quotes | <!--fact:seti-a1-->6<!--/fact--> percent |
| Linear Lorentzian channel model | <!--fact:seti-a2-->6.3451<!--/fact--> percent - reproduces the anchor |
| Printed arctan-squared, un-normalised | <!--fact:seti-a3-->0.9934<!--/fact--> percent - x<!--fact:seti-a3r-->6.4<!--/fact--> too small |
| Printed arctan-squared, normalised | <!--fact:seti-a4-->0.4026<!--/fact--> percent - x<!--fact:seti-a4r-->15.8<!--/fact--> too small |
| Channelised convolution (the truth) | <!--fact:seti-a5-->9.7969<!--/fact--> percent |

Either reading fails, and which one was intended is an open `[E]` ambiguity the paper never resolves: taken as printed, the curve misses the anchor by x<!--fact:seti-a6-->6.4<!--/fact-->; renormalise it and it misses by x<!--fact:seti-a7-->15.8<!--/fact-->. The failure is not local - above nu = <!--fact:seti-xover-->2.33<!--/fact--> GHz the printed expression exceeds one, a fraction of a peak larger than the peak itself, maxing at <!--fact:seti-arc2max-->2.34<!--/fact--> at <!--fact:seti-arc2maxnu-->22.5<!--/fact--> GHz. A law that outputs retention above unity cannot be the law the paper meant.

## What did survive
- The broadening law: predicted width falls from <!--fact:seti-d1-->28.09<!--/fact--> Hz at <!--fact:seti-d2-->0.1<!--/fact--> GHz to <!--fact:seti-d3-->0.042<!--/fact--> Hz at <!--fact:seti-d4-->22.5<!--/fact--> GHz, exactly the nu^<!--fact:seti-d5-->(6/5)<!--/fact--> decay.
- The channelised convolution: Monte Carlo (<!--fact:seti-g5mc-->0.0578<!--/fact-->) against an independent analytic evaluation (<!--fact:seti-g5an-->0.0578<!--/fact-->), relative error <!--fact:seti-g5rel-->0.00072<!--/fact--> - and both sit x<!--fact:seti-g5ov-->5.82<!--/fact--> away from the printed curve.
- The detector finds what is there: a tone injected at <!--fact:seti-g3s-->12<!--/fact--> dB was recovered <!--fact:seti-g3r-->1.00<!--/fact--> of the time against a <!--fact:seti-g3t-->0.99<!--/fact--> target.
- Ordering holds: recovery rises <!--fact:seti-g4g-->0.3615<!--/fact--> from <!--fact:seti-nulo-->0.1<!--/fact--> GHz to <!--fact:seti-nuhi-->22.5<!--/fact--> GHz, and zeroing the broadening leaves recovery flat (<!--fact:seti-g4f-->0.0145<!--/fact-->).

## Where the cliff actually is

![Required-SNR cliff versus frequency](../assets/pilots/fig_06_seti_plasma_cliff.png)

The honest question is not whether plasma broadens a tone - it does - but how much extra signal strength a real search must budget. On the Gaussian null leg at a <!--fact:seti-chz-->10<!--/fact--> Hz channel:

| nu (GHz) | broadening (Hz) | SNR cost (dB) | required SNR |
|---|---|---|---|
| <!--fact:seti-pg-0.1-n-->0.1<!--/fact--> | <!--fact:seti-pg-0.1-d-->28.087<!--/fact--> | <!--fact:seti-pg-0.1-l-->-18.135<!--/fact--> | no crossing by <!--fact:seti-pg-0.1-x-->20<!--/fact--> dB |
| <!--fact:seti-pg-0.3-n-->0.3<!--/fact--> | <!--fact:seti-pg-0.3-d-->7.5155<!--/fact--> | <!--fact:seti-pg-0.3-l-->-8.2553<!--/fact--> | <!--fact:seti-pg-0.3-c-->7.1592<!--/fact--> |
| <!--fact:seti-pg-1.42-n-->1.42<!--/fact--> | <!--fact:seti-pg-1.42-d-->1.1635<!--/fact--> | <!--fact:seti-pg-1.42-l-->-1.4486<!--/fact--> | <!--fact:seti-pg-1.42-c-->2.4828<!--/fact--> |
| <!--fact:seti-pg-5-n-->5<!--/fact--> | <!--fact:seti-pg-5-d-->0.2569<!--/fact--> | <!--fact:seti-pg-5-l-->-0.3148<!--/fact--> | <!--fact:seti-pg-5-c-->1.7245<!--/fact--> |
| <!--fact:seti-pg-10-n-->10<!--/fact--> | <!--fact:seti-pg-10-d-->0.1118<!--/fact--> | <!--fact:seti-pg-10-l-->-0.1365<!--/fact--> | <!--fact:seti-pg-10-c-->1.6482<!--/fact--> |
| <!--fact:seti-pg-22.5-n-->22.5<!--/fact--> | <!--fact:seti-pg-22.5-d-->0.0423<!--/fact--> | <!--fact:seti-pg-22.5-l-->-0.0515<!--/fact--> | <!--fact:seti-pg-22.5-c-->1.6113<!--/fact--> |

Across the <!--fact:seti-pts-->7<!--/fact--> cliff points that bind, required SNR climbs <!--fact:seti-slope-->0.574<!--/fact--> dB for every dB of analytic retention loss (origin-forced fit) - so the headline requirement is a convention bracket, not a number: <!--fact:seti-b1-->32.55<!--/fact-->-<!--fact:seti-b2-->63.51<!--/fact--> dB on the power convention, <!--fact:seti-b3-->45.28<!--/fact-->-<!--fact:seti-b4-->76.24<!--/fact--> dB on amplitude.

## Interference owns the real cliff
On the real slice the interference penalty arrives before any plasma penalty: <!--fact:seti-bg-->12.72<!--/fact--> dB from the radio-frequency background alone (<!--fact:seti-sig-->21.8<!--/fact--> sigma of threshold inflation). The clean-tone plasma cliff is <!--fact:seti-c0g-->1.59<!--/fact--> dB on Gaussian noise and <!--fact:seti-c0r-->14.31<!--/fact--> dB on real data, while a broadened-M-dwarf cell never crosses the ladder at all even at the <!--fact:seti-hi-->20<!--/fact--> dB top rung - its worst requirement of <!--fact:seti-wdm-->61.92<!--/fact--> dB sits beyond every rung. Thresholds inherit the bias: a Gaussian-calibrated threshold misfires on real RFI <!--fact:seti-fn-->17.8<!--/fact--> of the time (x<!--fact:seti-fi-->178<!--/fact--> inflation), and after persistence plus polyspectral mitigation the out-of-sample false-alarm rate is <!--fact:seti-fm-->0.0<!--/fact--> against an expected band of <!--fact:seti-fb-->0.0021<!--/fact-->. On Gaussian noise the pipeline itself fires <!--fact:seti-f6-->0.0<!--/fact--> false alarms in <!--fact:seti-f6n-->2,000<!--/fact--> trials against a ceiling of <!--fact:seti-f6c-->0.0045<!--/fact-->.

## What the paper leaves unspecified
- `GAP-1`: the proportionality constant in the broadening equation has no numerical value anywhere in the paper.
- `GAP-2`: no absolute detection threshold - no SNR or sigma number, nothing facility-specific - appears at all.
- `GAP-3`: no code or data release, so every curve had to be re-derived from the text (companion-code search: negative).
- `GAP-4`: no numerical crossover frequency is stated; the audit's own crossover sits at <!--fact:seti-x2-->2.33<!--/fact--> GHz.
- `GAP-5`: the integral kernel and prefactor are not recoverable from the text; only the frequency exponent and the column-density integral are.

## Deviations from the plan (section 10)
- The real leg runs <!--fact:seti-t1-->3,617,280<!--/fact--> trials - <!--fact:seti-t2-->1,884<!--/fact--> per cell against the declared <!--fact:seti-t3-->20,000<!--/fact--> - because the <!--fact:seti-t4-->askap_sb64345<!--/fact--> slice holds <!--fact:seti-t5-->2,832<!--/fact--> non-overlapping integrations and windows are never reused.
- Bookkeeping: <!--fact:seti-t6-->1,920<!--/fact--> cells per leg, <!--fact:seti-t7-->3,840<!--/fact--> cliff-map rows, <!--fact:seti-t8-->42,017,280<!--/fact--> trials swept (<!--fact:seti-t9-->38,400,000<!--/fact--> Gaussian plus <!--fact:seti-t10-->3,617,280<!--/fact--> real).
- The required-SNR headline is published as a bracket because the cliff moves <!--fact:seti-t11-->0.574<!--/fact--> dB per dB of retention loss.
- Gate `G11` (cliff structure) was added mid-run, taking the harness from ten gates to <!--fact:seti-t12-->11<!--/fact-->; it passed, and all <!--fact:seti-t13-->11<!--/fact--> pass.
- Sweep order is nu-first - each frequency finishes its whole SNR ladder before the next - so an interrupted run leaves a usable partial map.

## Bottom line
The astrophysics is real; the published formula is not. `LAW-FALSIFIED` rests on <!--fact:seti-t14-->11<!--/fact--> independent gates, <!--fact:seti-t15-->42,017,280<!--/fact--> trials, <!--fact:seti-t16-->63<!--/fact--> pinned receipt entries re-verified per run - and zero surviving quantitative claims. Gate-by-gate detail: [engineering track](../engineering/seti-plasma.html); method and vendor layout: [audit surface](../engineering/six-pilots-audit.html).
