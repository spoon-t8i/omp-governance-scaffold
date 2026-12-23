---
layout: default
title: "Milky Way 21 cm Rotation Curve: Open-Data Ingestion, Tangent-Point Extraction and Mutation Gates"
description: "Full engineering report for the Milky Way 21 cm rotation-curve audit: NASA LAMBDA zero-credential endpoints (LAB_fullvel.fits, lab_healpix.tar.bz2, NHI_HPX.fits HTTP-Range slice, derived lab_galplane_lv.fits; 297.2 MiB, 18 SHA-256 pins), TB >= 5.00 K tangent-point extraction in Q1/Q4 (n=66 each), pooled median V(3-8 kpc) = 232.9 km/s against a Keplerian 83.8 km/s at 7.5 kpc (+156.4 km/s), gates G1-G4 rc=0 and mutants M1-M4 rc=1 caught including M3's real velocity-axis bug."
---

# Milky Way 21 cm Rotation Curve

**Track:** <span class="pill">engineering</span> &middot; [plain-English version](../plain-english/milkyway-21cm.html) &middot; [Seven Pilot Gallery](../pilots.html) &middot; [home](../index.html)

Module 1 ingested pinned 21 cm survey data with zero credentials and schema-gated it (G1/G2 +
mutants M1/M2). Module 2 derived a galactic-plane position-velocity cube, extracted the
tangent-point velocity envelope in both Galactic quadrants, produced the rotation curve and the
three figures served here, and added mutants M3/M4. Result: **gates G1-G4 rc=0, mutants M1-M4
rc=1 (all four tamper attempts caught)**.

The audit lives in the local-only repository `milkyway-21cm-rotation-audit` at commit `41eac90`
(**no git remote; no public repository URL exists for it**). The receipts every numeral below
quotes are vendored into this site under `harness/vendor/milkyway_21cm/`, and `harness/docs_gate.sh`
re-derives them from those vendored bytes - not from this page's prose.

## 1. Provenance (`run/preflight/SHA256SUMS`, `download_receipts.json`)

All four products come from NASA LAMBDA zero-credential HTTPS endpoints (GET or HEAD; HTTP 200).
Per-product digests are pinned in `run/preflight/SHA256SUMS`, which carries **18 lines** in total
(products, derived cube, scripts, receipts).

| Product | Endpoint | HTTP | Bytes | MiB |
|---|---|---|---|---|
| `data/lab/lab_healpix.tar.bz2` | `https://lambda.gsfc.nasa.gov/data/foregrounds/HI/lab_healpix.tar.bz2` | 200 | 141,396,650 | 134.8 |
| `data/hi4pi/NHI_HPX_rowwin.fits` | `https://lambda.gsfc.nasa.gov/data/foregrounds/HI4PI/NHI_HPX.fits` | 200 | 96,004,800 | 91.6 |
| `data/lab/lab_galplane_lv.fits` (derived) | derived from `.../HI/lab_healpix.tar.bz2` | 200 | 49,040,640 | 46.8 |
| `data/lab/LAB_fullvel.fits` | `https://lambda.gsfc.nasa.gov/data/foregrounds/HI/LAB_fullvel.fits` | 200 | 25,174,080 | 24.0 |
| **Total** | | | **311,616,170** | **297.2** |

* `NHI_HPX_rowwin.fits` is an **HTTP-Range slice** of the 603,993,600-byte HI4PI HPX FITS table
  (server `Content-Length` 603,993,600 = 576.0 MiB): byte window `[5291520 : 7291380)` yields
  exactly 1,999,860 rows (HEALPix ring pixels 5,291,520-7,291,379, a contiguous Galactic-centre
  row window). `src/fetch_data.py` reconstructs a minimal valid primary HDU, then `G2`
  schema-gates it.
* `lab_galplane_lv.fits` is **derived**, not downloaded: the |b| &le; 5 deg galactic-plane
  position-velocity cube rebinned out of the pinned LAB HEALPix tar (header `GBLMAX = 5.0`).
* Disclosure recorded in the download receipt: the HI4PI provenance was re-recorded via `HEAD`
  after the original `GET` receipt was lost to debug cleanup; the downloaded bytes themselves are
  pinned in `SHA256SUMS` and re-verified by `G2`.
