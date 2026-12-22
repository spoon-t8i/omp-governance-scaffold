---
layout: default
title: "The Exoplanet Gatekeeper Test: Auditing a SETI Claim on Public Data"
description: "A plain-English account of checking three claims from a 2026 SETI paper against three public space archives - real exoplanet orbits, 30 years of solar storm measurements, and real radio telescope recordings of TRAPPIST-1 - and of the automated safety checks that caught our own mistakes."
---

# The Exoplanet Gatekeeper Test

**Track:** [plain English](seti-exoipm-opendata.html) &middot; <span class="pill">engineering</span> [full audit report](../engineering/seti-exoipm-opendata.html) &middot; Pilot&nbsp;#7: [plain English](seti-plasma.html) / [engineering](../engineering/seti-plasma.html) &middot; [Seven Pilot Gallery](../pilots.html) &middot; [governance scaffold repository](https://github.com/spoon-t8i/omp-governance-scaffold)

A 2026 paper in *The Astrophysical Journal* (Gajjar &amp; Brown, ApJ 999:210) argued that
**plasma broadening** &mdash; the way a star's own outflowing gas smears and weakens a clean, narrow
radio tone on its way to us &mdash; might act as a hidden gatekeeper for **technosignatures**
(signals made by technology). If the smearing is strong enough, a deliberately narrow alien
transmitter could be washed out below our ability to notice it. The paper turned that idea into
numbers and named percentages for how many star systems would hide their signals.

