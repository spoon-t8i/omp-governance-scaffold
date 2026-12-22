---
title: "SETI Plasma Broadening: What Survived, and What This Audit Retracted"
description: "Plain-English account of auditing a published claim that exo-IPM plasma scattering gates narrowband technosignatures: the physics, the channelised detector and the trial-count sweep survived; one peak-retention law was mis-extracted by this audit and is retracted in a dated erratum."
---

# SETI plasma broadening: what survived, and what we retracted

![Printed law, the three retention conventions, and the retracted arctangent-squared artifact](../assets/pilots/fig_07_seti_law_vs_physics.png)

> **Erratum (<!--fact:seti-perr-date-->2026-12-21<!--/fact-->).** Two findings of this audit are retracted: that the paper prints a *squared* arctangent as its peak-retention law, and that the law contradicts the paper's own worked anchor - together `<!--fact:seti-perr-ids-->`F7`, `F11`<!--/fact-->`. The paper prints `<!--fact:seti-perr-law-->A × (2/π)·arctan(W0/Δν_sb)<!--/fact-->`, no square, which typeset as `<!--fact:seti-perr-form-->A x (2/pi) arctan(W0/Dnu_sb), pp. 3, 13, 14<!--/fact-->`; that is what the rendered page crop `<!--fact:seti-perr-crop-->run/receipts/crops/p13_arctan-13.png<!--/fact-->` shows to the eye. The squared reading was built by this audit's own PDF text extraction: <!--fact:seti-perr-cause-->pdftotext/OCR dropped the Symbol-font pi glyph and linearised the raised numerator 2, manufacturing an arctan^2 the page never printed<!--/fact-->. Read with the law the paper actually printed, the paper agrees with itself - the formula returns <!--fact:seti-perr-pct-->6.35<!--/fact--> percent where the text quotes <!--fact:seti-perr-anchor-->6.0<!--/fact--> percent.

The paper under audit argues that scattering in the plasma around another star smears a narrow radio tone across neighbouring frequency channels, and that this - not the transmitter - decides whether a search can see the tone at all. It backs that with a scattering law, a channelised detector model, and a worked anchor: a <!--fact:seti-pw0-->1<!--/fact--> Hz-wide broadening in a <!--fact:seti-pdnu-->10<!--/fact--> Hz channel should keep <!--fact:seti-panchor-->6.0<!--/fact--> percent of the peak signal-to-noise ratio.

| Question | Answer |
|---|---|
| What held up | The physics and the detector arithmetic: the nu^(6/5) decay, the ordering of mild against violent scattering cells, and the full channelised convolution, matched by <!--fact:seti-pq1-->42,017,280<!--/fact--> Monte Carlo trials. |
| What was retracted | This audit's reading of the printed law as a squared arctangent, and the discrepancy built on top of it (up to x<!--fact:seti-pq2-->241<!--/fact--> against the channelised retention, <!--fact:seti-pq2b-->23.8<!--/fact--> dB, and retentions above unity). That formula came from a broken text extraction, not from the manuscript. |
| What really sets the cliff | Human interference: on the real <!--fact:seti-pq3-->askap_sb64345<!--/fact--> slice the radio-frequency background alone costs <!--fact:seti-pq3b-->12.72<!--/fact--> dB - more than every plasma penalty except the most violent cells. |
| Verdict | `ERRATUM-ISSUED: PHYSICS HOLDS, EXTRACTION RETRACTED`: the paper's physics survives its gates, this audit retracts its own two findings, and <!--fact:seti-pq4-->11<!--/fact--> independent gates bind every number here. |

## Three peak-retention conventions, one anchor
The paper quotes one number and this audit computed three. They do not contradict each other; they answer different questions, all at the paper's own anchor (broadening <!--fact:seti-pcw-->1<!--/fact--> Hz, channel <!--fact:seti-pcd-->10<!--/fact--> Hz, Lorentzian half-width at half-maximum equal to their sum, <!--fact:seti-pcg-->11<!--/fact--> Hz).