* Vendored cross-check: the site gate requires every `download_receipts.json` entry's `bytes` and
  `sha256` to agree with the `SHA256SUMS` line for the same path (`DOWNLOAD-CROSS`), so the
  297.2 MiB above is arithmetic over vendored bytes.

## 2. Schema receipts (`G2_schema.json`, `G2 rc=0`)

| File | HDUs | Velocity axis | Key headers |
|---|---|---|---|
| `LAB_fullvel.fits` | `PrimaryHDU` (scalar, bitpix 32); `BinTableHDU` 8192 x 3072 (bitpix 8) | `null` (HEALPix column table; pixels indexed, no WCS velocity axis) | `NSIDE=512`, `ORDERING=RING`, `PIXTYPE=HEALPIX`, `TFIELDS=2` |
| `NHI_HPX_rowwin.fits` | `PrimaryHDU` `[1]` (bitpix 64); `BinTableHDU` 48 x 1,999,860 (bitpix 8) | `null` (HEALPix explicit-index table) | `NSIDE=1024`, `ORDERING=RING`, `BUNIT=cm^(-2)`, `RESTFREQ=1420405751.77`, `COORDSYS=GALACTIC`, `INDXSCHM=EXPLICIT`, `TFIELDS=6` |
| `lab_galplane_lv.fits` | `PrimaryHDU` `[272384, 42]` (bitpix -32); `BinTableHDU` 12 x 272384 (bitpix 8) | axis 2, `CTYPE2=VOPT`, `n_chan=42`, step 10.0 km/s, -210 to +210 km/s | `BUNIT=K`, `CDELT2=10.0`, `CRVAL2=-205.0`, `VELREF=LSR`, `VLOLIM=-210`, `VHILIM=210`, `GBLMAX=5.0`, `NSIDE=512`, `ORDERING=RING`, `RESTFREQ=1420405751.77` |

Column statistics pinned by the same receipt:

* `NHI` (cm^-2): `n = 1,999,860`, median 3.709e21, max 2.398e22, min -1.600e21,
  `finite_frac = 1.0`, `positive_frac = 0.99998`.
* `lab_galplane_lv` `T_K`: `n = 11,440,128` (= 272,384 x 42), median 0.0592 K,
  median over edge channels 0.00868 K, median over the `v_LSR = 0` channel 42.52 K,
  min -0.1281 K, max 134.98 K, `positive_frac = 0.8888`.

## 3. Physics and extraction rule

Constants (`G3_rotation_curve.json > constants`): `R0 = 8.2 kpc`, `V0 = 220 km/s`,
`T_THR_K = 5.0`, reference anchor `R_ref = 2.75 kpc`, quadrants `l_q1 = [15, 80] deg`,
`l_q4 = [280, 345] deg`.

**Brightness threshold.** `mode = "T_B >= max(5.0 K, 3*sigma_edge); edge = v_LSR +/-205 channels"`
with measured `sigma_edge = 0.017194 K`, so `3*sigma_edge = 0.051582 K` and the fixed 5.0 K floor
governs: `thr_effective_K = 5.0`. The noise term is kept live so a noisier product raises the
threshold instead of silently inventing structure.

**Inward-neighbor rule.** `v_term(l)` is the most extreme |v| channel at or above threshold that
also has its 10 km/s neighbour **toward v = 0** at or above threshold - a single hot channel is
noise; a genuine limb-brightened tangent point is a run of them.

**Geometry.** Tangent-point radius `R = R0 sin l`; rotation speed `V(R) = |v_term| + V0 |sin l|`.
The Keplerian reference curve holds the mass inside `R_ref` fixed and is anchored on the measured
`V(R_ref)`: `V_k(R) = V_ref sqrt(R_ref / R)` with `V_ref = 138.435 km/s` at `R_ref = 2.75 kpc`.

**Per-degree aggregation.** `v_LSR` is binned into 2.5 km/s channels, `T_B` is summed over
|b| &lt; 5 deg, then the median over the longitude bin gives one envelope point per degree.

## 4. Envelope results (`G3 rc=0`)

| Quadrant | Longitude range | n | `v_term` range | median `v_term` | sign flag |
|---|---|---|---|---|---|
| Q1 | 15-80 deg | 66 | +25 to +105 km/s | **+65.0 km/s** | `all_positive_q1 = true` |
| Q4 | 280-345 deg | 66 | -105 to -25 km/s | **-65.0 km/s** | `all_negative_q4 = true` |

