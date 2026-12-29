# Could We Hear a Nearby Civilization's Radar? A Narrowband Answer at 120 Light Years

*Plain-English track. Sibling engineering track:*
[bl-narrowband-120ly-feasibility](../engineering/bl-narrowband-120ly-feasibility.html) &middot; [Home](../index.html).

Two questions, answered with machine-emitted receipts and zero hand-typed numerals. First: if
a transmitter near us broadcasts an extremely narrow carrier instead of broad leakage, does
that change what our telescopes can see? Second: when a moving transmitter's signal slides
across the receiving band during an observation, does correcting that slide rescue detections a
blind search missed?

The headline is a double no with one instructive exception. Under the wideband-envelope regime
&mdash; power spread across a 2.79 Hz channel, 300 s
integration, signal-to-noise 10 &mdash; not one of the
45 receiver-and-distance cells flips to detectable at any distance: the
best drift-adjusted margin anywhere is 5.76e-06, orders of
magnitude below the detection line. The exception is the narrowband coherent-carrier regime: a
deep-space network or planetary-radar transmitter at 10 light years, if we happen to
be on the receiving end of its beam, would show up &mdash; 2
cells land above the instrument's own threshold and
4 more are detectable if illuminated. At
65 and 120 light years, nothing flips in either regime.

|---|---|---|---|---|---|
| distance (ly) | regime A flips | regime B above-threshold flips | regime B detectable-if-illuminated flips | bounded-dedopplerer flips | ideal drift-compensation flips |
|---|---|---|---|---|---|
| 10 | 0 | 0 | 4 | 0 | 0 |
| 65 | 0 | 2 | 0 | 0 | 4 |
| 120 | 0 | 0 | 0 | 0 | 0 |

## Distance dilutes flux; drift does not care about distance

Distance attenuates flux by the inverse-square law: the same transmitter is
42.2&times; fainter at 65 light years and 144&times;
fainter at 120 light years than at 10. Drift obeys a different law. The
rate at which relative motion slides the carrier across the band is set by the geometry of the
motion and the observing frequency, not by how far away the transmitter is: the largest
physically populated slide rate anywhere in the grid is 1.07 Hz/s and it
is distance-invariant &mdash; the same ceiling at every bracket. So drift hiding a signal is,
in principle, recoverable by processing at *any* distance; flux diluted by distance is not
recoverable by any processing.

We tested that explicitly: bounded de-dopplerering (searching only the drift band the physics
allows) rescues 0 cell-flips at 65 light years across
both 60 s and 300 s integrations, while an oracle that knows the exact slide rate
(ideal drift compensation) rescues 4. At 120 light years
both rescue counts are 0 and 0: the
flux, not the drift, is what died. No cell in the whole 240-cell recovery
grid is reported as an observed detection anywhere on these pages; every positive statement is
conditional on illumination, and nothing here is a horizon for technology &mdash; it is a
statement about these receivers, these distances and these transmitter classes.

![Narrowband margins: wideband envelope versus coherent carrier, per receiver and distance, with the recovered flips labelled on the carrier panel](../assets/nb_120ly/nb_narrowband_vs_continuum_flips.png)

![Drift-mode recovery: cells flipping to detectable per distance and integration time for bounded and ideal drift processing against the uncorrected baseline, beside the per-band radiometer floors at the two integration times](../assets/nb_120ly/nb_drift_recovery_matrix.png)

## How we know we did not fool ourselves

Two physics bugs were caught by the gates themselves and are part of the published ledger.
A unit mix-up once made the receiver noise floors absurd (a sensitivity blow-up of roughly two
to three orders of magnitude); it is pinned as the `SEFD-PHYSICS-BLOWUP` mutant, caught by the
feasibility gate (`nb1g_verdict.json`). A second bug let carriers with exactly zero slide rate
sculpt detection maps into artificial scalloped patterns; it is pinned as the
`NU_DOT-ZERO-SCALLOP` mutant, caught by the drift gate (`nb2g_verdict.json`). Every numeral on
this page is emitted by a generator that reads those pinned receipts &mdash; re-running the
generator byte-reproduces this page, and the publication gate re-derives every count from the
receipts and refuses to pass if any numeral on the page disagrees.

*Verdicts: plain answers above; the full model, grid, and ledger are on the*
[*engineering track*](../engineering/bl-narrowband-120ly-feasibility.html)*.*
