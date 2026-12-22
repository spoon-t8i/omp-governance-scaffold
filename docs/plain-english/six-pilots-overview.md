---
title: "Pilot Overview: Seven Times We Let The Data Say No"
description: "Plain-English summary of seven audited pilots: two survey detectors with honest nulls, one archival audit, two refutations, one printed law that failed its own anchor."
---

# Pilot overview: seven times we let the data say no

| Question | Answer |
|---|---|
| What is this? | Seven small experiments ("pilots") that each test one claim about astronomy data or about our own measuring tools. |
| What did we find? | Zero new discoveries - and that is the point. Three detectors proved they work and still found nothing real; two claims about signal-recovery tricks were refuted outright, and a published formula failed its own worked number. |
| Why should I care? | A number you cannot trace is a number you should not trust. Every figure here comes from machine-written receipts the audit gate re-checks on every commit. |

## The common recipe
1. **Build the detector.** Write the pipeline that would flag a real signal.
2. **Prove the radar works.** Inject fake signals of known strength and show the pipeline finds them at the claimed rate.
3. **Build a noise floor.** Generate tens of thousands of "shuffle-the-real-data" replicas (surrogates) and measure how big a wobble pure noise produces.
4. **Run on real data, apply every veto.** Anything that clears both the noise floor and the physical screens counts.
5. **Report the truth table**, including the zeros.

## The seven questions
- [Euclid DR1 strong lenses](euclid-dr1.html): `HONEST NULL` - claims 0.- [SPHEREx DR1 interstellar ice](spherex-dr1.html): `HONEST NULL` - claims 0.- [VG2 Uranus partial-release audit](vg2-uranus-pra.html): `HONEST NULL` - claims 0.- [LoTSS DR3 low-frequency survey](lotss-dr3-low.html): `HONEST NULL` - claims 0.- [SEAM-01 stat-seam refutation](seam-01.html): `SEAM-FALSIFIED` - claims 0.- [SEAM-02 RFI-clip sidechannel](seam-02.html): `SIDECHANNEL-FALSIFIED` - claims 0.- [SETI Exo-IPM plasma broadening](seti-plasma.html): `ERRATUM-ISSUED: PHYSICS HOLDS, EXTRACTION RETRACTED` - claims 0.
A plain-word tour of each is one click away; the [engineering track](../engineering/six-pilots-audit.html) has the receipt paths.