| Rotation summary | Value |
|---|---|
| Median `V` over `R = 3-8 kpc`, Q1 | **231.7 km/s** |
| Median `V` over `R = 3-8 kpc`, Q4 | **236.7 km/s** |
| Pooled median, `R = 3-8 kpc` | **232.9 km/s** |
| Median `V` over `R = 7-8 kpc` | **240.2 km/s** |
| Keplerian `V_k` at `R_ref = 2.75 kpc` (anchor) | 138.4 km/s |
| Keplerian `V_k` at `R = 7.5 kpc` | **83.8 km/s** |
| Flat-vs-Keplerian excess at `R = 7-8 kpc` | **+156.4 km/s** |
| Reference bins | 8 |

Binned medians (`rotation_curve`, radii from 12 longitude bins across both quadrants):

| R (kpc) | V (km/s) | quadrant | n |
|---|---|---|---|
| 2.13 | 145.0 | Q1 | 6 |
| 2.70 | 143.3 | Q4 | 8 |
| 3.25 | 192.5 | Q1 | 7 |
| 3.80 | 225.0 | Q4 | 7 |
| 4.33 | 227.5 | Q1 | 7 |
| 4.87 | 227.5 | Q4 | 7 |
| 5.41 | 230.0 | Q1 | 7 |
| 5.95 | 232.5 | Q4 | 7 |
| 6.53 | 235.0 | Q1 | 7 |
| 7.08 | 240.0 | Q4 | 7 |
| 7.62 | 240.0 | Q1 | 8 |
| 8.14 | 240.0 | Q4 | 6 |

Inner rise then a plateau near 233 km/s out to the tangent-point horizon `R = R0 = 8.2 kpc`, with
Q1 and Q4 interleaved within a few km/s - the same flat curve on both sides of the Galaxy, derived
only from pinned public 21 cm pixels.

## 5. Served figures (`G4 rc=0`)

`G4` requires each PNG to exist, exceed 20 KiB, have non-uniform pixel content, and be pinned in
`run/preflight/SHA256SUMS`. This site re-imposes the same floors on the served pixels
(`src/tools/milkyway_21cm_vendor.py`: `MIN_BYTES = 20480`, `MIN_STD = 1.0`, `MIN_UNIQUE = 32`).

| Figure | Bytes | Pixels | std | unique levels |
|---|---|---|---|---|
| `fig1_milkyway_allsky_21cm.png` | 601,740 | 1725 x 1875 x 3 | 94.98 | 672 |
| `fig2_galplane_lv_heatmap.png` | 154,681 | 975 x 1875 x 3 | 106.53 | 743 |
| `fig3_galactic_rotation_curve.png` | 123,258 | 1050 x 1425 x 3 | 33.72 | 576 |

![All-sky 21 cm intensity of neutral hydrogen in galactic coordinates, LAB + HI4PI column
densities; the Milky Way disc dominates, with high-velocity cloud complexes off the plane](../assets/pilots/fig1_milkyway_allsky_21cm.png)

![Galactic-plane position-velocity diagram (|b| <= 5 deg, v_LSR -210 to +210 km/s, 10 km/s
channels). Red markers on the positive-velocity edge and blue markers on the negative-velocity
edge are the extracted tangent-point envelope v_term(l) in Q1 and Q4; the ridge at v_LSR ~ 0 is
near-side gas, and the arm tangencies are the excursions beyond the smooth envelope](../assets/pilots/fig2_galplane_lv_heatmap.png)

![Galactic rotation curve from the tangent-point method: binned medians with Q1 open and Q4 filled
markers, shaded span, against the Keplerian reference anchored at R_ref = 2.75 kpc; measured
V ~ 233 km/s flat versus V_k ~ 83.8 km/s at 7.5 kpc](../assets/pilots/fig3_galactic_rotation_curve.png)

## 6. Verification and governance

Source-repo gates (`src/gates.py`, exit 0 = pass; mutants must exit 1 to prove the gate is armed):

