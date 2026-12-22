---
layout: default
title: "Exo-IPM Open-Data Audit: Engineering Report (Phase 2)"
description: "Gate-by-gate audit of Gajjar and Brown (2026, ApJ 999:210) against three public archives: 412 pinned entries, gates G1-G8, mutants M1-M4, 33 harness checks, three verdicts (orbital floor CONFIRMED, printed CME priors REJECTED, real-sky sqrt-broadening matched-filter gain REJECTED)."
---

# Exo-IPM Open-Data Audit (Phase 2): Engineering Report

**Track:** <span class="pill">engineering</span> &middot; [plain-English version](../plain-english/seti-exoipm-opendata.html) &middot; Pilot&nbsp;#7 erratum: [engineering](../engineering/seti-plasma.html) / [plain-English](../plain-english/seti-plasma.html) &middot; [Seven Pilot Gallery](../pilots.html) &middot; [governance scaffold repository](https://github.com/spoon-t8i/omp-governance-scaffold)

Auditee: Gajjar &amp; Brown 2026, ApJ 999:210 (doi:10.3847/1538-4357/ae3d33), "Exo-IPM
Scattering as a Hidden Gatekeeper of Narrowband Technosignatures". Phase 2 re-tests the three
claims Pilot&nbsp;#7 left untested on real catalogs, using open data only: no credentials, no
cluster, no fitting to unpublished numbers. Every numeral on this page is read out of a gate
receipt, never hand-typed.

* Audit repository: `seti-exoipm-opendata-audit` (Phase&nbsp;2, standalone, **no git remote** &mdash;
  the pins plus `src/fetch_data.py` are the recovery path). HEAD `d92b5c6`; source pins `@8d56d88`.
