# Thirty Circular-Polarization Leads Near 120 Light Years: What the Evidence Says, and What It Refuses to Say

*Plain-English track. Sibling engineering track:*
[askap-stokesv-a1-preflight](../engineering/askap-stokesv-a1-preflight.html) &middot; [Home](../index.html).

This is a **PREFLIGHT** report: a census of evidence collected before any decision engine was
allowed to speak. Its status is **PREFLIGHT COMPLETE &mdash; ENGINE ON HOLD**, and every one of the
30 leads listed here carries the label `LEAD_NOT_VERDICT`. Nothing on this page says
a pulsar, a planet, or a beacon was found. It says what the frozen records can and cannot
support, and it names the questions a future engine must pass before it is trusted.

Every numeral below was rendered by a generator from six frozen, vendored receipt files; the
site gate re-generates this page and re-checks every numeral against those bytes, so a
hand-edited number fails the build. See the companion leakage audit
[askap-120ly-earth-feasibility](../engineering/askap-120ly-earth-feasibility.html) for what
Earth-like leakage would (not) look like inside the same volume.

## What was examined

The survey catalogued radio sources whose light twists in a circle. Nature twists light mainly
two ways: rotating neutron stars (pulsars) and flaring stars. Earlier governance modules kept
27 candidates that look pulsar-like in their spectrum
(the jargon label is `STEEP-PULSAR-LIKE`) and 3 that could
equally be stellar, for a total of 30 rows. Those rows describe 26
distinct objects: 8 rows are repeat sightings of 4 objects the
catalog lists two or three times, and the census surfaces that instead of averaging it away.

## What the cross-checks showed

**Stars nearby.** 24 of 30 leads have a Gaia DR4 star within
2 arcseconds; 6 sit in the nearby-not-associated ring, close enough
that a chance alignment is plausible, not far enough to call anything a match. Chance is not
rhetoric here: a frozen null model dropped 1000 random ASKAP-grade positions
into each lead's own patch of sky and asked how often a fake position lands within 2 arcseconds
of a catalogued star. The median answer is 16.15 percent, and at the crowdest lead
it reaches 43.8 percent (mean 17.42, minimum 0). A
nearby star therefore flatters the star hypothesis: 21 leads sit in
`CHANCE_PLAUSIBLE` territory, while 9 would be surprising if
alignment were pure luck.

**When the star catalog itself is shaky.** Gaia measures positions by watching stars move, and
some solutions are known to wander. The ruwe quality statistic flags a wobbly fit above 1.4, and
3 of the 30 leads carry exactly such a flag &mdash; ruwe
10.45, 7.53 and 1.80. A two-arcsecond circle is noise at that level, so a star that crosses it
can be neither exonerated nor convicted. ruwe is reported as a diagnostic and the contract
explicitly bans letting it decide anything (see the `ruwe_diagnostic_not_verdict` arm in the
engineering track).

**When a telescope simply did not look.** Of the optical follow-up: 
21 of 30 leads have no ZTF sky coverage at all
(empty search cone), 7 were genuinely observed and *not* seen,
and 2 matched something. The TESS, X-ray and TIC checks returned
`UNKNOWN_COVERAGE` for all 30 leads &mdash; not because the sky is quiet but because
four of the six frozen query services were unreachable during the evidence window (VizieR 404,
MAST 500, eROSITA a name-lookup failure, HEASARC 404). Keeping `UNKNOWN_COVERAGE` apart from
`NOT_DETECTED` is the whole point: silence from an offline archive is not evidence of absence.

## The leakage number, stated carefully

The companion audit calibrates what human-style radio leakage would look like from these
distances. In this evidence set all 30 leads are `LEAKAGE_UNCALIBRATED`: their
receiver band and configuration were never receipted, so the companion audit's textbook
circular-polarization leakage fraction is an **exploratory reference only** &mdash; a scale to
reason with, never a measured property of any lead, and never a threshold for a detection
claim (`LEAKAGE-FLOOR-OVERCLAIM` is a named sabotage mutant).

## What the audit refuses to say

The frozen rulebook &mdash; written before these results existed &mdash; defines
8 gates `G01`&ndash;`G08` a decision engine must pass, and
4 sabotage mutants that must be caught before any engine ships. None of
those gates has an implemented oracle yet: by the document's own stop condition the engine
stays dark and every lead stays `LEAD_NOT_VERDICT`. No page in this publication asserts a pulsar, an
alien transmitter, or a confirmed false alarm; the spectral classes are evidence labels, not
conclusions.

## What happens next

Re-query the dead services against the same frozen requests; re-run the positional plane only
if the frozen SQL changes nothing; build the eight gate oracles; run the mutants; and only then
let a verdict layer speak. The engineering track carries the full receipts, gate table and
failure vocabulary this page deliberately keeps in plain words.

*Status at publication: PREFLIGHT COMPLETE; ENGINE ON HOLD; 30/30 leads
labeled `LEAD_NOT_VERDICT`; zero verdict artifacts vendored.*

[&larr; Back to Home](../index.html)
