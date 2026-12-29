# The Multi-band Radio Sky: Re-measuring Polarization Across Three ASKAP Surveys

*Plain-English track. Sibling engineering track:*
[askap-multiband-stokesv-audit](../engineering/askap-multiband-stokesv-audit.html) · [Home](../index.html).

We took 221 radio sources first catalogued in the low-frequency ASKAP Stokes-V survey and
looked each one up in the two higher-frequency RACS catalogues, then measured how strongly
each source is circularly polarized relative to its total brightness, and how its brightness
changes with frequency. Every number on this page is computed from the archived receipts of
that work; none of it is typed by hand.

![Top left: horizontal bars of low-band source counts by RACS band-overlap mask. Bottom left: histogram of angular match offsets to RACS-mid and RACS-high counterparts on a logarithmic count axis, with the locked match radius marked. Right: horizontal bars of the strongest Tier-1 candidates ordered by polarization SNR, coloured by spectral class, each annotated with its spectral index.](../assets/racs_multiband/multiband_coverage_and_top_candidates.png)

## What was re-observed

The low catalogue covers 887.5 MHz. The mid survey (1367.5 MHz) and high survey
(1655.5 MHz) catalogues were queried read-only and matched back to the low-band
positions: 221 sources were checked, and after matching within 30 arcsec,
155 sources appear in all three bands, 16 in low plus mid, 5 in low
plus high, and 45 are only seen at low frequency.

## What we found

Most sources dim toward higher frequency, the classic synchrotron signature, with a typical
spectral slope of -1.374. 82 sources are steep-spectrum, 37 moderate,
57 flat or inverted, and 45 have no high-frequency counterpart to measure
against. Of the 221 sources, 30 stand out as genuine polarization candidates
(27 steep-spectrum, pulsar-like; 3 flat-spectrum, star-like), 107 sit in a
second tier of moderate evidence, and 84 were vetted out as artifacts or leakage.
The strongest single candidate, RACS_0739-37_2812, is polarized at 0.041 of its total brightness at
a confidence of 15.9 sigma.

![Left: scatter of the three-band spectral index against fractional circular polarization on a logarithmic axis, points coloured by M4 vetting tier, with the spectral-class boundaries and the leakage floor drawn as dashed lines. Right: stacked bars of M4 vetting tiers within each M3 spectral class.](../assets/racs_multiband/multiband_spectral_and_vetting.png)

## The traps we checked before believing any of it

- RACS-mid and RACS-high are Stokes I only: the Stokes V tables are UNAVAILABLE on CASDA TAP, and the 1655.5 MHz band is EPOCH-UNAVAILABLE on all 221/221 target rows.
- The 0.6167 median fraction of circular polarization on low-only rows is a faint-source noise-ratio artifact: 44 of 45 such rows were vetted out and 0 was promoted to the candidate tier.
- Rank 11 clears the leakage floor but is a faint-source ratio case; 5 of the 30 first-tier rows disagree with the frozen low-band morphology priors, so those priors corroborate but never promote; the 107-row second tier is an evidence ledger, not a detection claim.

## Where everything lives

The engineering report carries the full ledgers, thresholds, gate verdicts and the
[askap-multiband-stokesv-audit](../engineering/askap-multiband-stokesv-audit.html) companion; both figures on this page are
deterministic renderings pinned to SHA-64 digests listed there.
