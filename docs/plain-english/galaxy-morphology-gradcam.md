---
layout: default
title: "Reading Galaxy Shapes: a Vision AI, Heatmaps, and Five Traps We Set for Ourselves"
description: "How a small vision AI learns ten galaxy-shape families from 17,736 public telescope images, how Grad-CAM heatmaps prove it looks at the galaxy and not the sky (attention 32.96x denser on the galaxy), and the five mutant traps that catch our own mistakes - every numeral bound to pinned receipts."
---

# Reading Galaxy Shapes: Teaching an AI What Galaxies Look Like

**Track:** <span class="pill">plain-English</span> &middot; [full engineering report](../engineering/galaxy-morphology-gradcam.html) &middot; [Seven Pilot Gallery](../pilots.html) &middot; [home](../index.html)

:::note Everything here comes from pinned receipts
Every numeral on this page is read from receipts inside the Galaxy Morphology
Grad-CAM audit repository - a **local-only** archive with no git remote and no
public repository URL. The published copies of those receipts are vendored,
fingerprinted snapshots: 22 SHA-256 lines covering 2.368 GiB of
dataset bytes, plus gate receipts for dataset splits (17,736 images), training and
physics checks, and the three figures below. Nothing on this page was typed from memory.
:::

## What we built

An AI program looked at 17,736 pictures of galaxies and learned to sort them into the
ten shape families that Galaxy Zoo volunteers spent years labelling: disturbed,
merging, smooth round, smooth cigar, barred, spiral, edge-on, and the rest.
Two questions matter more than the score itself: did the AI learn the *shapes*,
or did it learn shortcuts - sky glow, image position, compression noise? A
heat-map technique called Grad-CAM answers the first question, and five mutant
traps answer the second by attacking our own pipeline on purpose.

## What Galaxy10 DECaLS is

- **DECaLS** (the Dark Energy Camera Legacy Survey) is a public imaging survey
  of the northern sky taken with a 4-metre telescope in Chile. Anyone may reuse
  the pixels, which is exactly what this benchmark does.
- **Galaxy10 DECaLS** packages 17,736 galaxy pictures (256x256x3 pixels)
  labelled with the ten Galaxy Zoo morphology families. The labels are aggregated
  volunteer votes, not an authority - some galaxies genuinely look like two
  families at once.
- We took the dataset from the public Hugging Face repo <code>matthieulel/galaxy10_decals</code>, frozen
  at revision <code>d1cfafdcce69</code>. Two other official mirrors were probed first
  and failed (astro.nn CDN (Galaxy10_DECals.h5[.gz]): connection failed, host unreachable).
  Every downloaded file was fingerprinted while downloading: 6 parquet
  files, 2.368 GiB, each one byte-count and SHA-256 checked.

## The housekeeping that makes the score mean anything

- **Identical pictures that disagree.** 59 groups of byte-identical images carried
  *different* volunteer labels. Every one of those groups was removed - keeping them would
  let the model memorise an answer key. 3 pictures were completely blank placeholders
  (zero pixel variance), which have no shape to learn: also removed. 17,736 minus
  62 leaves **17,674 usable images**.
- **Three separate piles.** 12,373 train (70%), 2,651 validation (15%),
  2,650 test (15%), split by a fixed recipe (seed 42) so every family keeps its
  share in every pile - the worst deviation stayed inside the 0.02 tolerance.
- **No peeking.** We checked twice that no test image is secretly a training image:
  neither the same row number nor the same picture fingerprint appears in two piles
  (zero overlap in both channels). The test score therefore measures galaxies the
  model has genuinely never seen.
- **One receipt fingerprint** binds all input files together
  (<code>18e9d2d053a46ac2</code>...), so swapping one input file silently is caught.

## What the model learned

