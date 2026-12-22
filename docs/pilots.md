---
layout: default
title: "Seven Pilot Gallery: What Auditing a Claim Looks Like"
---

![Seven-pilot scorecard](assets/pilots/fig_00_six_pilot_scorecard.png)
Seven pilots, one method. Every number below is copied out of the machinery's own receipts - the same JSON files the gate re-verifies - not retyped from memory. Each pilot answers one sharp question with a verdict that could have gone either way.
## The scorecard

| Pilot | Verdict | Claims | Bytes moved | Harness |
|---|---|---|---|---|
| [Euclid DR1 strong lenses](plain-english/euclid-dr1.html) | `HONEST NULL` | <!--fact:euclid-claims-->0<!--/fact--> | <!--fact:euclid-bytes-->16,126,609<!--/fact--> B | n/a |
| [SPHEREx DR1 interstellar ice](plain-english/spherex-dr1.html) | `HONEST NULL` | <!--fact:spherex-claims-->0<!--/fact--> | <!--fact:spherex-bytes-->430,079,564<!--/fact--> B | n/a |
| [VG2 Uranus partial-release audit](plain-english/vg2-uranus-pra.html) | `HONEST NULL` | <!--fact:vg2-claims-->0<!--/fact--> | <!--fact:vg2-bytes-->87,067,996<!--/fact--> B | <!--fact:vg2-checks-->8<!--/fact--> |
| [LoTSS DR3 low-frequency survey](plain-english/lotss-dr3-low.html) | `HONEST NULL` | <!--fact:lotss-claims-->0<!--/fact--> | <!--fact:lotss-bytes-->324,500,000<!--/fact--> B | <!--fact:lotss-checks-->7<!--/fact--> |
| [SEAM-01 stat-seam refutation](plain-english/seam-01.html) | `SEAM-FALSIFIED` | <!--fact:seam01-claims-->0<!--/fact--> | <!--fact:seam01-bytes-->0<!--/fact--> B | <!--fact:seam01-checks-->4<!--/fact--> |
| [SEAM-02 RFI-clip sidechannel](plain-english/seam-02.html) | `SIDECHANNEL-FALSIFIED` | <!--fact:seam02-claims-->0<!--/fact--> | <!--fact:seam02-bytes-->0<!--/fact--> B | <!--fact:seam02-checks-->9<!--/fact--> |
| [SETI Exo-IPM plasma broadening](plain-english/seti-plasma.html) | `ERRATUM-ISSUED: PHYSICS HOLDS, EXTRACTION RETRACTED` | <!--fact:seti-claims-->0<!--/fact--> | <!--fact:seti-bytes-->218,446,012<!--/fact--> B | <!--fact:seti-checks-->11<!--/fact--> |

## What the verdicts mean
- `ERRATUM-ISSUED: PHYSICS HOLDS, EXTRACTION RETRACTED` - the audit retracted its own PDF text-extraction findings, while the audited paper's physical claims and Monte-Carlo results survived - no paper-internal contradiction stands- `HONEST NULL` - the detector demonstrably works on injected signals, and nothing real crossed the bar - so the honest answer is zero- `SEAM-FALSIFIED` - a claimed capability was tested head-to-head and failed inside the tested envelope, so the claim is refuted- `SIDECHANNEL-FALSIFIED` - the mechanism itself leaks the information it was supposed to destroy - the design fails for a reason its proponents did not model
## Two ways in
- **Plain-English track** (`plain-english/`): what was tested, what was found, why the number is trustworthy - no jargon.
- **Engineering track** (`engineering/`): provenance, method, every gate, and the receipt paths to re-check by hand.
## The two pilots with their own long-form pages
- [Euclid DR1 strong-lens pilot](euclid-lenses.html) - 45 sightline benchmarks, gate 21.609, 0 new lenses.- [SPHEREx DR1 interstellar-ice pilot](spherex-ice.html) - 616 sightlines, H2O gate 1.78, 0 ice claims.