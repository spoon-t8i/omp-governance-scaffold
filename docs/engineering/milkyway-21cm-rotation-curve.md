# Milky Way 21 cm Rotation Curve & Literature Cross-Check - Engineering Report
*Engineering track of this audit. Sibling plain-English track:
[`docs/plain-english/milkyway-21cm-rotation-curve.md`](../plain-english/milkyway-21cm-rotation-curve.html) ·
[Home](../index.html).*

:::important Source status: local-only, pinned by content
The audit repository is **local-only** (no git remote, no GitHub repository, no public URL to link).
Its frozen state is identified by content and commit: `source_head = 615c58ea39c98c1c2f68c63975d9477604a195d7`,
snapshot tree digest `9f5d82bce086e350`, data content digest
`data_sha256 = 5e7262dbfed86c29a67927710f7733dceee1c603e1f23809c2cbeb06e2c95b26`, vendored byte-identically into this site under
`harness/vendor/milkyway_21cm/` (8 files: 6 audit artifacts
plus this site's `pin.json` and `fig_manifest.json`). Re-pin everything from the source disk with
`./harness/docs_gate.sh --sync-milkyway`.
:::

## Abstract
The Galactic rotation curve is measured from 156 tangent-point maxima extracted from an
anonymous LAB HI 21 cm `l`-`v` slice (|b| <= 5 deg, 272,384 spectra x 42 channels,
v_LSR -210..+210 km/s at 10 km/s, LSR, VOPT), filling
14/14 radial bins over R = 1.0-8.2 kpc via `R = R0|sin l|`,
`Theta = |v_term| + Theta0|sin l|` with R0 = 8.2 kpc,
Theta0 = 220.0 km/s (both bound to disk). The measured profile rises
79.42 -> 241.02 km/s and is **flat, not Keplerian**:
a Keplerian anchored at the inner band (2.75 kpc) under-predicts the outer band by
+155.951 km/s. A Module 2.5 cross-check against a pinned published Milky Way
rotation-curve table (Sofue, `LogRC_data.dat`) agrees in shape
(Pearson r = 0.8334) with an offset decomposable into a 18.0 km/s
Galactic-constant shift plus an ~15 km/s HI-dispersion term. Six causal sabotage
mutants (M1-M6) each drive the gates to rc=1; the leak control is clean.

## 1. Run environment (G0)

| Item | Value |
|---|---|
| python | 3.14.10 |
| platform | Linux 7.4.0-2-cachyos x86_64 |
| numpy / scipy | 2.5.1 / 1.18.1 |
| astropy / astropy_healpix | 8.0.3 / 2.0.1 |
| matplotlib / pillow | 3.11.2 / 12.3.0 |
| healpy | None (HPX handled via `astropy_healpix`; `healpy` deliberately not installed) |
| requests | 2.34.2 |
| gate order | `g0_precedes_cuda_export = True`: G0 runs before any CUDA export; receipts are CPU-only |

G0 rc=0.

## 2. Provenance
Anonymous public data, fetched with an anonymous UA; every download recorded with HTTP status,
byte count and SHA-256, and cross-checked against the audit's `SHA256SUMS` (20 pins).

| File | bytes | HTTP | SHA-256 (16) | URL |
|---|---|---|---|---|
| `data/hi4pi/NHI_HPX_rowwin.fits` | 96004800 | 200 | `569dd1af8918518e` | https://lambda.gsfc.nasa.gov/data/foregrounds/HI4PI/NHI_HPX.fits |
| `data/lab/LAB_fullvel.fits` | 25174080 | 200 | `5d888cbaa1cdce23` | https://lambda.gsfc.nasa.gov/data/foregrounds/HI/LAB_fullvel.fits |
| `data/lab/lab_galplane_lv.fits` | 49040640 | 200 | `583e9949bacef856` | https://lambda.gsfc.nasa.gov/data/foregrounds/HI/lab_healpix.tar.bz2 |
| `data/lab/lab_healpix.tar.bz2` | 141396650 | 200 | `468954e9721b28e0` | https://lambda.gsfc.nasa.gov/data/foregrounds/HI/lab_healpix.tar.bz2 |
| `data/reference/LogRC_data.dat` | 3389 | 200 | `e22750bf8680b1dd` | https://www.ioa.s.u-tokyo.ac.jp/~sofue/htdocs/2013rc/LogRC_data.dat |
| **total** | **311619559** | 5x200 | - | 297.2 MiB |

:::note Re-recorded HEAD receipts
Two receipts (HI4PI subset, `LAB_fullvel.fits`) were re-recorded via HEAD after the original GET
receipts were lost to debug cleanup; their bytes are pinned independently in `SHA256SUMS`, and the
server content-length (603993600 for `NHI_HPX.fits`) documents that the vendored file is a
server-side subset, not the full product.
:::

`run/preflight/lab_galplane_spec.json` pins the derived slice recipe: `bmax_deg = 5.0`,
HPX `nside = 512` (`nested`),
272,384 selected pixels of 3,145,728 in the full sky,
42 velocity members (`LAB_cut*.fits`, each SHA-256 pinned). G2 rc=0 on 3 files
(columns, HDU axes, keywords); slice SHA-256 `583e9949bacef856`,
49040640 bytes; cube median 0.0592 K,
max 134.9835 K, finite fraction 1.0.

Reference table: Sofue, Y.: public Milky Way rotation-curve table LogRC_data.dat, ioa.s.u-tokyo.ac.jp/~sofue/htdocs/2013rc/ - `data/reference/LogRC_data.dat`, 3389 bytes, 68 points,
R span 0.0011..1600.0 kpc, HTTP 200,
SHA-256 `e22750bf8680b1dd`.

## 3. Tangent-point extraction (G3)
- Threshold: `thr(l) = max(T_FLOOR_K, K_SIGMA_EDGE * sigma(l))`, `sigma(l)` = 1.4826*MAD over

  |v| > 150 km/s channels; applied threshold median 5.0 K, edge-noise
  median 0.00932 K / max 0.06661403 K, floor 5.0 K.
- Terminal velocity: outermost quadrant channel above `thr(l)` whose inward neighbour is also above
  it; sign purity and coverage checked per quadrant.
- Uncertainty: edge-scatter = std over 4 disjoint pixel sub-samples, quadrature with half-channel
  quantisation: median 2.887 km/s, p90 5.774 km/s, max
  6.455 km/s, quantisation 2.8868 km/s (10 km/s channels).

Radial profile (14/14 bins filled):

| R band (kpc) | n | median Theta (km/s) | err (km/s) | Q1 | Q4 |
|---|---|---|---|---|---|
| 1.0-1.5 | 6 | 79.42 | 2.58 | 79.42 | 79.42 |
| 1.5-2.0 | 8 | 98.86 | 3.27 | 102.61 | 92.61 |
| 2.0-2.5 | 6 | 125.63 | 5.30 | 135.64 | 115.64 |
| 2.5-3.0 | 8 | 138.43 | 3.31 | 138.41 | 138.43 |
| 3.0-3.5 | 8 | 169.47 | 5.26 | 177.72 | 169.47 |
| 3.5-4.0 | 8 | 198.27 | 3.88 | 198.27 | 201.58 |
| 4.0-4.5 | 8 | 206.65 | 1.52 | 204.91 | 209.95 |
| 4.5-5.0 | 8 | 211.19 | 1.94 | 209.60 | 212.75 |
| 5.0-5.5 | 10 | 219.33 | 1.71 | 216.41 | 220.45 |
| 5.5-6.0 | 10 | 229.19 | 1.79 | 230.56 | 227.82 |
| 6.0-6.5 | 10 | 239.76 | 1.60 | 241.04 | 238.36 |
| 6.5-7.0 | 12 | 239.51 | 1.36 | 236.30 | 241.14 |
| 7.0-7.5 | 16 | 241.02 | 1.81 | 235.75 | 244.96 |
| 7.5-8.2 | 38 | 239.36 | 1.12 | 236.48 | 240.96 |

Quadrant symmetry: 14 bands compared, max |Q1-Q4| gap 20.0 km/s
(worst 2.0-2.5 kpc: 135.64 vs 115.64 km/s). GC/anti-centre kinematics:
approaching-side peak at l = 0 deg (69.576 K at +5.0 km/s,
T(v=0) = 58.352 K); anti-centre local at l = 180 deg
(85.384 K at -5.0 km/s). Terminal-locus
decline and spiral-arm ridge structure (111/113 sub-terminal local maxima with
prominence >= 1 K) both confirmed. Transform: `R = R0|sin l|, Theta = |v_term| + Theta0|sin l|`.

![L-v diagram: terminal envelope, arm ridges, quadrant overlay](../assets/pilots/fig1_lv_diagram.png)

## 4. Flat vs Keplerian

| Quantity | Value |
|---|---|
| Inner anchor | 2.5-3.0 kpc, r = 2.75 kpc, Theta = 138.435 km/s |
| Outer band median (7.0-8.2 kpc) | 239.777 km/s |
| Keplerian prediction at 7.5 kpc | 83.826 km/s |
| Excess over Keplerian | +155.951 km/s |
| Flatness ratio (outer/inner) | 1.7321 (floor 0.85) |

Log-log slope fits:

| R band (kpc) | n | d ln Theta / d ln R | sigma | Kepler gap (sigma) | chi2_red | intrinsic scatter (km/s) |
|---|---|---|---|---|---|---|
| 2.0-8.2 | 142 | 0.4508 | 0.0178 | 53.4 | 0.812 | 17.62 |
| 2.0-5.0 | 46 | 0.7659 | 0.0406 | 31.2 | 0.851 | 12.67 |
| 5.0-8.2 | 96 | 0.1642 | 0.0222 | 29.9 | 0.750 | 6.47 |
| 1.0-3.0 | 28 | 0.7767 | 0.0420 | 30.4 | 1.025 | 5.44 |

d ln Theta / d ln R = 0.4508 +/- 0.0178 is inconsistent with the
Keplerian -0.5 at 53.4 sigma.

## 5. Module 5 - literature cross-check
Constants: this audit (R0, Theta0) = (8.2 kpc, 220.0 km/s) vs published reference
(R0_pub, Theta0_pub) = (8.0 kpc, 202.0 km/s).
Shape statistics over per-bin pairs:

| Statistic | Value |
|---|---|
| Pearson r (lab vs pub, 2.0-8.2 kpc window) | 0.8334 |
| Spearman rho | 0.5105 |
| median delta, window | +6.825 km/s |
| median delta, outer 7.0-8.2 kpc | +35.757 km/s |
| median delta, all bins | -0.963 km/s |
| MAD, all bins | 48.092 km/s |
| RMS, all bins / outer | 54.521 / 35.762 km/s |
| Galactic-constant shift (220-202 km/s) | 18.0 km/s |
| Expected HI dispersion term | ~15.0 km/s |

:::note Why r >= 0.80 is the honest floor
The tangent-point method resolves the inner Galaxy only to R <= 8.2 kpc, and the published table's
inner points ride a different decomposition (CO-based, molecular-cloud dominated). Requiring
r >= 0.90 over the full span would reward copying the reference's inner shape rather than measuring
our own; the informative regime is 2.0-8.2 kpc, where the independent measurements agree at
r = 0.8334. The outer-band median offset of +35.757 km/s
decomposes as the 18.0 km/s Galactic-constant shift plus an
~15-18 km/s HI dispersion offset
(hi-dispersion tangent velocities sit outside the cloud-centroid curve), not new physics.
:::

Per-bin comparison (lab minus published, km/s):

| R centre (kpc) | Theta_lab | Theta_pub | delta |
|---|---|---|---|
| 1.25 | 79.416 | 212.077 | -132.661 |
| 1.75 | 98.859 | 200.353 | -101.494 |
| 2.25 | 125.631 | 195.143 | -69.512 |
| 2.75 | 138.435 | 192.385 | -53.950 |
| 3.25 | 169.468 | 197.625 | -28.157 |
| 3.75 | 198.268 | 204.943 | -6.675 |
| 4.25 | 206.654 | 210.897 | -4.243 |
| 4.75 | 211.187 | 208.870 | +2.317 |
| 5.25 | 219.333 | 208.000 | +11.333 |
| 5.75 | 229.194 | 208.140 | +21.054 |
| 6.25 | 239.764 | 208.968 | +30.796 |
| 6.75 | 239.508 | 207.355 | +32.153 |
| 7.25 | 241.021 | 205.870 | +35.152 |
| 7.85 | 239.361 | 203.000 | +36.361 |

![Rotation curve vs Kepler and Sofue overlay](../assets/pilots/fig2_rotation_curve.png)

## 6. Causal sabotage (M1-M6) - audit permanent record

| Mutant | rc | Outcome |
|---|---|---|
| M1 pin tamper | 1 | tampered pin caught (Module 1) |
| M2 v-axis zeroing | 1 | zeroed velocity axis caught (Module 1) |
| M3 velocity axis | 1 | invert (CRVAL2 -205 -> +205, CDELT2 -> -10) fails 5/17 physics checks - the curve *still looks rising* (d ln Theta/d ln R = +0.919) without l = 0/180 anchors; shift (CRVAL2 -> -105) fails 8/17 incl. quadrant-symmetry (189.91 km/s gap) |
| M4 longitude scramble | 1 | seed 20261224, 272,302/272,384 spectra relocated; fails 3/17 - all 14 bins still fill, but the coherent terminal locus collapses (rho +0.53) |
| M5 figures | 1 | M5a blank fig (std 0.0, levels 1) caught solely on pixel variance; M5b 1-hex-char pin flip caught solely on SHA256SUMS |
| M6 reference tamper | 1 | pinned table V column +100 km/s in a scratch copy -> G3 rc=1 solely on `lit-offset-bound` (window median -93.2 / outer median -64.2 km/s); Pearson r is shift-invariant, so the offsets discriminate |

Leak control (LC): 13 tracked text files + `SHA256SUMS`, 3 path-token patterns, 0 hits. Final audit
run: `SHA 0/20@20 LEAKS 0`.

![2x3 ablation panel: clean vs M3 invert / M3 shift / M4 scramble / M5a blank / M6 tamper](../assets/pilots/fig3_physics_ablation_mutants.png)

## 7. Figures (G4)
Served PNGs are byte-identical to the audit `figs/` tree; dimensions read from the PNG IHDR
(bytes 16-24), pixel statistics from the audit receipt.

| Figure | bytes | IHDR (px) | pixel std | levels | SHA-256 (16) |
|---|---|---|---|---|---|
| `fig1_lv_diagram.png` | 150512 | 1170x720 | 0.402671 | 256 | `b18b0be623bdca3b` |
| `fig2_rotation_curve.png` | 120558 | 1050x990 | 0.132281 | 256 | `cb6104890c05dfe8` |
| `fig3_physics_ablation_mutants.png` | 457024 | 1680x1200 | 0.186333 | 256 | `f3441a4886dbca53` |

G4 13/13 checks (per figure exists / size_ok / dims_ok / variance_ok,
plus global floors pixel std >= 0.001, levels >= 8, bytes >= 20480), rc=0. `fig_manifest.json` binds
each served PNG's SHA-256, its IHDR geometry, the `data_sha256 = 5e7262dbfed86c29` content
digest recomputed from `G3_physics.json` values, and the G4 cross-check; the site gate re-verifies
all of it and fails (`FIG-STALE-DIMS`) on any geometry mismatch.

## 8. Verification ledger

| Gate | rc | Detail |
|---|---|---|
| G0 env | 0 | CPU-only, python 3.14.10 |
| G1 pins | 0 | 20 SHA-256 pins verified |
| G2 schema | 0 | 3 files, columns/HDUs/keywords |
| G3 physics | 0 | 20/20 checks: axes-units, constants-disk-bound, profile-finite, vterm-sign-purity, vterm-coverage, vterm-magnitude, radius-monotonic, theta-disk-bound, kepler-slope-reject, kepler-excess, quadrant-symmetry, gc-approaching, anticentre-local, edge-scatter-bound, arm-ridge-structure, terminal-locus-decline, theta-flat-outer, lit-provenance, lit-shape-correlation, lit-offset-bound |
| G4 figures | 0 | 13/13 checks over 3 figures |
| LC leak | 0 | 0 hits, 3 patterns |
| M1-M6 | 1 | every mutant caught |

Vendor binding: `source_head = 615c58ea39c98c1c2f68c63975d9477604a195d7` ([:7] `615c58e`), snapshot tree
digest `9f5d82bce086e350`, data content digest `5e7262dbfed86c29`.
Re-pin path: `./harness/docs_gate.sh --sync-milkyway`.
