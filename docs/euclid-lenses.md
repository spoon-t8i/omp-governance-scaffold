---
layout: default
title: Euclid DR1 Strong Lens Pilot
---

# Euclid DR1 strong-lens pilot: a benchmarked detector, and an honest zero

| Question | Answer |
|---|---|
| New strong lenses claimed | <!--fact:leg2-candidates-->0<!--/fact--> (honest null) |
| New sky fields searched | <!--fact:leg2-analyzed-->44<!--/fact--> of <!--fact:leg2-targets-->45<!--/fact--> selected (<!--fact:leg2-errors-->1<!--/fact--> could not be fetched) |
| Arc score a candidate must beat | <!--fact:gate-->21.609<!--/fact--> (lensing SNR) |
| Detector benchmark on known lenses | exact one-sided p = <!--fact:mw-p-->0.03151<!--/fact--> |
| Planted fake arcs recovered | <!--fact:inj-m24-clears-->7/9<!--/fact--> found at the brightest level; <!--fact:inj-loc-pct-->100%<!--/fact--> of all detections placed within <!--fact:inj-loc-px-->±2 px (±0.2")<!--/fact--> |
| Download budget used | <!--fact:budget-spent-->16,126,609<!--/fact--> of <!--fact:budget-cap-->500,000,000<!--/fact--> bytes (<!--fact:budget-pct-->3.2%<!--/fact-->) |
| Pilot closed | <!--fact:date-pilot-->2026-12-19<!--/fact--> |

## Part I — what this pilot did, in plain language

### What it looked for
When a foreground galaxy pulls on the light of a galaxy behind it, the background
galaxy can be stretched into a glowing arc — a *strong gravitational lens*.
This pilot searched Euclid DR1 images around sky targets that the ECLIPSE
catalogue of Euclid DR1 strong lenses does **not** already list as lenses:
every analysed target sits more than <!--fact:match-radius-->5.0<!--/fact--> arcsec from any
catalogued lens, so a positive would have been genuinely new sky.

### Why it was tested on known lenses first
A detector is only trustworthy on unknown sky if it first separates objects
whose answer we already know. Two published groups from the ECLIPSE catalogue
(Zenodo record <!--fact:zenodo-->19654904<!--/fact-->) were scored: <!--fact:grade-a-n-->10<!--/fact--> Grade A
(confident lenses) and <!--fact:grade-x-n-->10<!--/fact--> Grade X (rejected, probably not
lenses). The detector scored the two groups apart as *distributions* — median
Grade A <!--fact:median-a-->16.332<!--/fact--> vs Grade X <!--fact:median-x-->13.792<!--/fact-->, Mann-Whitney
U = <!--fact:mw-u-->75<!--/fact--> (rank fraction <!--fact:mw-frac-->0.75<!--/fact-->, exact one-sided
p = <!--fact:mw-p-->0.03151<!--/fact-->). The separation is real but partial: the best Grade A
object scores <!--fact:zmax-a-->24.193<!--/fact-->, above the best Grade X score
(<!--fact:zmax-x-->21.609<!--/fact-->), so one high score cannot certify a single object by
itself. That is why every survivor also faces an artefact screen.

![Grade A lens: raw Euclid VIS cutout, recovered foreground galaxy, and subtraction residual with the Einstein radius marked](assets/euclid_grade_a_lens.png)
*Figure 1. One field, three stages, for <!--fact:ga-tid-->EUCL-DR1-L000942<!--/fact-->: the raw VIS cutout;
the smooth elliptical model of its foreground galaxy; the residual after
subtraction with the recovered Einstein radius (<!--fact:ga-theta-->2.5<!--/fact-->″) as a dashed
circle and a <!--fact:psf-->0.16<!--/fact--> PSF scale note. Its arc score, <!--fact:zmax-a-->24.193<!--/fact-->, clears
the Grade-X floor <!--fact:floor-z-->21.609<!--/fact-->: a known lens, recovered from behind its own
glare.*

### Why fake arcs were planted
A search that finds nothing proves nothing unless it can find something it
deliberately hid. Synthetic arcs were injected into real image frames:
<!--fact:inj-trials-->27<!--/fact--> trials, arc radii <!--fact:inj-radii-->10/16/22<!--/fact--> px, lens radii
<!--fact:inj-thetas-->1.0/1.6/2.2<!--/fact-->", brightness <!--fact:inj-amps-->6/12/24<!--/fact-->× the background noise.
Every injected arc that cleared the detection gate was placed within
<!--fact:inj-loc-px-->±2 px (±0.2")<!--/fact--> of the truth (<!--fact:inj-loc-pct-->100%<!--/fact-->), and the hit rate
rose with brightness: <!--fact:inj-m6-clears-->2/9<!--/fact-->, <!--fact:inj-m12-clears-->6/9<!--/fact--> and
<!--fact:inj-m24-clears-->7/9<!--/fact--> of nine trials at the three levels
(verdict <!--fact:inj-verdict-->PASS<!--/fact-->). <!--fact:inj-misses-->2<!--/fact--> of the brightest
injections escaped on one noisy field (<!--fact:inj-miss-tid-->L2-07 at radius 16; L2-07 at radius 22<!--/fact-->) — disclosed,

### The one candidate that passed the first screen
On real data, exactly one object cleared the statistical gate: an arc score
of <!--fact:art-z-->22.519<!--/fact--> against the required <!--fact:gate-->21.609<!--/fact-->. Before believing
it, the fit was re-centred at different spots around the claimed lens.
Across <!--fact:art-centers-->5<!--/fact--> recentrings only <!--fact:art-clears-->1<!--/fact--> still
cleared the gate, and the fitted lens size wandered between
<!--fact:art-theta-min-->1.4<!--/fact-->" and <!--fact:art-theta-max-->2.2<!--/fact-->" depending on where the
centre was put — the signature of a chance alignment of light, not a lens.
It was killed as an artefact, with the receipt verdict:
*<!--fact:art-verdict-->gate exceedance is center-fit dependent; NOT reportable<!--/fact-->*. Surviving new lenses: <!--fact:leg2-candidates-->0<!--/fact-->.

![The single statistical gate clearer: raw cutout, arc residual, and the centre-jitter rescore that killed it](assets/euclid_artefact_candidate.png)
*Figure 2. The one field that cleared the <!--fact:gate-->21.609<!--/fact--> gate — and why it did
not survive. The residual shows a coherent arc at <!--fact:art-theta-min-->1.4<!--/fact-->″–
<!--fact:art-theta-max-->2.2<!--/fact-->″, but re-scoring the detector at the recorded jittered
centres (bars; solid line = the gate, dotted = the best jittered score) leaves
<!--fact:art-clears-->1<!--/fact--> of <!--fact:art-centers-->5<!--/fact--> clearings: the signal tracks the fit
window, not the sky.*

### Why finding nothing is still a result
The receipt states the outcome verbatim:
> <!--fact:leg2-verdict-->HONEST NULL: 0 Leg-2 candidates survive the combined gate and artifact screen<!--/fact-->

A negative from a detector that separates known lenses, recovers planted arcs
and kills its own best candidate is evidence the search was honest — that is
what the pilot was built to be able to say.

![A planted arc recovered on a quiet Leg 2 field, recovery rate by planted brightness, and every real Leg 2 field scored against the gate](assets/euclid_injection_and_scorecard.png)
*Figure 3. Top: the brightest recovered planted arc — amplitude
<!--fact:inj-show-amp-->12<!--/fact-->× noise planted at radius <!--fact:inj-show-r-->16<!--/fact--> px into field
<!--fact:inj-show-tid-->L2-38<!--/fact-->, re-scored at <!--fact:inj-show-rhat-->15<!--/fact--> px (dashed) with score
<!--fact:inj-show-z-->11.95<!--/fact-->, far above that quiet field’s own shuffle gate
<!--fact:inj-show-gate-->4.4<!--/fact-->. Bottom-left: localisation rate by planted amplitude;
bottom-right: all <!--fact:leg2-analyzed-->44<!--/fact--> real fields against the binding gate
<!--fact:gate-->21.609<!--/fact--> — the amber bar is the artefact of Figure 2; nothing else
clears.*

## Part II — engineering record

### Claim boundary
No new strong lens is claimed (<!--fact:leg2-candidates-->0<!--/fact--> candidates
survive the combined gate and centre-jitter artefact screen). The detector
shows distribution-level, not per-object, discrimination. Every numeral on
this page is bound to a receipt path in hidden fact spans;
`harness/docs_gate.sh` re-derives them from the sealed snapshot under
`harness/vendor/euclid_lenses_pilot/` and fails the gate on any drift.

### Budget and transfer ledger

| Item | Value |
|---|---|
| Budget cap | <!--fact:budget-cap-->500,000,000<!--/fact--> B |
| Gated bytes spent | <!--fact:budget-spent-->16,126,609<!--/fact--> B (<!--fact:budget-pct-->3.2%<!--/fact-->) |
| Completed transfers | <!--fact:transfers-->522<!--/fact--> of <!--fact:ledger-entries-->559<!--/fact--> ledger rows (<!--fact:err-count-->29<!--/fact--> recorded transfer errors) |
| Largest single file | <!--fact:max-file-->3,660,518<!--/fact--> B (per-file ceiling <!--fact:file-ceiling-->150,000,000<!--/fact--> B) |
| Hosts | <!--fact:hosts-list-->eas.euclid.esac.esa.int; irsa.ipac.caltech.edu; nasa-irsa-euclid-dr1.s3.amazonaws.com; soar.esac.esa.int; zenodo.org<!--/fact--> |
| Ungated probe | full-tile probe answered <!--fact:probe-answered-->1,864,972,768<!--/fact--> B with no Content-Length; not completed (<!--fact:probe-decision-->cap-breach-disclosed<!--/fact-->), <!--fact:probe-retained-->0<!--/fact--> B retained |
| Operator waiver (<!--fact:waiver-date-->2026-12-18<!--/fact-->) | exempts <!--fact:waiver-exempt-->1,864,972,768<!--/fact--> B: <!--fact:waiver-terms-->diagnostic ungated leak excluded from cap; all pilot data via gate<!--/fact--> |

### Detector <!--fact:detector-->v8<!--/fact-->

| Parameter | Value |
|---|---|
| Cutout | <!--fact:cutout-px-->100×100<!--/fact--> px at <!--fact:pixel-scale-->0.1<!--/fact-->"/px, PSF <!--fact:psf-->0.16<!--/fact-->" FWHM |
| Einstein-radius bank | <!--fact:theta-min-->0.6<!--/fact-->" – <!--fact:theta-max-->3.5<!--/fact-->" |
| Azimuthal annulus | <!--fact:annulus-bins-->72<!--/fact--> bins, R ∈ [<!--fact:r-min-->6<!--/fact-->, <!--fact:r-max-->35<!--/fact-->] px |
| Null distribution | <!--fact:shuffles-->200<!--/fact--> azimuthal-shuffle draws |
| Arc acceptance | T ≤ <!--fact:t-max-->1.0<!--/fact-->, symmetry ≤ <!--fact:sym-max-->0.5<!--/fact-->, coverage <!--fact:cov-min-->15<!--/fact-->° – <!--fact:cov-max-->140<!--/fact-->° |
| Artefact screen | <!--fact:screen-k-->3.0<!--/fact-->σ centre-jitter re-centring; smooth-noise unit QSM = <!--fact:smooth-noise-->0.307<!--/fact--> |
| Seed | <!--fact:seed-->20261218<!--/fact--> |

### Leg 1 — ECLIPSE Grade A vs Grade X benchmark

| Statistic | Value |
|---|---|
| Sample | <!--fact:leg1-n-->20<!--/fact--> objects: <!--fact:grade-a-n-->10<!--/fact--> Grade A + <!--fact:grade-x-n-->10<!--/fact--> Grade X |
| Median score | A <!--fact:median-a-->16.332<!--/fact--> / X <!--fact:median-x-->13.792<!--/fact--> |
| Mann-Whitney | U = <!--fact:mw-u-->75<!--/fact-->, rank fraction <!--fact:mw-frac-->0.75<!--/fact-->, exact one-sided p = <!--fact:mw-p-->0.03151<!--/fact--> |
| Gate floor (= Grade-X max) | <!--fact:floor-z-->21.609<!--/fact--> |
| Grade A scoring above the floor | <!--fact:recovery-a-->2<!--/fact--> of <!--fact:grade-a-n-->10<!--/fact--> |
| Tails overlap | max A <!--fact:zmax-a-->24.193<!--/fact--> > floor <!--fact:floor-z-->21.609<!--/fact--> = max X <!--fact:zmax-x-->21.609<!--/fact--> |

The floor is deliberately the Grade-X maximum: the gate is tuned to suppress
false positives, so only the strongest known lenses clear it — z is not a
one-to-one identifier, which is why Leg 2 adds an artefact screen.

### Positive control — synthetic arc injections
<!--fact:inj-trials-->27<!--/fact--> trials; per level of <!--fact:inj-amps-->6/12/24<!--/fact-->× noise:

| Amplitude (MAD) | Cleared gate | Localised among clears |
|---|---|---|
| <!--fact:inj-amp-6-->6<!--/fact--> | <!--fact:inj-m6-clears-->2/9<!--/fact--> | <!--fact:inj-m6-rate-->0.222<!--/fact--> |
| <!--fact:inj-amp-12-->12<!--/fact--> | <!--fact:inj-m12-clears-->6/9<!--/fact--> | <!--fact:inj-m12-rate-->0.667<!--/fact--> |
| <!--fact:inj-amp-24-->24<!--/fact--> | <!--fact:inj-m24-clears-->7/9<!--/fact--> | <!--fact:inj-m24-rate-->0.778<!--/fact--> |

All clears localised within <!--fact:inj-loc-px-->±2 px (±0.2")<!--/fact--> (<!--fact:inj-loc-pct-->100%<!--/fact-->);
misses at the brightest level: <!--fact:inj-misses-->2<!--/fact--> (<!--fact:inj-miss-tid-->L2-07 at radius 16; L2-07 at radius 22<!--/fact-->);
verdict <!--fact:inj-verdict-->PASS<!--/fact-->.

### Leg 2 — the uncatalogued search
<!--fact:leg2-targets-->45<!--/fact--> manifest targets, <!--fact:leg2-analyzed-->44<!--/fact--> analysed
(<!--fact:leg2-errors-->1<!--/fact--> persistent fetch errors), clean-frame fraction at
least <!--fact:f-clean-->1.0<!--/fact-->. No target lies within <!--fact:match-radius-->5.0<!--/fact-->" of an
ECLIPSE entry (<!--fact:leg2-nomatch-->0<!--/fact--> matches), so the searched sky is
uncatalogued by construction. The detection gate is
max(empirical shuffle tail <!--fact:p995-max-->4.868<!--/fact-->, Grade-X floor
<!--fact:floor-z-->21.609<!--/fact-->) = **<!--fact:gate-->21.609<!--/fact-->**. Surviving candidates:
<!--fact:leg2-candidates-->0<!--/fact-->. Verbatim receipt verdict:
> <!--fact:leg2-verdict-->HONEST NULL: 0 Leg-2 candidates survive the combined gate and artifact screen<!--/fact-->

### The load-bearing rejection: L2-15 centre-jitter screen
The sole stat-gate clearer scored above the gate only when the fit centre sat
at one particular spot. The five recentrings are stored verbatim in the
receipt (`artifact_L2-15.json#jitter`; R, T and cov per detector table above):

```text
dx  dy       z  R  theta_E      T  cov   sym
 0   0  22.519 14     1.4  0.268 40.0 0.213
 3   0  14.141 16     1.6  1.182 35.0   0.0
-3   0  16.296 20     2.0  0.201 40.0   0.0
 0   3  14.622 14     1.4  0.937 35.0   0.0
 0  -3  17.133 22     2.2  0.352 35.0   0.0
```

<!--fact:art-arc-accept-->4<!--/fact--> of <!--fact:art-centers-->5<!--/fact--> centres pass arc
acceptance, yet only <!--fact:art-clears-->1<!--/fact--> of <!--fact:art-centers-->5<!--/fact--> clears
the gate (lowest recentred score <!--fact:art-min-z-->14.141<!--/fact--> against <!--fact:gate-->21.609<!--/fact-->).
Receipt verdict: *<!--fact:art-verdict-->gate exceedance is center-fit dependent; NOT reportable<!--/fact-->*.

### Limitations
- The gate is pinned by the Grade-X floor (<!--fact:floor-z-->21.609<!--/fact-->) rather than
  the shuffle tail (<!--fact:p995-max-->4.868<!--/fact-->): high precision, reduced
  sensitivity — only <!--fact:recovery-a-->2<!--/fact--> of <!--fact:grade-a-n-->10<!--/fact--> known Grade
  A lenses score above it.
- Single <!--fact:cutout-px-->100×100<!--/fact--> px cutout per target; lenses larger than
  <!--fact:theta-max-->3.5<!--/fact-->" or fields with coverage below <!--fact:cov-min-->15<!--/fact-->° are
  outside the template bank.
- <!--fact:inj-misses-->2<!--/fact--> brightest-level injections escaped on one noisy field
  (<!--fact:inj-miss-tid-->L2-07 at radius 16; L2-07 at radius 22<!--/fact-->).
- <!--fact:leg2-errors-->1<!--/fact--> of <!--fact:leg2-targets-->45<!--/fact--> manifest targets were never
  analysed (persistent fetch errors).
- Distribution-level benchmark only: a single high score stays ambiguous
  (max Grade A <!--fact:zmax-a-->24.193<!--/fact--> vs floor <!--fact:floor-z-->21.609<!--/fact-->).

### Verification and provenance
Tallies parsed from logs vendored verbatim under
`harness/vendor/euclid_lenses_pilot/logs/`: preflight fetch gate
<!--fact:tally-gate-pass-->33<!--/fact--> pass / <!--fact:tally-gate-fail-->0<!--/fact--> fail; harness
<!--fact:harness-checks-->22<!--/fact--> checks; mutation controls <!--fact:mutants-pass-->5<!--/fact--> of
<!--fact:mutants-total-->5<!--/fact--> caught — strict NaN rejection, budget-cap breach,
fabricated injection recovery, sub-gate candidate promotion, plus the clean
control. Snapshot tree digest <!--fact:tree-digest-->3786eacacff0<!--/fact-->; sealed from the
<!--fact:run-id-->euclid-pilot-2026-12-18<!--/fact--> receipts with host paths redacted. All JSON parsed
strict (NaN and Infinity rejected).

### Figures
The three figures render by `--figures` from sealed pixel arrays under
`harness/vendor/euclid_lenses_pilot/arrays/`. `derivation.json` binds every
array to the cutout path, SHA-256 and receipt score it came from; the PNG
digests are pinned in `pin.json`, checksummed in `SHA256SUMS`, and re-checked
against the served files by `docs_gate.sh`.
