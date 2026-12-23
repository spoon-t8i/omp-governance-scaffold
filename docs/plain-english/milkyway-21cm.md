---
layout: default
title: "Weighing the Milky Way with a Radio Glow: the 21 cm Rotation Curve, in Plain English"
description: "How the 21-centimetre radio glow of cold hydrogen reveals how fast our Galaxy spins at every radius: three pinned public data products (297.2 MiB, 18 SHA-256 fingerprints), 132 tangent-point measurements, a flat 232.9 km/s plateau sitting 156.4 km/s above the Keplerian expectation, and four mutant tests that catch our own mistakes."
---

# Weighing the Milky Way with a Radio Glow

**Track:** <span class="pill">plain-English</span> &middot; [full engineering report](../engineering/milkyway-21cm.html) &middot; [Seven Pilot Gallery](../pilots.html) &middot; [home](../index.html)

We live inside a flat disc of stars roughly 20,000 light-years across, and it is spinning. That
is hard to appreciate from the inside: the disc is all we can see, edge-on, like trying to map a
crowd while standing in the middle of it. This page walks through how we measured the Galaxy's
speed at twelve different distances from its centre using nothing but a radio glow that cold
hydrogen gives off for free - and how we tried to break our own measurement, four separate ways.

## The atom that talks to us: the 21 cm hydrogen line

Most of the empty space between the stars is filled with cold, thin hydrogen gas - one proton,
one electron. Now and then the electron flips the direction of its spin, and when it does, the
atom releases a tiny packet of radio energy at a fixed frequency, **1420.40575177 MHz**, which
corresponds to a wavelength of about **21 centimetres**. This is the **21 cm hydrogen line**.

Two things make it a superb measuring stick:

* Radio waves at this wavelength sail straight through the dust that blocks visible light, so we
  can see gas on the far side of the Galaxy.
* The gas is so thin that radio passes straight through *it* too. A telescope pointing anywhere
  collects glow from the whole depth of the disc along that line of sight, not just its surface.

Every hydrogen cloud in the sky is therefore a speedometer we can read.

## Turning colour into speed: the Doppler shift

A **Doppler shift** is the change in a wave's pitch caused by motion: a siren drops in pitch once
it passes you and is moving away. Radio is the same. Gas orbiting toward us arrives slightly
*higher* in frequency; gas moving away arrives *lower*. Astronomers convert that shift into a
velocity (in practice relative to the average motion of nearby stars, so our own orbit is
subtracted), and then ask: along this line of sight, how much glow arrives at each velocity?

## 1. The Galaxy, front to back

![The whole sky as a radio camera sees it in the 21 centimetre line of hydrogen. The bright
crooked band is the disc of the Milky Way seen edge-on from inside it - the brightest
concentration of cold gas in the sky. Fainter patches above and below the band are clouds of gas
falling into the disc. Brighter means more radio glow, which means more hydrogen](../assets/pilots/fig1_milkyway_allsky_21cm.png)

That band is our address. Everything interesting for this measurement happens inside it, and
specifically in a thin slice of it (within 5 degrees of the midplane), because there the gas's
orbital motion lies almost exactly along our line of sight - which is what makes speeds measurable.

## 2. Slicing the wheel: the longitude-velocity heatmap

![One axis is direction along the galactic band (galactic longitude), the other is velocity, from
minus 210 to plus 210 kilometres per second. Bright yellow is lots of hydrogen glowing at that
speed in that direction. The result looks like a beard or a moustache: speeds rise steeply from
zero near the centre, reach a broad maximum, and fall back to zero on the far side. The red and
blue markers tracing the outer edge are the extreme-velocity boundary our code extracted: for
every direction, the fastest gas it would accept. The staircase of bumps sticking out beyond the
smooth edge are the spiral arms, each adding gas at a slightly different speed](../assets/pilots/fig2_galplane_lv_heatmap.png)

This picture is the **longitude-velocity (l-v) heatmap**: direction on one axis, speed on the
other, brightness = how much hydrogen. Everything we measure about the Galaxy's rotation comes
from the shape of its outer edge.

## 3. The tangent-point trick

Here is the clever bit. Look at a direction 30 degrees around the band from the galactic centre.
As you travel outward along that line of sight, the part of the orbit that runs *across* your
view keeps swinging more and more sideways - until you reach the point where the orbit is exactly
tangent to your sightline. That is the **tangent point**, and it is the closest part of its orbit
to us. Gas *beyond* it curves back toward the far side of the Galaxy and its line-of-sight speed
drops again.

The consequence: **the fastest gas in any direction is the gas at the tangent point**, and the
tangent point's distance from the galactic centre is simple trigonometry - radius = 8.2 kpc
&times; sin(longitude), using 8.2 kiloparsecs (about 26,800 light-years) as the Sun's own distance
from the centre. One direction, one radius, one speed. Do that for 132 directions - 66 on each
side - and you have a rotation curve.

## 4. What a spinning disc *should* do: Keplerian falloff

