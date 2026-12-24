---
layout: default
title: "Galaxy Morphology Grad-CAM: Engineering Report"
description: "Full technical report: hardware receipt, anonymous Hugging Face parquet provenance with label-conflict deduplication (59 groups + 3 uniform frames excluded), split governance over 17,674 images, convnext_tiny bf16 training and evaluation (accuracy 0.8072, macro-F1 0.7922, saliency ratio 32.96), figure pins, and five mutant gates M1-M5."
---

# Galaxy Morphology Grad-CAM: Engineering Report

**Track:** <span class="pill">engineering</span> &middot; [plain-English version](../plain-english/galaxy-morphology-gradcam.html) &middot; [Seven Pilot Gallery](../pilots.html) &middot; [home](../index.html)

## Scope and source discipline

The source audit repository is **local-only: no git remote exists and no public
repository URL is claimed.** The published site therefore grades a vendored
snapshot under <code>harness/vendor/galaxy_gradcam/</code>: the four gate receipts
(G0 environment, G2 dataset splits, G3 evaluation and physics, G4 figures), the
download receipt, the 22-line SHA-256 manifest, a pin digest over the whole
snapshot tree (<code>f00aba57bcb543bf5413dffbe56a47462b1e824c5ad1282c0028d90844fa8e21</code>) and a figure manifest. The gate command
<code>--sync-galaxy</code> is the documented re-pin path: it re-stages receipts and
served figures from a local checkout of the audit repo and rebuilds both digests.
Every numeral below is interpolated from those vendored receipts at page-build
time - none is hand-typed.

## G0 - environment receipt

| Field | Value |
|---|---|
| GPU | 2 x NVIDIA GeForce RTX 5060 Ti (16,311 MiB each), driver 620.85.02 |
| Compute capability | 12.0 (36 multiprocessors per device) |
| torch / CUDA / cuDNN | 2.10.0+cu130 / build 13.0 / 91501 |
| Python | 3.13.13 (cpython) |
| CPU | 24 cores, x86_64 |
| RAM | 94.2 GiB |
| timm / numpy / pandas / pyarrow | 1.0.32 / 2.5.5 / 3.1.2 / 27.0.0 |
| Declared budget | 3,758,096,384 bytes data budget; 17,736 images; manifest 2,542,637,928 bytes |

## Provenance - anonymous parquet, revision-pinned

The audit refused every credentialed or mirrored path that failed, then pinned the
public Hugging Face parquet stream at one revision and fingerprinted every byte
of it. No authentication was used anywhere in the ingest.

- Repo: <code>matthieulel/galaxy10_decals</code> &middot; revision <code>d1cfafdcce69ca7cd25aecce1a0b578cf07e6a30</code>
- Declared rows: train 15,962 + test 1,774 = 17,736
- Ingested: 2,542,637,928 bytes (2.368 GiB) under a 3,758,096,384-byte budget, idempotent download, gitignored root
- 22 files pinned in the audit's SHA256SUMS manifest (dataset parts + receipts)

| Parquet file | Split | Bytes | SHA-256 (first 12) | Verified |
|---|---|---|---|---|
| train-00000-of-00005-3ac4e3b3fa8df68d.parquet | train | 457,108,690 | <code>111c316d727b</code> | true |
| train-00001-of-00005-72e716d68bb13413.parquet | train | 458,028,464 | <code>767bd233a1a1</code> | true |
| train-00002-of-00005-8dd97810f77d7a20.parquet | train | 457,862,108 | <code>3b053f3f952f</code> | true |
| train-00003-of-00005-0e1eda89906f6ebb.parquet | train | 458,095,629 | <code>f9df5ddaed49</code> | true |
| train-00004-of-00005-cbbd007c0641d389.parquet | train | 457,042,649 | <code>9a349014e3c9</code> | true |
| test-00000-of-00001-cef82967b9d8e57e.parquet | test | 254,500,388 | <code>9b750f4bb907</code> | true |

Rejected mirrors (probe receipts): astro.nn CDN (Galaxy10_DECals.h5[.gz]) - connection failed, host unreachable; data.mendeley.com Galaxy10 h5 direct file id - HTTP 403 without an authorized session.

## G2 - dataset hygiene and split governance

| Check | Result |
|---|---|
| Ingested images | 17,736 (all 6 parquet files byte- and hash-verified while downloading) |
| Label-conflicting duplicate groups excluded | 59 (every retained copy in a group had a conflicting label) |
| Uniform (blank) frames excluded | 3 (zero pixel variance - no shape to learn) |
| Usable images | 17,674 |
| Splits | train 12,373 / val 2,651 / test 2,650 (70.01% / 15.00% / 14.99%), seed 42 |
| Stratification | recomputed per-bucket class deviation within the receipt tolerance 0.02 |
| Image contract | 256x256x3 uint8, no dtype drift |
| Content-hash disjointness | zero train/val/test overlap (recomputed, matches recorded) |
| Index disjointness + coverage | zero overlap; 17,674 unique usable indices |
| Inputs fingerprint | <code>18e9d2d053a46ac2af44ac02a52879670ad13009e2a259147284b47e534062c9</code> (recomputed == recorded) |

## G3 - training and evaluation physics

Model <code>convnext_tiny</code>, 27,827,818 parameters (15,479,818 trainable, first 3 blocks frozen),
seed 42, 15 epochs, best epoch 14; batch 4 x accum 8, lr 0.0003,
label smoothing 0.1, weight decay 0.05, warmup 300 steps, bf16 autocast
on cuda:0. Checkpoint <code>models/best_model.pt</code>, SHA-256 <code>59bcc1b475f2d9cb0ffc0d89a3946285e54ffa1b47f3cf221a2a86eb8551877d</code>.
Validation: accuracy 0.8054, macro-F1 0.7898.