* Analytic pilot (Pilot&nbsp;#7): `seti-plasma-broadening-audit` &mdash; local-only, **no git
  remote**, so there is no published repository to link. Verdict `ERRATUM-ISSUED: PHYSICS HOLDS,
  EXTRACTION RETRACTED` at `c823436`, gallery at `b01e4e6`. Its retraction story is served here:
  [engineering report](seti-plasma.html) &middot; [plain-English](../plain-english/seti-plasma.html).

## Provenance and pinned datasets

| dataset | endpoint / selection | rows or files | bytes | pin | gates |
|---|---|---|---|---|---|
| NASA Exoplanet Archive TAP `pscomppars` | 4 sync queries, zero credential | 666 rows | 0.11 MiB | 4 files | G1, G4 |
| SOHO/LASCO CDAW monthly CME table | 364 months, 1996-01..2026-08 + release note | 43,430 parsed / 38,119 width-valid / 1,034 halo | 5.59 MiB | `470dc1dc` | G1, G5 |
| Breakthrough Listen GBT/GUPPI TRAPPIST-1 (DR1) | 2 ON + 1 OFF `.fil`, 65,536 channels, `dnu_chan = 2861.02294921875` Hz, `fch1 = 2251.4634132385254` MHz, `foff = -0.00286102294921875` MHz, `tsamp = 1.073741824` (unit unstated; every gate quantity is dimensionless) | 3 files | 41.3 MiB | per-file in manifest | G1, G7 |
| **total pinned open data** | 412 entries in `run/preflight/SHA256SUMS` |  | **47.0 MiB** | `sums_sha256 = f57a3e82e57324328cae4298befb75e77e5bea3e48e9704e78bf8010fc6c36dd` (`bytes_pinned = 54,414,903`) | G1 |

CDAW availability probe: 368 months expected over 1996-01..2026-08, 364 fetched; declared HTTP 404
gaps `1998-07`, `1998-08`, `1998-09`, `1999-01`. 5,311 LASCO rows carry no converged opening width
and are excluded from the angle KS only, never imputed. Every download is a plain `GET`.

Runtime is CPU-only: `95.9` s wall for the whole timed pass (G1&ndash;G8 plus four mutant arms),
recorded in `run/preflight/times.txt`. Python 3 with numpy 2.4.4, scipy 1.17.1, h5py; poppler
`pdffonts` for printed-form crops; the dual `RTX 5060 Ti` stayed idle because no GPU path exists.

## Findings and verdicts (G2&ndash;G7)

Receipts: `run/receipts/G2_equations.json`, `G3_eq17.json`, `G4_survival.json`, `G5_cme.json`,
`G6_gaussian_mf.json`, `G7_bl_mf.json`.

| gate | quantity | measured | reference | verdict |
|---|---|---|---|---|
| G2 | Eq. (18)/(21)/(22) parity against the pilot `src/audit_core.py` | 48 cells, `max_rel_err = 0.0`; `anchor_hz["R/R*=1@1GHz"] = 948.55` Hz, `anchor_hz["R/R*=5@1GHz"] = 9.217833703489628` Hz | printed unit anchors | PASS (continuity) |
| G3 | Eq. (17) anisotropic-amplification anchor | `bani_f3_r10 = 33.919791838102626` Hz; discriminating alternatives `coef = 0.03` &rarr; `0.03392`, `L_drag = 108 R_sun` &rarr; `11.943`, radial term `+0.4` &rarr; `214.019` | printed `34` Hz | PASS (alternatives span three orders, so a wrong formula cannot hit the anchor) |
| G4 | orbital survival, real catalog vs printed floors | real 25/75 Sun-like/dM blend `77.76` / `59.55` / `64.63` % against printed `70` / `30` / `60` % (deltas `+7.76` / `+29.55` / `+4.63` pp); real M dwarfs alone `94.4` / `75.7` / `81.9` % (median `a/R* = 22.8`, `e = 0.016`, median `46.40` Hz at 1 GHz); real Sun-like hosts `27.7` / `11.0` / `12.8` % (median `a/R* = 94.7`, median `0.074` Hz); convention spread `9.5` pp at the 1 Hz floor and `20.6` pp at the 100 Hz floor | Sec. 6.3, Table 1, Figs. 10&ndash;11 | CONFIRMED as a floor; convention-bound; essentially absent as a gate for Sun-like hosts |
| G4 | TRAPPIST-1 case study (Sec. 7.2) | 7 planets, median `a/R* = 52.9`, `e = 0.006`, median `9.99` Hz at 1 GHz, `93.5` / `50.0` / `60.2` % | illustrative, n = 7 | behaves like the dM average, not an extreme |
| G5 | CME speed prior (Eq. 17 inputs) | `V_CME`, n = 43,430: KS `D = 0.638` (`p` underflow) against printed `Weibull(k=2, 80&ndash;2300 km/s)`; refit `k = 1.715`, `lambda = 427.9 km/s` gives `D = 0.090`. Median `320` vs printed `977` km/s; p99 `1245` vs `2192` | Sec. 3.1 / 6.2 | printed speed prior REJECTED across the whole distribution, not one tail |
| G5 | CME opening-angle prior | `Omega_CME`, n = 38,119: KS `D = 0.145` naive, `D = 0.124` against refit `log-normal(mu=3.551, sd=0.842)`; printed band `10&ndash;180` deg | Sec. 3.1 / 6.2 | printed width prior REJECTED |
| G5 | high-broadening tail | LASCO draws max `B_ani = 136.7` Hz vs parametric `76.4` Hz; fraction above `1e3` Hz `0.0035` % vs `0.0000` % | printed `B_ani` up to `1e3` Hz | parametric priors are conservative in exactly the direction the survival tail cares about |
| G5 | encounter covering fraction | spherical-cap covering fraction `8.83824934570143` % empirical vs `5.931880966445076` % parametric (`1.489957299496877`x) | printed "below `3` %" ceiling | NOT A VERDICT &mdash; the printed number also folds in duty cycle and `L_drag = 0.5` au, which this gate does not model |
| G6 | peak-loss law, white Gaussian control | printed retention at `r = 10` is exactly `(2/pi) arctan(0.1) = 0.06345103486110715`; measured/printed ratios `1.682`, `15.397`, `137.828`, `4.620`, `45.372` against support-corrected predictions with rel err `-0.142`, `-0.003`, `0.000`, `-0.034`, `-0.000` | Sec. 2.1 | CONFIRMED (analytic identity plus discrete filter) |
| G6 | matched-filter recovery, white Gaussian control | gain exponent `0.5823370228493374` fitted over `r = 3..30`; gains `1.50` / `3.35` / `5.72` / `9.08` at `r = 3` / `10` / `30` / `100` against the receipt's `ideal_gain` `1.54` / `2.80` / `4.85` / `8.85` (plain `sqrt(r+1)` would be `2.00` / `3.32` / `5.57` / `10.05`); width-blind control gain `1.004` at `r = 30` | `sqrt(dnu_sb)` recovery claim | CONFIRMED in white noise; the recovery is width awareness, not extra degrees of freedom |
| G7 | same statistic on real sky | gain exponent `0.225` and `0.188` ( = `0.39` and `0.32` of the Gaussian exponent `0.5823`); gain at `r = 30` of `1.84` and `1.50` ( = `0.32` and `0.26` of the Gaussian gain `5.72`); `S_min(r=30)` needs `9.6`x and `10.8`x more injected signal; threshold inflation `3.30`x and `4.02`x; held-out FAR `0.35` % and `1.04` %; null p99.5 `1.34` and `1.48` sigma; RFI-flagged windows `0.39` % and `0.78` % (64 windows, 0 dropped); on/off sigma `0.75` and `2.70` | Sec. 2.1 / 7.2 | REJECTED on a real RFI-limited sky &mdash; genuine sensitivity loss, not a mis-calibrated statistic |
| G7 | width-aware crossover (new measurable, unstated in the paper) | stationary-template (`ndot = 0`) gain `0.67` / `0.61` at `r = 0` / `1`, then `1.10` / `1.59` / `1.84` at `r = 3` / `10` / `30` (file 2: `0.68` / `0.68`, `0.97` / `1.27` / `1.50`) | paper treats `sqrt(r)` as the gain law | the width-aware bank **loses** at `r &lt;= 1`, crossing over between `r ~ 3` and `r ~ 10`; a broadening-only bank costs sensitivity on the narrowest candidates |
| G7 | drift versus broadening | at the largest drift rate tested the width-aware bank needs `4.62`x (Gaussian) and up to `3.42`x (real sky) more injected signal than the stationary filter | Sec. 7.2 | `S_min(nu_dot, dnu_sb)` is a surface; the two are not interchangeable |

**Units caveat.** `r = dnu_sb / dnu_chan` is dimensionless in GUPPI channels (`dnu_chan = 2861.02`
Hz, half-width cap `256` channels, drift cap `0.500` channels per sample). The real-sky arm measures
detector physics in channel units; it is not a replay of the paper's 1&ndash;100 Hz absolute regime,
which no public GUPPI file reaches.

![Recovery gain against broadening width at `ndot = 0`. Left: the white Gaussian control tracks the printed `sqrt(r+1)` asymptote, fitted exponent `0.582` per decade of `r`, while both real GUPPI ON files rise far more slowly (`0.225` and `0.188`). Right: real-sky gain divided by the Gaussian gain at the same `r` - below `1.0` for `r <= 1`, where the width-aware bank loses to a stationary narrow template, and `0.26`-`0.32` by `r = 30`](../assets/pilots/fig_exoipm_gain_vs_r.png)

## Printed-form governance (G8, and the site gate)

The retraction we wrote about in Pilot&nbsp;#7 was an extraction failure, not a physics failure, so
both repositories now treat the printed form as a governed artifact:

* G8 scorecard: `13` claims &mdash; `9` verified `agreement: true`, each backed by a 400-dpi crop of
  the printed equation, that crop's SHA-256, a named human visual verifier and a printed anchor;
  `4` carried as `agreement: null` and never bound to a numeric assertion (one of them is the
  erratum record); `0` contradictions.
* The retracted reading: our PDF extraction dropped the Symbol-font `pi` and linearised the raised
  numerator, turning `arctan(W0/dnu_sb)` into `arctan(W0)/dnu_sb`. The printed form is confirmed as
  `arctan(W0/dnu_sb)` &mdash; the identity `(2/pi) arctan(x) = 1 - (2/pi) arctan(1/x)` verified with
  numpy and scipy (`np.vectorize(np.math.arctan)`), which is also exactly the `0.06345` anchor in G6.
* `src/tools/printed_form_check.py` exits `0` on the live claim set; staging an `agreement: false`
  claim with no printed-form block makes it exit `7`, and the M3 mutant arm reports that as caught.
* Site side: `harness/docs_gate.sh` publishes nothing on a broken internal link, a missing figure, or
  an image path outside the repository (`src/tools/check_docs_assets.py`), and
  `src/tools/vendor_scrub.py` exits `7` when a machine-local path or username appears in any published
  artifact &mdash; with a negative control that plants one and requires exit `7`.
* The figure on this page is not a hand-made file: `src/tools/make_exoipm_figure.py` renders it from
  two vendored `GUPPI` matched-filter receipts (`harness/vendor/exoipm_phase2/`) and pins three things
  at once &mdash; the receipt bytes, the canonical JSON of the numbers actually drawn, and the served
  PNG bytes. `--check` rasterizes nothing, so grading it never depends on the machine's fonts. Three
  site mutant arms prove each refusal bites: `--mutant-figure-byte-exoipm` flips one byte of the
  served PNG (`FIG-STALE-PIXELS`), `--mutant-figure-data-exoipm` moves a drawn gain `2%` and then
  re-vendors honestly, so hashes and the pin tree digest stay true while only the drawn-number pin
  fires (`FIG-STALE-DATA`), and `--mutant-pin-stale-exoipm` rewrites the pin's tree digest
  (`PIN-STALE`). `--mutant-fact-drift-exoipm` moves the fitted exponent quoted above away from the
  value the receipt yields, which no pixel check can see.

## Gate and mutant ledger

Two-sided control: the positive arm must pass, and a planted bug must fail it.

| arm | target | planted bug | caught by | wall s |
|---|---|---|---|---|
| M1 | G1 pins | edited a raw TAP CSV in place | `GATE-G1 DIGEST: data/raw/tap/d1a_m_all.csv`, rc `1` | `0.15` |
| M2 | G6 matched filter | flattened the gain exponent | `GATE-G6 EXPONENT: gauss gain exponent 0.000 outside (0.25, 0.75)`, rc `1` | `24.30` |
| M3 | G8 printed form | `agreement: false` claim with no printed-form block | `MUTANT-M3 caught (gate rc=1)`, rc `1` | `0.14` |
| M4 | G3 Eq. (17) | removed the CME enhancement | `GATE-G3 NO-ENHANCEMENT: CME factor 1.13 &lt; 10x`, rc `1` | `0.09` |

Positive arms (`run/preflight/times.txt`, all rc `0`): G1 `0.15` s, G2 `0.25` s, G3 `0.13` s,
G4 `2.80` s, G5 `1.05` s, G6 `59.00` s, G7 `7.69` s, G8 `0.18` s; total pass `95.9` s.
`harness/audit_harness.py`: `33` checks, rc `0`, negative controls included. Failure policy: no
silent fallbacks &mdash; each gate prints `GATE &lt;id&gt; OK` or raises.

## Scope limits and non-verdicts

* CME encounter probability is **not** adjudicated: the open catalog gives covering fraction only.
* Absolute-Hz survival on the real sky is out of scope (GUPPI channel width, above).
* Catalog `e` and `a/R*` are single-epoch; RV-detected high-eccentricity giants are
  over-represented in the Sun-like cohort.
* TRAPPIST-1 has 7 catalog planets: illustrative case study, not statistics.
* The audit repository has no remote, so `run/preflight/SHA256SUMS` plus `src/fetch_data.py` are the
  recovery path if the blobs are lost.

---

**Read next:** [plain-English version of this audit](../plain-english/seti-exoipm-opendata.html)
&middot; [Pilot&nbsp;#7 engineering report](../engineering/seti-plasma.html) &middot;
[how mutant gates work](../mutant-gates.html) &middot; [gate contracts](../gate-contracts.html)
&middot; [Projects](../projects.html) &middot;
[repository](https://github.com/spoon-t8i/omp-governance-scaffold)