Planets far from the Sun move slowly; Mercury races. Once you are outside nearly all the mass,
speed falls off as one over the square root of distance - the **Keplerian falloff**. If the
Galaxy's mass were all packed inside the orbit you are watching (the planets-around-the-Sun
picture), a curve anchored at 138.4 km/s near the middle would have to drop to about 83.8 km/s at
7.5 kiloparsecs.

## 5. What we actually measured: the flat plateau

![Vertical axis is orbital speed, horizontal axis is distance from the galactic centre in
kiloparsecs. The thin curve diving toward the bottom right is the Keplerian expectation: gas far
out should slow to about 83.8 km/s. The points and shaded band are the measurement: instead of
dropping, the speed stays flat around 233 km/s all the way out to 8.2 kiloparsecs - and even rises
slightly, to 240.2 km/s between 7 and 8. Open circles are the 66 directions on one side of the
Galaxy, filled circles the 66 on the other, and the two sets lie on top of each other. The gap
between the flat measured curve and the falling expectation is 156.4 km/s](../assets/pilots/fig3_galactic_rotation_curve.png)

| Measurement | Value |
|---|---|
| Median speed, near side (66 directions) | **231.7 km/s** |
| Median speed, far side (66 directions) | **236.7 km/s** |
| Both sides pooled, 3-8 kpc | **232.9 km/s** |
| Measured speed at 7-8 kpc | **240.2 km/s** |
| Keplerian expectation at 7.5 kpc | **83.8 km/s** |
| Excess over the expectation | **+156.4 km/s** |

Two independent halves of the Galaxy - measured with opposite signs of velocity, in different
quadrants of sky - agree to about 5 km/s. And neither half slows down.

That is a **flat rotation curve**, and it is the classic evidence for a **dark matter halo**. If
gas 25,000 light-years out orbits at 240 km/s instead of 84, something is pulling: there must be
far more mass at that radius than the stars and gas we can see. The usual interpretation is that
the visible Galaxy sits inside a much larger, invisible sphere of matter that has never emitted
light. Our measurement reproduces the *shape* of that result - the flatness - from public data.
It is not a dark-matter mass model, and does not claim to be one.

## 6. Why you should trust arithmetic you can't check by hand

Two ideas do the heavy lifting here, and both are worth knowing by name.

A **SHA-256 fingerprint** is a 64-character fingerprint computed from a file's exact bytes. Change
one byte anywhere in a 141-megabyte download and the fingerprint changes completely, so a
fingerprint is a way of promising *which* data a number came from. Eighteen fingerprints are on
record for this audit, covering 297.2 MiB of hydrogen data - enough that a swapped or corrupted
download is detected rather than silently absorbed.

A **mutant test** is deliberately sabotaging your own work to prove that your checks are awake.
Set one byte of the source data on fire, break the velocity scale, flip the sign of velocity, or
replace a figure with a blank rectangle - and the matching check *must* complain. Four honest
checks (G1-G4) pass; four mutants (M1-M4) are caught. A check that never fails on a real
sabotage is not a check.

One mutant earned its keep. **M3** flips the sign of the velocity axis. Our loader had quietly
assumed the velocity scale ran in a fixed direction, so on the flipped copy it produced a
plausible-looking curve with the two halves of the Galaxy swapped around the wrong way. M3 failed,
which is the correct behaviour, and the fix was to read the velocity axis from the data's own
header instead of assuming it. That was a real bug, found by an attempt to break our own work.

## 7. The honest limits

* **A brightness floor.** We only count gas brighter than 5.0 K (the noise of the survey would
  otherwise invent structure). Faint outer gas can fall below that floor, so the outermost radii
  are conservatively sampled, not perfectly so.
* **Tangent points only reach inward.** The trick works only for directions where the sightline
  actually grazes an orbit - inside the Sun's own radius. We cannot measure the Galaxy's rotation
  beyond 8.2 kpc this way; the real curve is known to stay flat out to 15 kpc and further by other
  methods.
* **Gas is not a perfect pendulum.** Real clouds drift, spiral arms push, bars stream. Those
  non-circular motions blur individual directions by tens of km/s; what survives averaging is the
  trend, which is why we quote 132 directions and medians rather than a single number.
* **Two borrowed constants.** The Sun's radius (8.2 kpc) and its orbital speed (220 km/s) are
  inputs from the literature, not measurements made here.
* **Where the numbers live.** The audit that produced these figures is a local-only repository
  with no git remote, so there is no public repository link to give you; the receipts behind every
  number on this page are vendored into this site's own repository, and the site gate re-derives
  them from those vendored files on every check.

## Want the machinery?

The [engineering report](../engineering/milkyway-21cm.html) has the exact data endpoints, byte
counts, fingerprints, header keys, thresholds, the full 12-bin rotation table, the gate and mutant
results, and the commands to reproduce everything.

Data credits: the Lab for Astronomy At Michigan radio observatory (LAMBDA) archive - LAB all-sky
HI survey (Kalberla et al. 2005) and HI4PI (2016). No accounts, no credentials, plain HTTPS.