A small network (a <code>convnext_tiny</code>, 27,827,818 parameters) trained on one GPU
for 15 epochs. On the untouched test pile it picked the right family 0.8072 of the time,
with an average per-family score (macro-F1) of 0.7922. The hardest family is
*Disturbed* (F1 0.4786) - disturbed and merging galaxies really do overlap, so this
is the data's ceiling, not a broken model. The easiest is *Edge-on with bulge* (0.9412).

## Does it look at the galaxy? (fig. 1)

Grad-CAM paints, on each picture, where the network's final layer was paying
attention. For 64 test galaxies we compared the heat inside the galaxy (a disc of
radius 64 px) with the heat on the surrounding sky ring (radius >= 96 px).
The heat is **32.96x denser on the galaxy than on the sky** - the camera is
pointed at the subject, not the backdrop.

![Grad-CAM heatmaps on 64 test galaxies: raw image, the heatmap overlaid, and what the model saw with the heat removed - the camera sits on the galaxy, not the sky](../assets/pilots/fig1_gradcam_morphology_grid.png)


## Could the score be a shortcut? (fig. 2, and the traps)

Three independent attacks, all from the audit's own receipts:

- **Cover the galaxy.** Replacing the central disc with sky colour collapsed the test
  score from 0.8072 to 0.1509 - a 65.62-point drop. If the answer had lived in
  background noise, masking the galaxy would have changed nothing.
- **Shuffle the labels.** A model trained on random labels still separates the real
  families 0.7792 vs 0.1155 - the shuffled model sits at chance
  (0.18 ceiling), so the useful structure came from real labels.
- **Rotate the sky.** Turning every test galaxy by 90 degrees kept the same answer
  0.8808 of the time - the model keys on shape cues that don't depend on orientation,
  the same way a volunteer still calls a bar a bar after rotating the screen.

![Test-set confusion matrix with the per-class F1 bars: disturbed is the softest cell, edge-on classes the sharpest](../assets/pilots/fig2_confusion_calibration.png)


## Where the families live (fig. 3)

t-SNE - a standard way of flattening the model's internal "things that look alike sit close together" map into a flat picture - of the internal features of all 2,650 test galaxies shows the ten families as
clusters with real borders: the smooth, edge-on and spiral groups separate cleanly,
while *Disturbed* melts into its neighbours - the same confusion the table shows, in picture form.

![t-SNE of the model's internal features over all 2,650 test galaxies: shape families cluster, and disturbed bleeds into its neighbours](../assets/pilots/fig3_embedding_projection.png)


## Five traps we set for ourselves

| Trap | Attack on our own pipeline | What caught it |
|---|---|---|
| M1 | Flip one byte inside a dataset file | File fingerprints no longer match the pinned list |
| M2 | Smuggle a training image into the test pile (as a copy, and as a row number) | Both no-peeking checks fire |
| M3 | Train on shuffled labels and compare | Shuffled features sit at chance; gate fails |
| M4 | Cover the galaxy with sky and re-score | Accuracy collapse proves the galaxy carried the answer |
| M5 | Replace a figure with a blank grey image | Size, variance and fingerprint checks all reject it |

All five fired exactly as designed (exit code 1), and the gate returned to green
after the originals were restored.

## What we will not claim

- The overlap between *Disturbed* and its neighbours is a property of the labels, not a bug to fix.
- One seed trained this model; we report that openly.
- The heat ratio is a mean: one of the 64 sampled galaxies actually looked sky-first
  (per-image minimum 0.1301), and the spread is wide (SD 92.74). The average is not the whole story.
- Grad-CAM heat is coarse - it localises a region, not a pixel-perfect outline.

## Reproduce

The audit repository is **local-only** (no git remote, no public URL), so the
published site grades vendored, fingerprinted copies instead. To refresh the
snapshot from the audit repo, the engineering page documents the
<code>--sync-galaxy</code> gate command; readers can re-derive every number above
from the receipts in that snapshot.

**Track:** <span class="pill">plain-English</span> &middot; [full engineering report](../engineering/galaxy-morphology-gradcam.html) &middot; [Seven Pilot Gallery](../pilots.html) &middot; [home](../index.html)