We did two audits. The first (Pilot&nbsp;#7) rebuilt the paper's math from scratch and caught us
making a mistake in our own reading of the paper. The second (this one, Phase&nbsp;2) replaced the
paper's made-up inputs with **real public data**, because three of its claims rested on
assumptions rather than measurements.

**Words you need, once:**

* **Plasma broadening** &mdash; star gas smears a narrow radio tone across neighbouring frequencies,
  like pressing a finger on a clean whistle.
* **Monte Carlo simulation** &mdash; a dice-rolling computer experiment: draw thousands of random
  cases and count how often something happens.
* **RFI** (radio-frequency interference) &mdash; human-made or instrumental junk in a radio
  telescope's data, the thing that fakes signals and drowns real ones.
* **CME** (coronal mass ejection) &mdash; a cloud of solar or stellar gas hurled into space; the
  thing that does the smearing.
* **Matched filter** &mdash; the optimal search trick: instead of looking for "any bump", you look
  for exactly the shape you expect, which pulls faint signals out of noise.
* **Channel-resolution units** &mdash; a radio spectrogram arrives in frequency bins ("channels");
  saying a signal is `30` channels wide means `30` bins, whatever the physical width of one bin is.
* **False-alarm rate** &mdash; how often your search cries wolf on pure noise. Good science sets it
  first (say 1&nbsp;%) and then only counts detections that beat that bar.
* **SHA-256 hash** &mdash; a fingerprint computed from a file's contents; change one byte and the
  fingerprint changes, so a list of hashes proves nothing was quietly edited.
* **Mutant test** &mdash; deliberately break your own code in a known way and confirm the gate
  notices. A gate that never fails proves nothing.
* **Erratum** &mdash; a formal, dated correction you publish about your own earlier work.

## What the paper claimed, and what we actually tested

| the paper's claim | what it rests on | what we compared it to | what we found |
|---|---|---|---|
| Most planetary systems hide a 1&nbsp;Hz-wide tone: more than 70&nbsp;% above the 1&nbsp;Hz smearing floor at 1&nbsp;GHz, more than 30&nbsp;% above 10&nbsp;Hz, more than 60&nbsp;% above 100&nbsp;Hz at 100&nbsp;MHz | a **Monte Carlo simulation** of invented orbits | 666 real planets from the NASA Exoplanet Archive | the floors **hold** as floors: `77.76` / `59.55` / `64.63` % on a realistic mix of Sun-like and small stars, versus the printed `70` / `30` / `60` % |
| Solar-storm statistics: CME speeds follow one bell-shaped rule, widths another, and a planet sits in the path of a storm less than 3&nbsp;% of the time | two textbook-distribution guesses | 364 monthly catalog files of SOHO/LASCO solar-storm measurements, 1996&ndash;2026: 43,430 recorded storms | the two assumed rules are **wrong for the real Sun** (the speed rule misses the median badly: real median `320` km/s against the assumed `977`), and the real high end is *wider* than assumed &mdash; up to `136.7` Hz of smearing where the assumed rules topped out at `76.4` |
| A wide, smeared signal can be bought back by matched filtering, gaining roughly the square root of the smearing width | white, well-behaved simulated noise | real radio recordings of TRAPPIST-1 from the Breakthrough Listen survey (2 on-target plus 1 off-target file, 65,536 frequency channels, `2861.02` Hz per channel) | in clean simulated noise the square-root rule **works** (measured exponent `0.58`); on the **real** sky the square-root rule collapses: the exponent falls to `0.32`&ndash;`0.39` of the clean-noise value, and at the widest smearing tried the recovery is only `0.26`&ndash;`0.32` of what clean noise gave &mdash; you need up to `10.8` times more signal to find the same thing |

Three honest extras came out of the real-data work:

1. **The gatekeeper is not the same for every star.** Around small red M dwarfs it is real and
   strong: `94.4` % of their planets sit above the 1&nbsp;Hz floor. Around Sun-like stars it is
   nearly absent: only `27.7` % clear it, and the median planet there smears to `0.074` Hz. The
   paper's blended headline number hides that, because its mix is 75&nbsp;% small stars.
2. **The percentages depend on a definition choice.** Dividing the orbit by the star's radius in a
   different legitimate way moves the headline by `9.5` and `20.6` percentage points &mdash; a bigger
   swing than the difference between our numbers and the paper's. Any "more than 70&nbsp;%" claim is
   part physics, part bookkeeping.
3. **The search trick can hurt you at exactly the wrong moment.** On real data, the broadening-aware
   filter *loses* to the plain narrow filter for the very narrowest candidates (gain `0.61`&ndash;`0.68`
   instead of `1.0`), only pulling ahead somewhere between 3 and 10 channels wide. A search built only
   for smeared signals is least sensitive to the cleanest &mdash; most suspicious &mdash; candidates.

![How much of the promised gain survives on real data. Left: in simulated noise (blue) the trick recovers signal almost as the paper's square-root rule predicts (dashed); in two real radio files (brown) it recovers far less. Right: the real files divided by the simulation - below 1.0 for the very narrowest candidates, where the trick costs sensitivity exactly where a signal looks cleanest, and down to about one quarter by 100 channels wide](../assets/pilots/fig_exoipm_gain_vs_r.png)

## How the safety checks caught us, twice

**Round 1: our own reading of the paper was wrong.** In Pilot&nbsp;#7 we wrote the smearing formula as
`arctan(W0)/width` and reported a huge detection cliff. That was an **erratum**: the PDF text
extractor silently dropped the Greek letter `pi` and flattened a raised fraction, so the real printed
formula was `arctan(W0/width)`. We retracted the two findings that rested on the bad reading, kept the
ones that survived it, and published a dated erratum in the same commit as the corrected figures. The
paper's physics held; our eyes did not. The fix was a rule, not a promise: any number quoted as
"what the paper printed" now needs a 400-dpi cropped image of the printed page, that image's
**SHA-256 hash**, a named human who checked the crop with their own eyes, and the printed value
itself. Four claims we could not verify are carried as *unresolved* and are never used as evidence.

**Round 2: the gates earn their keep.** Phase&nbsp;2 runs eight gates (G1&ndash;G8) plus four
**mutant tests**, and every number in the report and on this page is copied out of a machine-written
receipt rather than typed by hand:

* a **SHA-256 hash** list of `412` entries covers every downloaded file, every script and every
  receipt (`47.0` MiB of public data); mutate one raw file and gate G1 names it and fails (caught in
  `0.15` s);
* flatten the matched-filter gain on purpose and G6 reports `gain exponent 0.000 outside (0.25, 0.75)`
  (caught in `24.30` s);
* strip the storm-enhancement term and G3 reports `CME factor 1.13 &lt; 10x` (caught in `0.09` s);
* write an unevidenced "the paper did not print this" claim and the printed-form check exits `7`
  (caught in `0.14` s);
* **false-alarm rate** is calibrated before anything is called a detection: on the real TRAPPIST-1
  files the held-out false-alarm rate stayed at or below `1.04` %, so the lost sensitivity above is a
  real loss, not a miscalibrated threshold;
* the whole pass takes `95.9` seconds on one CPU, and a 33-check harness re-verifies it, including
  the negative controls.

Even this web page is gated: the publishing gate refuses to build if an internal link points at a page
that does not exist, if a figure is not actually in the repository, or if any published file contains
a file path from the author's own machine. A test plants each of those failures on purpose and
requires the gate to trip, so the gate cannot pass by being blind.

## Bottom line

The paper's central instinct survives contact with real data: plasma smearing is a genuine gatekeeper,
and for the small red stars that are the best SETI targets it is a strong one. Two of its specific
ingredients do not survive: its solar-storm distributions are measurably wrong for the real Sun (and
conservative in the direction that matters), and its promised square-root recovery gain mostly
evaporates on a real, RFI-limited sky. And the meta-result is the part we would keep even with no
physics in it: a claim you cannot bind to a printed page and a pinned file is a claim you should
retract, and a gate you have never seen fail is not a gate.

---

**Read next:** [full engineering report](../engineering/seti-exoipm-opendata.html) &middot;
[Pilot&nbsp;#7 plain-English story](seti-plasma.html) &middot;
[how mutant gates work](../mutant-gates.html) &middot; [seven-pilot gallery](../pilots.html)
&middot; [Projects](../projects.html) &middot;
[repository](https://github.com/spoon-t8i/omp-governance-scaffold)