**Test set (n = 2,650)**

| Metric | Value |
|---|---|
| Top-1 accuracy | 0.8072 |
| Macro-F1 | 0.7922 |
| 90-degree rotation agreement | 0.8808 (same top-1 after rotating every test image 90 degrees; 2,650 images) |
| Grad-CAM saliency | 64 sampled images; centre disc r <= 64 px vs sky ring r >= 96 px |
| Centre/sky heat ratio | mean 32.9633, SD 92.74, per-image min 0.1301 |

**Per-class F1 (test):**

| Class | Family | F1 |
|---|---|---|
| 0 | Disturbed | 0.4786 |
| 1 | Merging | 0.8627 |
| 2 | Round smooth | 0.8894 |
| 3 | In-between round smooth | 0.8667 |
| 4 | Cigar-shaped smooth | 0.7835 |
| 5 | Barred spiral | 0.8114 |
| 6 | Unbarred tight spiral | 0.6957 |
| 7 | Unbarred loose spiral | 0.6675 |
| 8 | Edge-on without bulge | 0.9259 |
| 9 | Edge-on with bulge | 0.9412 |

*Disturbed* (0.4786) is the ceiling of the label distribution - disturbed/merging
overlap is intrinsic to volunteer votes; *Edge-on with bulge* (0.9412) is the cleanest family.

![Test-set confusion matrix with the per-class F1 bars: disturbed is the softest cell, edge-on classes the sharpest](../assets/pilots/fig2_confusion_calibration.png)


## G4 - figure pins and manifest binding

Thresholds: min_bytes_exclusive=20480 ; min_pixel_variance=1.0. All three figures are served byte-identically; the served pixel SHA-256,
the manifest binding and the G4 receipt agree exactly (gate asserts the triple match):

| Figure | Bytes | Pixels| Variance | SHA-256 |
|---|---|------|---|
| fig1_gradcam_morphology_grid.png | 4,359,643 | 3625x850x3 | 11016.12 | <code>3de6ec9bfdd7f29471ebd337c0448568c62ded3c81c8c0182f1fc37e2191f863</code> |
| fig2_confusion_calibration.png | 82,053 | 780x1755x3 | 10335.72 | <code>1ef4b599070d1ac3df3493543eaa3d57f8d00f63ec431f0d356327caa6a582fc</code> |
| fig3_embedding_projection.png | 206,701 | 910x1118x3 | 1206.35 | <code>ad745cf1044964273e3a966c0a94d0d192e90986d674146489a92912874db3fa</code> |

The figure manifest also carries a **content-bound data pin**
<code>1b42e22d117494da84ac599f1ea141d09d34177f4c7d7a992a0beeeb4b954e1a</code>: a canonical digest over the numerals the pages quote
(split sizes and fractions, exclusion counts, inputs fingerprint, test metrics,
per-class F1, rotation agreement, saliency scalars, model hash, ingest totals).
Any page numeral that drifts from the receipts breaks the recompute, and the
gate's fact-drift arm proves that with a real sabotage.

![Grad-CAM heatmaps on 64 test galaxies: raw image, the heatmap overlaid, and what the model saw with the heat removed - the camera sits on the galaxy, not the sky](../assets/pilots/fig1_gradcam_morphology_grid.png)


![t-SNE of the model's internal features over all 2,650 test galaxies: shape families cluster, and disturbed bleeds into its neighbours](../assets/pilots/fig3_embedding_projection.png)


## M1-M5 - mutant traps on the audit itself

| Gate | Attack | Receipt evidence | Result |
|---|---|---|---|
| M1 pin-tamper | One byte flipped at offset 127,250,194 of <code>test-00000-of-00001-cef82967b9d8e57e.parquet</code> | Gate rc 0 -> 1; failure kind <code>sha256_mismatch</code>; rc 0 after restore | caught |
| M2 split-leakage | Variant A: train image content-hash copied into test; variant B: train row indices injected into test | A fails <code>hash_disjoint, hash_fidelity</code>; B fails <code>class_counts_match, hash_disjoint, index_coverage, index_disjoint, stratification</code>; both rc 1 | caught (both) |
| M3 label-shuffle | Probe (logistic regression on penultimate features, 3,833 train / 2,650 test rows) on real vs shuffled labels | Real 0.7792 >= floor 0.45; shuffled 0.1155 <= chance ceiling 0.18 | caught |
| M4 center-mask | Central disc r <= 64 px replaced by border-median sky | Accuracy 0.8072 -> 0.1509; drop 65.62 pp >= threshold 35.0 pp | caught |
| M5 blank-figure | <code>fig1_gradcam_morphology_grid.png</code> replaced by a blank grey PNG (16,825 bytes, pixel variance 0.0) | G4 rejects with <code>pin_mismatch, too_small, uniform_pixels</code>; rc 1 -> 0 restored | caught |

## Reproduce and re-pin

1. The audit repo (local-only, head <code>04b23e92f0ed</code>) reruns G0-G4 and M1-M5 from its
   vendored code; receipts land under <code>run/receipts/</code>.
2. The site snapshot is rebuilt with <code>harness/docs_gate.sh --sync-galaxy</code>, which
   re-stages receipts plus the three served figures and recomputes
   <code>pin.json</code> and <code>fig_manifest.json</code> from the audit repo bytes.
3. <code>docs_gate.sh</code> then re-derives every digest from the vendored bytes and
   greps the published numerals against the recompute - the publication is bound
   to the receipts, not to prose.

**Track:** <span class="pill">engineering</span> &middot; [plain-English version](../plain-english/galaxy-morphology-gradcam.html) &middot; [Seven Pilot Gallery](../pilots.html) &middot; [home](../index.html)
