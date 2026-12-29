# What Earth's Own Radio Leakage Looks Like From 120 Light Years Away

*Plain-English track. Sibling engineering track:*
[askap-120ly-earth-feasibility](../engineering/askap-120ly-earth-feasibility.html) &middot; [Home](../index.html).

We asked a deliberately modest question: if a star 120 light years away (36.792 parsecs, so its
parallax is at least 27.180 milliarcseconds) were radiating exactly the way Earth does, could the
ASKAP continuum survey see it? The answer is a clean no, and the interesting part is how far no
it is. 120 light years is our chosen sample-volume boundary, not a universal horizon for
technology: it is the distance inside which the Gaia DR4 quality cut still leaves a usable star
sample (14,541 stars, 8,421 of them in the declinations ASKAP can reach), and every number below is a
statement about that volume.

![Left: continuum-diluted flux density on a logarithmic axis against distance in light years for every class and epoch whose subband lands inside the receiver band, thick lines for facility-population totals and thin lines for single transmitters, with the detection floor drawn as a heavy horizontal line and the remaining shortfall marked by a double arrow. Right: bars of how many decades below that floor each bracket sits, grouped by class and coloured by emitter-count bracket.](../assets/askap_120ly_feasibility/feasibility_flux_vs_floor.png)

## The leakage is far, far below the floor

ASKAP adds all the power in a 288 MHz channel into one continuum pixel, so a narrow transmitter
is diluted by the whole channel rather than by its own width. After that dilution the brightest
Earth-like aggregate we can construct &mdash; the 2025 cellular networks population, 7,000,000 facilities at
20 MHz and duty cycle 1 &mdash; reaches 4.32e-04 milliJanskys at 2.44 decades
below the 1.2 milliJansky floor at 10 light years. That is 0.036 percent of the floor.
Across all 45 population rows the shortfall runs from 2.44 to 11.73 decades, and no
row comes anywhere near detectable.

| distance (ly) | brightest single transmitter (mJy) | brightest population total (mJy) | decades below floor | population multiple needed | EIRP for a 288 MHz signal (W) | EIRP for 20 MHz at duty 0.15 (W) |
|---|---|---|---|---|---|---|
| 10 | 2.28e-08 | 4.32e-03 | 2.44 | 277 | 3.89e+14 | 2.59e+15 |
| 65 | 5.39e-10 | 1.02e-04 | 4.07 | 11,730 | 1.64e+16 | 1.09e+17 |
| 120 | 1.58e-10 | 3.00e-05 | 4.60 | 39,982 | 5.60e+16 | 3.73e+17 |

Put plainly: to look like a 1.2 milliJansky source at 120 light years, a civilisation needs
5.60e+16 watts spread over a 288 MHz channel with the transmitter on continuously, or 3.73e+17 watts
for a 20 MHz channel used 0.15 of the time. Earth's entire radio leakage is a small fraction
of the smaller of those two numbers.

## Which of Earth's emissions would even be in the right place

The receiver covers 744-1032 MHz. Most of what Earth radiates has always been elsewhere in the spectrum,
and that changes with era.

| era | classes inside the band | which |
|---|---|---|
| 1950 | 0 | none |
| 2000 | 3 | cellular networks, broadcast TV/FM, aviation military radar |
| 2025 | 2 | cellular networks, aviation military radar |

A zero in the first row is two different physical statements, not one: in 1950 2 of the
5 classes had no transmitters at all yet (cellular networks, deep space network), while 3 were radiating plenty, just
outside 744-1032 MHz (broadcast TV/FM, aviation military radar, planetary radar). That is why the gate is epoch-scoped: a class earns a frequency band only
in the decades when the hardware existed.

Two classes are never in band in any era: deep space network and planetary radar. And one era's most promising candidate fails a
subtler test: aviation military radar in 1950 has an emission envelope that straddles the band without any
single epoch-active subband landing inside it, so we score it as a hull straddle rather than
quietly rounding it up to a detection opportunity.

![Left panel: grid of emitter class against era, each cell labelled in band, out of band, hull straddle or silent, with the number of subbands inside the receiver band written in the cell. Right panel: required isotropic-equivalent radiated power against distance on logarithmic axes for a wide duty-cycle-one signal and a narrow duty-cycled signal, both reaching the detection floor after channel dilution.](../assets/askap_120ly_feasibility/feasibility_epoch_band_matrix.png)

| emitter class | 1950, 2000, 2025 | 2025 verdict at 10 ly (nominal bracket) |
|---|---|---|
| cellular networks | out of band | in band (1 subband) | in band (3 subbands) | UNCONSTRAINED_BELOW_THRESHOLD |
| broadcast TV/FM | out of band | in band (1 subband) | out of band | OUT_OF_BAND |
| aviation military radar | hull straddle | in band (2 subbands) | in band (2 subbands) | UNCONSTRAINED_BELOW_THRESHOLD |
| deep space network | silent | silent | silent | OUT_OF_BAND |
| planetary radar | out of band | out of band | out of band | OUT_OF_BAND |

## Why we stopped instead of looking

There is a second reason to stop, and it is a statement about the data rather than about physics.
A cross-match that finds nothing at these flux levels cannot be read as a limit: a null ASKAP
continuum cross-match says nothing about leakage that is 2.44 to 11.73 decades below the
1.2 milliJy floor, so every one of the 63 rows that could in principle have been seen is labelled
`UNCONSTRAINED_BELOW_THRESHOLD`. Claiming a population constraint from that null would be a category error, so the audit
decision is `STOP_PUBLISH_LIMITS` with 0 detectable rows and no Track C follow-up.

## What this does and does not rule out

- It does not say Earth is undetectable; it says Earth-equivalent leakage is undetectable by an
 ASKAP-class continuum survey inside 120 light years, by 2.44 to 11.73 decades.
- It does not rule out narrower, brighter or intentional signals: the floor is a sensitivity floor,
  not a physics wall, and a transmitter concentrating its power in a narrow channel wins.
- It does not use epochs the survey cannot supply: the per-row epoch column is available for one
  polarisation product only, so a cadence claim about leakage variation over time is out of scope
  here.
- It is a calibrated negative: STOP_PUBLISH_LIMITS, published as limits, no Track C.