| Gate | Contract | rc |
|---|---|---|
| `G1` | all four products present, non-empty, SHA-256 match `run/preflight/SHA256SUMS` | 0 |
| `G2` | FITS HDU shapes, dtype, header keywords, velocity axis derived from headers; receipt `G2_schema.json` drift-free | 0 |
| `G3` | `v_term(l)` envelope: 66 Q1 + 66 Q4 points, all Q1 &gt; 0 and all Q4 &lt; 0, rotation curve + Keplerian excess; receipt drift-free | 0 |
| `G4` | figures exist, &gt; 20 KiB, non-blank, pinned in `SHA256SUMS`; receipt drift-free | 0 |
| `M1` | byte flip inside `LAB_fullvel.fits` -> `G1` must fail | 1 (caught) |
| `M2` | zero `CDELT2` in a scratch header-only cube -> `G2` must fail | 1 (caught) |
| `M3` | inverted `v_LSR` velocity axis on a scratch l-v cube copy -> `G3` must fail | 1 (caught) |
| `M4` | `fig1` replaced by a uniform image -> `G4` must fail | 1 (caught) |

**M3 found a real bug.** The velocity axis of the l-v cube had been assumed to run in a fixed
direction inside `load_lv_cube`. Inverting `v_LSR` on a scratch copy produced a plausible-looking
rotation curve with the quadrants mis-assigned - the kind of error that survives every
"does the file exist" check. `M3` failed as designed, and the fix made the loader take the
velocity axis from the FITS headers (`CTYPE2`/`CDELT2`/`CRVAL2`) rather than a hardcoded step.
`M3` has stayed armed as a regression gate since (`41eac90`: "loader header-driven velocity axis").

**Site-side governance.** `harness/vendor/milkyway_21cm/` holds verbatim copies of
`G2_schema.json`, `G3_rotation_curve.json`, `G4_figures.json`, `SHA256SUMS` and
`download_receipts.json`; `pin.json` pins each vendored file's SHA-256 plus a tree digest over
`run/`, and `fig_manifest.json` pins the three served PNGs twice over - once from the bytes in
`docs/assets/pilots/`, once from `G4` + `SHA256SUMS` in the vendored receipts - so swapping a
picture and re-pinning it is a finding, not a silent edit. `harness/docs_gate.sh` then asserts the
numerals on both pages against those vendored files and runs four negative arms (rotated numeral,
stale figure pin, edited figure bytes, tampered download record), each of which must fail.

**Leak discipline.** Vendored receipts pass the site scrubber (`vendor_scrub.py`), and the gate
refuses any served page or vendored byte containing a host path or internal runtime path.

## 7. Limits and non-claims

* The tangent-point method only probes `R <= R0 = 8.2 kpc`; the outer rotation curve (10-20 kpc)
  needs tracers or recombination lines and is out of scope here.
* Circular-orbit assumption: streaming and non-circular motions near the bar and at arm
  tangencies shift individual `v_term` by tens of km/s. Medians over 66 longitudes per quadrant
  suppress but do not remove them; the Q1/Q4 agreement is the available symmetry check.
* The 5.0 K floor can exclude faint low-|b| outer gas, biasing the outermost bins toward brighter,
  typically nearer material.
* `R0 = 8.2 kpc` and `V0 = 220 km/s` are literature inputs; every `V` and `R` scales with them.
* The Keplerian curve is a *no-mass-outside-R* reference, not a mass model: the +156.4 km/s excess
  states that the disc is not Keplerian beyond a few kpc. Converting that into a dark-matter
  density profile requires assumptions this audit does not make.
* `V` is quantised by the 10 km/s channel width and 2.5 km/s reporting bins; the ~233 km/s plateau
  is flat within that resolution, and slight rise outward should not be over-read.

## 8. Reproduce

```
# audit repo (local-only, commit 41eac90, no remote)
python3 src/fetch_data.py                 # pinned downloads + Range slice + derived l-v cube
python3 src/analyze_21cm.py               # envelope, rotation curve, three PNGs
bash src/run_gates.sh                     # G1 G2 G3 G4 + G4 --check, then M1 M2 M3 M4

# this repo
python3 src/tools/milkyway_21cm_vendor.py --verify-vendor   # pins + figure binding
bash harness/docs_gate.sh                                   # served page + asset + pin gate
```

Credits: Kalberla, Burton, Hartmann, et al. 2005, A&A 440, 775 (LAB HI survey); HI4PI Collaboration
2016, A&A 594, A116. Hosted by NASA LAMBDA, no credentials required.
