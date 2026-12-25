# How Fast Is the Milky Way Spinning? A 21 cm Radio Audit
*Plain-English track (12th-grade level). Sibling technical track:
[`docs/engineering/milkyway-21cm-rotation-curve.md`](../engineering/milkyway-21cm-rotation-curve.html) ·
[Home](../index.html).*

## The question
Galaxies spin. Stars and gas orbit the galactic centre, and how fast they move at each distance -
the **rotation curve** - tells you how much matter (visible plus invisible) pulls on them. For the
Milky Way we live *inside* the disc, so we cannot simply watch stars go around. This audit measures
the curve from public radio data and checks it against a published reference curve, with sabotage
tests proving the measurement could have failed.

## What we measured with
Cold hydrogen gas (H I) fills the galactic disc and glows at a radio wavelength of 21 cm - a
fingerprints of atomic hydrogen you cannot hide. We used the Leiden-Argentina-Bonn (**LAB**) HI sky
survey: a cube of sky position vs radio velocity. Because the Sun orbits the Galactic centre, gas on
the near side of our orbit isapproaching (its light shifted blue) and gas on the far side receding
(redshifted). This is the **LSR** correction: we measure velocities after removing the Sun's own
220 km/s ride around the centre.

The **tangent-point method** then turns a line of sight into a distance. Look near the Galactic
centre and every orbit crosses your sight line; the fastest-moving gas you see is on the orbit that
just grazes (*is tangent to*) the circle centred on the Galactic centre that passes through the Sun.
Its speed pins the rotation speed at that orbit's radius. Inner limit: this trick only works out to
about 8.2 kpc from the centre (about 26,732 light-years), so we report the audit's
transparency note - the outer Galaxy simply is not reachable this way.

From 156 clean tangent-point measurements we filled 14/14 distance bins between
1.0 and 8.2 kpc. Data provenance is pinned: 297.2 MiB of public survey files, each with its
download receipt and a cryptographic fingerprint (SHA-256), re-verified byte-for-byte by this site's
gate.

## What we found: the curve rises, then refuses to fall
- Rotation speed climbs from **79.4 km/s** at the innermost measured orbit to
  **241.0 km/s** near the outer edge of our reach.
- If most of the Galaxy's gravity came from the stars and gas we can see, speed should **fall** like
  planets do - a **Keplerian falloff** (roughly speed ~ 1/sqrt(radius)). Calibrated honestly on our
  own inner-band measurement (2.75 kpc), that prediction says
  83.8 km/s at 7.5 kpc. We measure 239.8 km/s - about
  **156 km/s too fast**, a 53-sigma miss.
- Fitting the whole profile as a power law gives a slope of +0.45 (perfectly flat = 0;
  Keplerian = -0.5). Gravity from visible matter alone is decisively rejected. Something unseen -
  the dark matter halo - keeps the outer disc racing.

![The measured rotation curve (orange) vs the Keplerian prediction (dashed) and the published Sofue curve (grey)](../assets/pilots/fig2_rotation_curve.png)

## Cross-check against the published map
We pinned a published Milky Way rotation curve (Sofue 2019, `LogRC_data.dat`: 68 points,
downloaded with an HTTP-200 receipt and SHA-256 fingerprint e22750bf8680b1dd...) and compared, bin by bin:

- **Shape agrees:** the two curves rise together with correlation r = 0.83. We only
  require r >= 0.80 - an honest floor, because the published curve's innermost points ride on a
  different tracer (molecular CO gas), and demanding r >= 0.90 would just reward copying their shape.
- **The offset is explained, not hidden:** our curve sits about 36 km/s
  above theirs in the outer band. Almost exactly 18 km/s of that is just our
  chosen Galactic constants (8.2 kpc and 220 km/s vs their 8.0 kpc and
  202 km/s - like using a different metre stick). The residual
  ~15-18 km/s is the known
  **HI dispersion** effect: wispy atomic gas drifts a little faster than the dense molecular clouds
  the reference used. Two independent measurements, one Galaxy.

## How we tried to cheat ourselves (and failed)
A measurement you cannot break is a measurement you cannot trust. Six deliberate sabotage ("mutant")
experiments each had to be caught by the automated gates - all six were:

| Sabotage | What it fakes | Caught because |
|---|---|---|
| M1 | tampered file fingerprint | fingerprints stop matching |
| M2 | zeroed velocity axis | no gas moves; coverage collapses |
| M3 | flipped / shifted velocity axis | an inverted axis **still looks like a rising curve** unless you check that gas near the Galactic centre approaches and gas toward the anti-centre recedes - those anchors catch it (5/17 checks fail); a shift fails 8/17 |
| M4 | shuffled longitudes | **all 14 bins still fill!** Filling bins is not proof - the orderly terminal-velocity locus collapses and is caught |
| M5 | blanked figure / 1-character fingerprint change | pixel-variance and fingerprint checks fire separately |
| M6 | reference curve quietly +100 km/s | the agreement statistic (r) is shift-proof, but the *offsets* explode: -93.2 km/s window median - caught |

![Six-panel ablation: clean data vs each sabotage](../assets/pilots/fig3_physics_ablation_mutants.png)

The velocity-axis lesson (M3) is the deep one: a curve that "looks right" is worthless without
direction anchors - the l = 0 deg / l = 180 deg asymmetry (approaching vs receding) is what ties the
picture to reality. Likewise the M4 lesson: every distance bin filling up proves only that data
exist, not that they cohere.

![Radio brightness vs velocity: the terminal envelope we measure from](../assets/pilots/fig1_lv_diagram.png)

## The honest limits
- Tangent-point geometry only reaches 8.2 kpc from the Galactic centre; nothing beyond that is
  claimed.
- Velocities come in 10 km/s channels, so each point carries ~2.9 km/s of quantisation plus edge
  scatter.
- Quadrant check: gas at the same radius on the two sides of the sky must agree - the worst
  discrepancy across our bands is under 20 km/s, reassuring but not zero.

## Where the numbers live
Every figure and fact on this page is re-derived from pinned receipts by this site's gate on every
run: source commit `615c58e` of a **local-only audit repository** (no GitHub URL
exists - the audit repo has no remote), fingerprint `5e7262dbfed86c29` of the physics
receipt. The technical track carries the full tables, sigma counts and mutant ledgers.