| Convention | Value | What it measures |
|---|---|---|
| printed law, continuous | <!--fact:seti-pc1-->6.35<!--/fact--> percent | the peak *density* ratio `<!--fact:seti-pc1f-->(2/π)·arctan(W0/Δν_sb)<!--/fact-->`, with no channel window in it at all |
| analytic channel convolution (`G2`) | <!--fact:seti-pc2-->9.80<!--/fact--> percent | the <!--fact:seti-pc2c-->1<!--/fact--> Hz top-hat channel response of the broadened line, normalised as a ratio against the *unbroadened* line's own peak, which is <!--fact:seti-pc2f-->0.59033<!--/fact--> |
| absolute peak-channel fraction (`G5`) | <!--fact:seti-pc3-->5.78<!--/fact--> percent | the share of total power landing in the brightest <!--fact:seti-pc3c-->1<!--/fact--> Hz channel when the line centre sits uniformly within plus or minus <!--fact:seti-pc3h-->0.5<!--/fact--> Hz of the channel centre |

The two channel numbers differ by exactly <!--fact:seti-pcr-->1.6940<!--/fact--> - the reciprocal of the <!--fact:seti-pcr2-->0.59033<!--/fact--> they normalise against - so the convolution convention always reads that much high against the absolute fraction. The printed law is neither: it is a density ratio, and <!--fact:seti-pcp-->6.35<!--/fact--> percent is what the paper is entitled to quote. A reviewer who compares them without saying which one is which will find a discrepancy that was never there.

## The anchor test, run against the printed law
Three independent numbers have to meet at the anchor: what the text quotes, what the printed formula returns, and what a channelised calculation returns. They do. The two retracted readings are listed so the erratum stays auditable - they are arithmetic on a formula the paper never printed.

| Quantity | Peak retention |
|---|---|
| Paper's worked anchor | <!--fact:seti-pa1-->6.0<!--/fact--> percent |
| Printed law, continuous density | <!--fact:seti-pa2-->6.35<!--/fact--> percent |
| Channelised Monte Carlo (`G5`, <!--fact:seti-pa3n-->2,000<!--/fact--> draws) | <!--fact:seti-pa3-->5.78<!--/fact--> percent |
| Analytic channel convolution (`G2`) | <!--fact:seti-pa4-->9.80<!--/fact--> percent |
| *Retracted:* squared arctangent, un-normalised | <!--fact:seti-pa5-->0.99<!--/fact--> percent |
| *Retracted:* squared arctangent, normalised | <!--fact:seti-pa6-->0.40<!--/fact--> percent |

The retracted readings miss the anchor by x<!--fact:seti-pa7-->6<!--/fact--> and x<!--fact:seti-pa8-->16<!--/fact-->, and above nu = <!--fact:seti-pxover-->2.33<!--/fact--> GHz the squared expression exceeds unity, peaking at <!--fact:seti-pa9-->2.34<!--/fact--> at nu = <!--fact:seti-pa10-->22.5<!--/fact--> GHz - retention larger than the whole peak. None of that describes the paper; it describes a missing glyph.

## What did survive
- The broadening law: predicted width falls from <!--fact:seti-d1-->28.09<!--/fact--> Hz at <!--fact:seti-d2-->0.1<!--/fact--> GHz to <!--fact:seti-d3-->0.042<!--/fact--> Hz at <!--fact:seti-d4-->22.5<!--/fact--> GHz, exactly the nu^<!--fact:seti-d5-->(6/5)<!--/fact--> decay.
- The absolute peak-channel fraction: Monte Carlo (<!--fact:seti-g5mc-->0.0578<!--/fact-->) against an independent analytic evaluation (<!--fact:seti-g5an-->0.0578<!--/fact-->), relative error <!--fact:seti-g5rel-->0.00072<!--/fact--> - and the pair sits at <!--fact:seti-g5ov-->91.1<!--/fact--> percent of the value the printed law returns.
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
The physics and the detector model are real, and they pass; two of this audit's own findings are retracted, and `ERRATUM-ISSUED: PHYSICS HOLDS, EXTRACTION RETRACTED` records that. It rests on <!--fact:seti-t14-->11<!--/fact--> independent gates, <!--fact:seti-t15-->42,017,280<!--/fact--> trials, <!--fact:seti-t16-->63<!--/fact--> pinned receipt entries re-verified per run. Gate-by-gate detail: [engineering track](../engineering/seti-plasma.html); method and vendor layout: [audit surface](../engineering/six-pilots-audit.html). The same paper's open-data follow-up audit, three claims re-tested on public archives: [plain English](seti-exoipm-opendata.html) / [engineering](../engineering/seti-exoipm-opendata.html).
