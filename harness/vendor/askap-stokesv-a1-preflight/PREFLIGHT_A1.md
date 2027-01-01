# PREFLIGHT_A1 -- ASKAP Stokes-V Leads Multi-Wavelength Audit (Module A1-PREFLIGHT)

Generated: 2027-01-01T01:55:53.359568Z  
Status: **PREFLIGHT ONLY -- no engine scoring executed, no verdicts (LEAD_NOT_VERDICT).** Human review gate follows this document.

## 1. Scope and deviation record

Task: complete unit-of-analysis/epoch audit, staged external acquisition with frozen-query provenance, null model frozen before result inspection, and forensics for the 30 Tier-1 ASKAP Stokes-V leads.

**Deviation (documented, not silently patched): acquisition incidents.** The GEA TAP service desynced its own TAP/BINARY2 encoding on all 30 original Gaia cone responses (4250 real records, truncated payload tails): the sentinel `***@***@***@` appears mid-array, the array length mismatches the declared nrows, the stream ends inside a data row, and astropy's own VOTable parser fails on the same bytes -- a server-side encoding bug, not a decode choice, so no decoder was "repaired". Recovery was a content-level fix: re-issued the byte-identical frozen ADQL with `format=csv` (30/30 OK; 5388 rows; same rows plus 3 columns the BINARY2 stream truncated). The superseded `.vo` files are KEPT as outage evidence and loaders prefer `.csv`. Separately, Gaia intermittently returned HTTP 503 HTML queue-full pages as 200-ok bodies; the runner detects markup-not-csv at parse time and retries (per-query retry notes in the receipt), so no lead carries a silently-truncated or HTML-based cone.

**Deviation (documented, not silently patched):** the task text asserted the 30-lead table exists in this repo (`askap-gaia-dr4-120ly-anomaly-audit`). Verified: it does not (no CSV in `data/` or `run/` contains it, and this repo's only run artifacts are M0 scaffolding). The canonical universe is the frozen table in the sibling repo `askap-racs-multiband-stokesv-audit` (221 vetted rows, exactly 30 Tier-1: 27 TIER-1-PULSAR-CANDIDATE + 3 TIER-1-STELLAR-COHERENT; 107 TIER-2 and 84 VETTED-OUT reported separately and never re-derived). Frozen inputs are read **in place** (read-only) and SHA-pinned:

| frozen input | repo | sha256 |
|---|---|---|
| `$HOME/Projects/askap-racs-multiband-stokesv-audit/run/receipts/m4_vetted_candidates.csv` | multiband | `bc849ffea37ee718...` |
| `$HOME/Projects/askap-racs-multiband-stokesv-audit/run/receipts/m4_vetting_receipt.json` | multiband | `9aa8741b64aa2f20...` |
| `$HOME/Projects/askap-racs-multiband-stokesv-audit/run/receipts/m2_multiband_matches.csv` | multiband | `ce143c090fc59c9f...` |
| `$HOME/Projects/askap-racs-multiband-stokesv-audit/run/receipts/m3_spectral_table.csv` | multiband | `b26ca8016cb2566a...` |
| `$HOME/Projects/askap-racs-low2-stokesv-audit/data/racs_low2/racs_low2_v_v01.csv` | low2 | `74528235bf8dddd8...` |

## 2. Evidence-plane census (four planes, never one score)

Full per-lead census: `run/preflight/a1_census_full.csv` (30 rows). Plane summary:

| plane | class | count |
|---|---|---|
| POSITIONAL_ASSOCIATION | NEARBY_NOT_ASSOCIATED | 6 |
| POSITIONAL_ASSOCIATION | MATCHED | 24 |
| POSITIONAL_ASSOCIATION | RUWE>=1.4 (diagnostic flag only) | 3 |
| MULTIWAVELENGTH (ZTF) | UNKNOWN_COVERAGE_EMPTY_CONE | 21 |
| MULTIWAVELENGTH (ZTF) | ZTF_OBSERVED_NOT_DETECTED | 7 |
| MULTIWAVELENGTH (ZTF) | ZTF_MATCHED | 2 |
| MULTIWAVELENGTH (TESS) | UNKNOWN_COVERAGE (service outage, see 3) | 30 |
| MULTIWAVELENGTH (X-ray) | UNKNOWN_COVERAGE (service outage, see 3) | 30 |
| MULTIWAVELENGTH (TIC) | UNKNOWN_COVERAGE (service outage, see 3) | 30 |
| RADIO_INSTRUMENTAL | LEAKAGE_UNCALIBRATED | 30 |
| RADIO_INSTRUMENTAL | FREQ_CONFIG_UNRECEIPTED | 30 |
| CHANCE-ALIGNMENT | CHANCE_PLAUSIBLE | 21 |
| CHANCE-ALIGNMENT | CHANCE_UNLIKELY_AT_5PCT | 9 |

### 2.1 Unit-of-analysis finding

30 Tier-1 rows = 30 distinct detections (distinct names/positions/epochs; min pair separation 0.2957 arcsec), but **26 distinct astrophysical entities**: four known pulsars were detected in two independent sbids each and entered Tier-1 twice. Independent detections are a repeatability asset, **not** independent leads:

| a | a_sbid | a_assoc | b | b_sbid | sep_arcsec |
|---|---|---|---|---|---|
| 115 | 39320 | PSR B1451-68 | 114 | 39319 | 0.296 |
| 105 | 39173 | PSR B1323-58 | 106 | 39172 | 1.096 |
| 131 | 41143 | PSR B1727-47 | 132 | 39143 | 1.219 |
| 102 | 39212 | PSR B1240-64 | 103 | 39172 | 1.693 |

The census retains all 30 detection rows (declared unit of analysis) with `entity_key`/`entity_n` columns; any downstream rate statistic must weight by entity.

### 2.2 Epoch coverage

All 30 leads carry `scan_start_mjd` (MJD, single-observation scan start) and a derived ISO-8601 UTC stamp; missing: 0/30, e_ra/e_dec missing: 0/30. Gaia DR3 mean epoch is J2016.0 (ref_epoch per source in staged cones); ASKAP epochs here are ~2022-2024 -> proper motion must be propagated before any cross-match claim (see 2.3).

### 2.3 Propagated astrometry (positional plane)

Counterpart = nearest staged Gaia DR3 source in 60-arcsec cone, propagated from its `ref_epoch` to the lead's ASKAP epoch with the low2 Module-5 law (`ra + pmra*dt/(3.6e6*cos(dec))`, `pmra = pm_alpha_cos_dec`), matched at 2 arcsec. sigma along the offset uses PM errors + pmra_pmdec_corr + RACS 10.8-mas position errors; **full RA/Dec positional covariance was refused by the TAP service** (documented in receipt), so sigma is a lower bound -- stated, not hidden:

| low_id | low2_name | gaia_status | gaia_min_raw_sep_arcsec | gaia_delta_sep_prop_arcsec | sigma_delta_mas_along | dt_jy | pmra_mas_yr | pmdec_mas_yr | ruwe | ruwe_flag |
|---|---|---|---|---|---|---|---|---|---|---|
| 85 | RACS-LOW2 J073832.1-404240 | NEARBY_NOT_ASSOCIATED | 8.8213 | 2.4503 | 10.8 | 6.2778 |  |  |  |  |
| 91 | RACS-LOW2 J083721.0-413515 | NEARBY_NOT_ASSOCIATED | 14.6803 | 4.0779 | 18.0 | 6.2779 |  |  |  |  |
| 115 | RACS-LOW2 J145559.8-684339 | MATCHED | 0.7187 | 0.1917 | 17.929 | 6.2784 | -8.017669493213472 | -5.101788704239267 | 1.1762582 |  |
| 9 | RACS-LOW2 J013906.5-175647 | MATCHED | 19.0001 | 0.3845 | 21.824 | 6.2853 | 3178.6942575748953 | 584.0613350385156 | 10.453167 | RUWE_GE_1.4_DIAGNOSTIC |
| 118 | RACS-LOW2 J160052.9-504421 | MATCHED | 5.506 | 1.5371 | 22.163 | 6.2788 | -6.3587449570796375 | -8.22946170304151 | 1.0223788 |  |
| 114 | RACS-LOW2 J145559.9-684339 | MATCHED | 0.7678 | 0.2116 | 22.062 | 6.2784 | -8.017669493213472 | -5.101788704239267 | 1.1762582 |  |
| 102 | RACS-LOW2 J124317.1-642324 | MATCHED | 1.5119 | 0.4156 | 18.078 | 6.2727 | -2.061089773837968 | -1.4153339358455195 | 0.9656065 |  |
| 131 | RACS-LOW2 J173142.2-474438 | MATCHED | 1.6704 | 0.4499 | 22.373 | 6.4127 | -5.091116764111003 | -7.779808316650325 | 0.9914374 |  |
| 103 | RACS-LOW2 J124317.3-642324 | MATCHED | 1.5573 | 0.4315 | 33.336 | 6.2701 | -2.061089773837968 | -1.4153339358455195 | 0.9656065 |  |
| 107 | RACS-LOW2 J132717.5-622245 | MATCHED | 4.5784 | 1.2838 | 49.243 | 6.2701 | -6.485855366348292 | -2.357124817078712 | 1.0220889 |  |
| 52 | RACS-LOW2 J155834.7-244955 | MATCHED | 1.5901 | 0.3942 | 75.217 | 6.2758 | -12.451391620038578 | -24.58212143052029 | 1.0654656 |  |
| 125 | RACS-LOW2 J165148.7-424611 | MATCHED | 3.6051 | 0.9898 | 35.818 | 6.2706 | -4.770092131032957 | -7.46730519688955 | 1.0216178 |  |
| 132 | RACS-LOW2 J173142.2-474439 | MATCHED | 2.5018 | 0.6789 | 23.894 | 6.2678 | -5.091116764111003 | -7.779808316650325 | 0.9914374 |  |
| 113 | RACS-LOW2 J145332.7-641319 | MATCHED | 5.0327 | 1.4079 | 35.356 | 6.2866 | -6.9770503980962655 | -4.643862282701656 | 1.0109622 |  |
| 111 | RACS-LOW2 J135958.2-603807 | MATCHED | 5.0381 | 1.4096 | 54.658 | 6.2729 | -4.090066952598703 | -4.1499309946236504 | 1.0845213 |  |
| 100 | RACS-LOW2 J115715.2-622450 | MATCHED | 1.6512 | 0.4474 | 44.29 | 6.2099 | -6.908001624601206 | -1.2431642199648467 | 0.93633944 |  |
| 163 | RACS-LOW2 J194653.1+180542 | MATCHED | 1.5255 | 0.4313 | 40.515 | 6.2298 | -0.9627150064225279 | -4.538618388201906 | 1.0912377 |  |
| 87 | RACS-LOW2 J074248.9-282244 | NEARBY_NOT_ASSOCIATED | 8.3758 | 2.3266 | 36.952 | 6.2751 |  |  |  |  |
| 105 | RACS-LOW2 J132658.4-585929 | MATCHED | 1.3148 | 0.3652 | 46.257 | 6.2701 |  |  |  |  |
| 12 | RACS-LOW2 J041412.9+281212 | MATCHED | 0.7686 | 0.2625 | 255.52 | 6.34 | 6.540278954972209 | -27.792049912722085 | 7.526265 | RUWE_GE_1.4_DIAGNOSTIC |
| 101 | RACS-LOW2 J122422.2-640754 | MATCHED | 5.5757 | 1.5384 | 58.958 | 6.2727 | -6.217819277901719 | 0.8171487663325404 | 0.98064685 |  |
| 164 | RACS-LOW2 J194825.0+354010 | MATCHED | 1.9395 | 0.5339 | 70.655 | 6.219 | -2.099119409789512 | -2.739870402387795 | 0.98226804 |  |
| 83 | RACS-LOW2 J063049.2-283444 | NEARBY_NOT_ASSOCIATED | 11.7464 | 3.2611 | 41.509 | 6.2831 | 0.1656022757051761 | 1.7255522581895857 | 1.0206039 |  |
| 76 | RACS-LOW2 J053630.8-754354 | NEARBY_NOT_ASSOCIATED | 9.9434 | 2.7945 | 52.244 | 6.3293 | 6.156315903692507 | 21.740792758437763 | 1.030857 |  |
| 106 | RACS-LOW2 J132658.3-585930 | MATCHED | 1.4795 | 0.411 | 61.563 | 6.2701 |  |  |  |  |
| 110 | RACS-LOW2 J135655.3-623006 | MATCHED | 3.6462 | 1.0109 | 60.139 | 6.2729 | -12.90300418600781 | -4.571270394536779 | 1.7992427 | RUWE_GE_1.4_DIAGNOSTIC |
| 89 | RACS-LOW2 J082651.6+263720 | NEARBY_NOT_ASSOCIATED | 45.8969 | 12.7488 | 58.525 | 6.2287 | -1.0264981560214164 | -1.6299793233243982 | 1.0521019 |  |
| 73 | RACS-LOW2 J043715.9-471508 | MATCHED | 0.8641 | 0.4571 | 13.146 | 6.2993 | 121.64554022827309 | -70.69711407936788 | 0.96312565 |  |
| 166 | RACS-LOW2 J202237.1+285422 | MATCHED | 3.7194 | 1.024 | 168.952 | 6.2245 | -1.85526936390063 | -5.192890931041232 | 1.0465345 |  |
| 11 | RACS-LOW2 J033647.2+003512 | MATCHED | 0.8712 | 0.2405 | 39.576 | 6.28 | -32.24644685060421 | -162.07324102056575 | 1.0047399 |  |


## 3. External acquisition: frozen queries, failure evidence, coverage

Full provenance: `run/preflight/download_receipts_a1.json` -- 310 receipt records over 270 unique frozen query_ids, each with exact ADQL/URL, radii, ISO-UTC request window, service, HTTP status, retries, sha256 of the raw response, bytes, and a status class. The log is append-only (repair/refetch history preserved); the NEWEST record per query_id is authoritative and is what the table below counts. Raw responses staged under `data/staging_a1/` (never `data/raw/`).

| plane | service | queries | status |
|---|---|---|---|
| MULTIWAVELENGTH_CORROBORATION | heasarc_w3browse,irsa_tap,mast_invoke,vizier_nph_votable | 240 | {'EMPTY_RESULT': 21, 'FROZEN_QUERY_SERVICE_UNREACHABLE': 210, 'OK': 9} |
| POSITIONAL_ASSOCIATION | gaia_gea_tap | 30 | {'OK': 30} |

### Service outage evidence (no fabricated coverage)

- **gaia_gea_tap** (https://gea.esac.esa.int/tap-server/tap/sync): probe 2027-01-01T01:52:33.484362Z -> HTTP `503` HTTP 503: <html>
<head>
<meta http-equiv="Content-Type" content="text/html; charset=UTF-8" />
<style type="text/css">
body { background-color: white; color: black; }
h2 { font-weight: bold; font-variant: small- final coverage: 30 frozen query_ids -> {'OK': 30} -- NO UNKNOWN_COVERAGE from this service. Version evidence: Gaia DR3 via GEA TAP (gaiadr3 schema; DR3 released 2020-06-13; solution id in staged solution_id column)
- **irsa_tap** (https://irsa.ipac.caltech.edu/TAP/sync): probe 2027-01-01T01:52:42.824202Z -> HTTP `200`  final coverage: 30 frozen query_ids -> {'EMPTY_RESULT': 21, 'OK': 9} -- NO UNKNOWN_COVERAGE from this service. Version evidence: IRSA TAP; ZTF DR24 object table ztf.ztf_objects_dr24 (schema-verified via tap_schema.columns)
- **vizier_nph_votable** (https://vizier.cds.unistra.fr/viz-bin/nph-votable): probe 2027-01-01T01:45:29.782454Z -> HTTP `404` HTTP 404: <!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="robots" content="noindex, nofollow">
  <meta name= final coverage: 150 frozen query_ids -> {'FROZEN_QUERY_SERVICE_UNREACHABLE': 150} -- 150 query_ids still failing, contributing UNKNOWN_COVERAGE (see 2). Version evidence: VizieR: II/355/tic (TIC v8), II/341/tgcc3part1 (TGSS3), J/ApJS..129..293/table1 (2RHWL), II/302/rosat (ROSAT PSPC), 1RSPPSC (eRASS1)
- **mast_invoke** (https://mast.stsci.edu/api/v0/invoke): probe 2027-01-01T01:45:40.628233Z -> HTTP `500` HTTP 500: Request failed.  If this problem persists, please notify archive[at]stsci.edu. final coverage: 30 frozen query_ids -> {'FROZEN_QUERY_SERVICE_UNREACHABLE': 30} -- 30 query_ids still failing, contributing UNKNOWN_COVERAGE (see 2). Version evidence: MAST TESS sector catalog (columns SCHEMA_UNVERIFIED while service down)
- **erosita_maven_tap** (https://maven.iacg.de/tap/sync): probe 2027-01-01T01:45:51.770841Z -> HTTP `0` URLError: <urlopen error [Errno -2] Name or service not known> no standalone frozen query_ids attributed to this service (X-ray queries carry the combined heasarc/irsa/mast/vizier service tag); an unreachable host here still means UNKNOWN_COVERAGE for the X-ray/TIC planes. Version evidence: eROSITA eRASS1 1RSPPSC (SCHEMA_UNVERIFIED; host unreachable)
- **heasarc_w3browse** (https://heasarc.gsfc.nasa.gov/cgi-bin/W3Browse/w3query2.pl): probe 2027-01-01T01:45:58.465835Z -> HTTP `404` HTTP 404: <!DOCTYPE HTML PUBLIC "-//W3C//DTD HTML 4.01 Transitional//EN">
<html>
<head>
<title>HEASARC: Status Code 404 Dynamic Web Page</title>
<!--
	This defines the general header, closes <head>, and starts  final coverage: 30 frozen query_ids -> {'FROZEN_QUERY_SERVICE_UNREACHABLE': 30} -- 30 query_ids still failing, contributing UNKNOWN_COVERAGE (see 2). Version evidence: HEASARC W3Browse X-ray catalogs (2RXF/1RXS); host 404 during run

Consequence classes (explicit): TESS, X-ray (eROSITA/2RHW/3RHW/ROSAT), TIC = **UNKNOWN_COVERAGE** for all 30 leads -- these services were unreachable at 2027-01-01T01:42:02.620116Z UTC with the evidence above; the exact ADQL that WOULD run is frozen in the receipt so a later session can replay it verbatim. UNKNOWN_COVERAGE is not OBSERVED_NOT_DETECTED and never counted against a lead.

ZTF `OBSERVED_NOT_DETECTED` is only asserted where >=1 catalogued object proves the field was observed, with the empirical detection floor (faintest catalogued maxmag in the same cone) recorded per lead; catalog absence alone was never treated as disproof.

## 4. Null model (frozen BEFORE results inspection)

Spec: `run/preflight/a1_null_model_spec.json`, sha256 `5f67223bc0d97e95...`, frozen 2026-12-31T23:06:59Z (runner re-verifies the sha and refuses on drift). Controls: 1000 uniform-random points per lead in the annulus r_excl=max(3*sigma_1sigma,2")..60", i.e. inside each lead's own staged Gaia cone, preserving Galactic latitude and local crowding; controls near other leads rejected; per-lead deterministic RNG; Wilson 95% CI. Placement sensitivity swept over r_assoc x sigma-mult x R_max -- spread:

| cell | mean f_i | median | min | max |
|---|---|---|---|---|
| assoc1.0_mult2.0_R30.0 | 0.0472 | 0.036 | 0.0 | 0.134 |
| assoc1.0_mult2.0_R60.0 | 0.0502 | 0.045 | 0.0 | 0.125 |
| assoc1.0_mult3.0_R30.0 | 0.0472 | 0.036 | 0.0 | 0.134 |
| assoc1.0_mult3.0_R60.0 | 0.0502 | 0.045 | 0.0 | 0.125 |
| assoc1.0_mult5.0_R30.0 | 0.0472 | 0.036 | 0.0 | 0.134 |
| assoc1.0_mult5.0_R60.0 | 0.0502 | 0.045 | 0.0 | 0.125 |
| assoc2.0_mult2.0_R30.0 | 0.1736 | 0.156 | 0.0 | 0.431 |
| assoc2.0_mult2.0_R60.0 | 0.1742 | 0.168 | 0.0 | 0.438 |
| assoc2.0_mult3.0_R30.0 | 0.1736 | 0.156 | 0.0 | 0.431 |
| assoc2.0_mult3.0_R60.0 | 0.1742 | 0.168 | 0.0 | 0.438 |
| assoc2.0_mult5.0_R30.0 | 0.1736 | 0.156 | 0.0 | 0.431 |
| assoc2.0_mult5.0_R60.0 | 0.1742 | 0.168 | 0.0 | 0.438 |
| assoc3.0_mult2.0_R30.0 | 0.3259 | 0.3 | 0.0 | 0.727 |
| assoc3.0_mult2.0_R60.0 | 0.3193 | 0.337 | 0.003 | 0.716 |
| assoc3.0_mult3.0_R30.0 | 0.3259 | 0.3 | 0.0 | 0.727 |
| assoc3.0_mult3.0_R60.0 | 0.3193 | 0.337 | 0.003 | 0.716 |
| assoc3.0_mult5.0_R30.0 | 0.3259 | 0.3 | 0.0 | 0.727 |
| assoc3.0_mult5.0_R60.0 | 0.3193 | 0.337 | 0.003 | 0.716 |

Headline (frozen cell: r_excl=3sigma/2", r_assoc=2", R=60"): median chance rate f_i = **0.1615** (range 0.0-0.438). Interpretation: the median lead's field has a 16% chance probability that a random ASKAP-grade position lands within 2 arcsec of *some* Gaia source (per-lead 0-44%, scaling with crowding) -- a 2-arcsec association at a crowded position is not by itself strong evidence; the per-lead table (`observed_vs_chance_flag`) flags leads whose match could plausibly be chance.

Semantics note: `observed_min_sep_arcsec`/`observed_match_2as` here use the RAW (un-propagated) Gaia catalogue positions so the chance model depends only on catalogue geometry; the association decision in 2.3 (`gaia_prop_status`) uses the PM-propagated position at the ASKAP epoch, so the two classifications can differ (e.g. low_id 132: raw 2.50" vs propagated 0.68").

| low_id | observed_min_sep_arcsec | observed_match_2as | f_i_chance_2as | crowding_30arcsec |
|---|---|---|---|---|
| 85 | 8.8213 | False | 0.057 | 11 |
| 91 | 14.6803 | False | 0.048 | 12 |
| 115 | 0.7187 | True | 0.183 | 44 |
| 9 | 19.0001 | False | 0.001 | 3 |
| 118 | 5.506 | False | 0.151 | 36 |
| 114 | 0.7678 | True | 0.168 | 46 |
| 102 | 1.5119 | True | 0.336 | 92 |
| 131 | 1.6704 | True | 0.293 | 81 |
| 103 | 1.5573 | True | 0.341 | 90 |
| 107 | 4.5784 | False | 0.246 | 64 |
| 52 | 1.5901 | True | 0.037 | 8 |
| 125 | 3.6051 | False | 0.066 | 24 |
| 132 | 2.5018 | False | 0.306 | 80 |
| 113 | 5.0327 | False | 0.319 | 77 |
| 111 | 5.0381 | False | 0.17 | 35 |
| 100 | 1.6512 | True | 0.438 | 113 |
| 163 | 1.5255 | True | 0.293 | 85 |
| 87 | 8.3758 | False | 0.101 | 20 |
| 105 | 1.3148 | True | 0.412 | 120 |
| 12 | 0.7686 | True | 0.0 | 2 |
| 101 | 5.5757 | False | 0.271 | 69 |
| 164 | 1.9395 | True | 0.228 | 54 |
| 83 | 11.7464 | False | 0.025 | 4 |
| 76 | 9.9434 | False | 0.028 | 8 |
| 106 | 1.4795 | True | 0.382 | 123 |
| 110 | 3.6462 | False | 0.151 | 25 |
| 89 | 45.8969 | False | 0.001 | 0 |
| 73 | 0.8641 | True | 0.009 | 3 |
| 166 | 3.7194 | False | 0.155 | 39 |
| 11 | 0.8712 | True | 0.009 | 3 |


## 5. Leakage-calibration forensics (RADIO_INSTRUMENTAL plane)

Per the module constraint, |V|/I 0.1-1% is an **exploratory reference only**. The frozen tables contain **no observation-specific V-leakage calibration product** (grep of low2 PREREG/README: only the external 0.5-1% prior and an empirical `abs_peak_vi_over_leakage_proxy` in Jy/beam) and **no frequency/bandwidth config** receipt -> every lead is `LEAKAGE_UNCALIBRATED` and frequency-provenance `FREQ_CONFIG_UNRECEIPTED`. No lead may claim a passed leakage floor. Full table: `run/preflight/a1_leakage_forensics.csv`.

| low_id | name | sbid | noise_v_jy_beam | vi_ratio_exploratory_only | leakage_proxy_jy_beam | leakage_over_noise_v | class |
|---|---|---|---|---|---|---|---|
| 85 | RACS-LOW2 J073832.1-404240 | 39307 | 0.246 | 0.040745 | 1.459245357 | 5.932 | LEAKAGE_UNCALIBRATED |
| 91 | RACS-LOW2 J083721.0-413515 | 39309 | 0.275 | -0.185459 | 2.962021565 | 10.771 | LEAKAGE_UNCALIBRATED |
| 115 | RACS-LOW2 J145559.8-684339 | 39320 | 0.157 | -0.024572 | 1.020180449 | 6.498 | LEAKAGE_UNCALIBRATED |
| 9 | RACS-LOW2 J013906.5-175647 | 39440 | 0.14 | 0.407132 | 0.6523794538 | 4.66 | LEAKAGE_UNCALIBRATED |
| 118 | RACS-LOW2 J160052.9-504421 | 39323 | 0.213 | -0.241943 | 0.4004444069 | 1.88 | LEAKAGE_UNCALIBRATED |
| 114 | RACS-LOW2 J145559.9-684339 | 39319 | 0.168 | -0.021198 | 0.9812018796 | 5.84 | LEAKAGE_UNCALIBRATED |
| 102 | RACS-LOW2 J124317.1-642324 | 39212 | 0.204 | -0.057889 | 0.9467820789 | 4.641 | LEAKAGE_UNCALIBRATED |
| 131 | RACS-LOW2 J173142.2-474438 | 41143 | 0.276 | -0.050313 | 4.073638576 | 14.76 | LEAKAGE_UNCALIBRATED |
| 103 | RACS-LOW2 J124317.3-642324 | 39172 | 0.385 | -0.073054 | 5.986879869 | 15.55 | LEAKAGE_UNCALIBRATED |
| 107 | RACS-LOW2 J132717.5-622245 | 39172 | 0.175 | -0.051914 | 0.5469111741 | 3.125 | LEAKAGE_UNCALIBRATED |
| 52 | RACS-LOW2 J155834.7-244955 | 39257 | 0.173 | 0.714301 | 0.7735220874 | 4.471 | LEAKAGE_UNCALIBRATED |
| 125 | RACS-LOW2 J165148.7-424611 | 39181 | 0.223 | 0.09967 | 0.7250929263 | 3.252 | LEAKAGE_UNCALIBRATED |
| 132 | RACS-LOW2 J173142.2-474439 | 39143 | 0.255 | -0.053561 | 4.072166514 | 15.969 | LEAKAGE_UNCALIBRATED |
| 113 | RACS-LOW2 J145332.7-641319 | 39468 | 0.146 | -0.034188 | 0.7420037576 | 5.082 | LEAKAGE_UNCALIBRATED |
| 111 | RACS-LOW2 J135958.2-603807 | 39216 | 0.228 | -0.114411 | 0.9422573841 | 4.133 | LEAKAGE_UNCALIBRATED |
| 100 | RACS-LOW2 J115715.2-622450 | 38317 | 0.171 | -0.140561 | 0.820565709 | 4.799 | LEAKAGE_UNCALIBRATED |
| 163 | RACS-LOW2 J194653.1+180542 | 38575 | 0.174 | 0.09418 | 1.020180913 | 5.863 | LEAKAGE_UNCALIBRATED |
| 87 | RACS-LOW2 J074248.9-282244 | 39239 | 0.263 | 0.041033 | 1.894780399 | 7.204 | LEAKAGE_UNCALIBRATED |
| 105 | RACS-LOW2 J132658.4-585929 | 39173 | 0.247 | -0.076516 | 3.623661332 | 14.671 | LEAKAGE_UNCALIBRATED |
| 12 | RACS-LOW2 J041412.9+281212 | 40241 | 0.243 | -0.490246 | 1.698959027 | 6.992 | LEAKAGE_UNCALIBRATED |
| 101 | RACS-LOW2 J122422.2-640754 | 39212 | 0.169 | -0.20205 | 0.6658621934 | 3.94 | LEAKAGE_UNCALIBRATED |
| 164 | RACS-LOW2 J194825.0+354010 | 38442 | 0.165 | -0.11069 | 0.9873782075 | 5.984 | LEAKAGE_UNCALIBRATED |
| 83 | RACS-LOW2 J063049.2-283444 | 39400 | 0.168 | 0.050253 | 1.187501002 | 7.068 | LEAKAGE_UNCALIBRATED |
| 76 | RACS-LOW2 J053630.8-754354 | 40080 | 0.147 | 0.08467 | 1.019904719 | 6.938 | LEAKAGE_UNCALIBRATED |
| 106 | RACS-LOW2 J132658.3-585930 | 39172 | 0.363 | -0.100939 | 4.478621743 | 12.338 | LEAKAGE_UNCALIBRATED |
| 110 | RACS-LOW2 J135655.3-623006 | 39216 | 0.193 | 0.099218 | 0.3910039863 | 2.026 | LEAKAGE_UNCALIBRATED |
| 89 | RACS-LOW2 J082651.6+263720 | 38547 | 0.143 | -0.029438 | 0.7947078834 | 5.557 | LEAKAGE_UNCALIBRATED |
| 73 | RACS-LOW2 J043715.9-471508 | 39672 | 0.316 | 0.046724 | 4.0517523 | 12.822 | LEAKAGE_UNCALIBRATED |
| 166 | RACS-LOW2 J202237.1+285422 | 38502 | 0.218 | 0.101374 | 1.464727271 | 6.719 | LEAKAGE_UNCALIBRATED |
| 11 | RACS-LOW2 J033647.2+003512 | 39354 | 0.152 | -0.221247 | 0.600759788 | 3.952 | LEAKAGE_UNCALIBRATED |


## 6. Schema, sentinel, and unit audit

Full ledger: `run/preflight/a1_schema_audit.csv` (1086 column entries over frozen CSVs + every staged response field -- Gaia cones are canonical CSV since the format=csv migration, superseded .vo kept as outage evidence -- with service-declared units). Highlights:

- Coordinates deg; fluxes Jy / Jy-beam^-1 (low2 noise, peak fluxes); PM mas/yr; epochs MJD (low2) vs Julian years (Gaia `ref_epoch`) -- mixed epoch units across frozen inputs are a real trap; conversion centralized in `a1_preflight_common`.
- Gaia NULL semantics verified end-to-end: VOTable `null='true'` -> Python None (e.g. `parallax`/`pmdec` nulls preserved, never coerced to 0).
- Literal sentinels found (7 columns), e.g.:
  - `staged:ztf:ztf_obj_12.vo.magrms`: {"nan": 79}
  - `staged:ztf:ztf_obj_163.vo.magrms`: {"nan": 26}
  - `staged:ztf:ztf_obj_164.vo.magrms`: {"nan": 9}
  - `staged:ztf:ztf_obj_166.vo.magrms`: {"nan": 41}
  - `staged:ztf:ztf_obj_83.vo.magrms`: {"nan": 3}
  - `staged:ztf:ztf_obj_87.vo.magrms`: {"nan": 18}
  - `staged:ztf:ztf_obj_89.vo.magrms`: {"nan": 15}
- Engine-table sentinels (categorical, preserved): m2 `pm_status=NO-PM-RECEIPT|CONE-NO-COUNTERPART|ATTACHED`, m3 `spectral_class=LOW-ONLY-NON-DETECTION` (non-detection class, not a slope), `coverage_status=IN_FOOTPRINT`, `band_mask` digit strings like `221`, `high_epoch_status`. These are status codes, not numbers -- never averaged.
- `low2.psf_maj~15.4 deg` is tile/footprint scale (semantics UNRECEIPTED), NOT the synthesized beam; pairwise checks used the nominal 150-arcsec RACS-low beam.

## 7. Proposed engine contract: engine + independent oracle

Rationale: an engine that computes its own verdict is a single point of failure -- these leads die from **join, epoch, and coverage bugs**, not from weak physics. The engine enforces its invariants; an independent oracle re-derives the consumer-visible boundary classes from frozen inputs plus a *different* retrieval path; a mutant suite proves both kill.

| id | gate (engine) | independent oracle | kill evidence |
|---|---|---|---|
| G01 | join/unit integrity: 1 row per (source_id,low_id); entity_key groups; no duplicate (sbid,position); counts 30/26/107/84 | recount from frozen CSVs by independent parser | drop/duplicate a lead -> FAIL |
| G02 | frozen-provenance completeness: every plane row carries query_id or UNKNOWN_COVERAGE + outage evidence; receipt sha chain inputs->census->staging | re-hash all staged files; re-issue 1 random query, compare rows | strip receipt -> FAIL; UNKNOWN_COVERAGE masquerading as OBSERVED_NOT_DETECTED -> FAIL |
| G03 | epoch/PM propagation correctness: dt from ref_epoch to scan_start_mjd; cos(dec) in RA term; pmra=pm_alpha_cos_dec | re-propagate with independent constant set + reverse-propagate Gaia to ASKAP epoch | PROPER-MOTION-EPOCH-MISMATCH mutant -> FAIL |
| G04 | coverage honesty: absence -> OBSERVED_NOT_DETECTED requires documented observation + recorded limit; else UNKNOWN_COVERAGE | inspect cone emptiness vs field-observed evidence | UNMATCHED-COVERAGE-CONFLATION mutant -> FAIL |
| G05 | leakage-claim cap: LEAKAGE_UNCALIBRATED leads cannot pass a leakage-floor claim; |V|/I ratio column labelled exploratory, never thresholded | verify no threshold branch reads the ratio; grep engine for pass/fail derivation | LEAKAGE-FLOOR-OVERCLAIM mutant -> FAIL |
| G06 | chance alignment accounted: per-lead f_i present; associations flagged CHANCE_PLAUSIBLE when f_i>=0.05 must carry the flag downstream | rerun null with seed manifest; verify flag propagation | CHANCE-ALIGNMENT-IGNORED mutant -> FAIL |
| G07 | RUWE>=1.4 is diagnostic-only: no path from ruwe to any status class | grep class-derivation code for ruwe usage | RUWE-as-verdict mutant -> FAIL |
| G08 | LEAD_NOT_VERDICT: no artifact emits a per-lead verdict; census classes are evidence-only | schema scan of all outputs for verdict fields | verdict field mutant -> FAIL |

Mutant suite (4 named arms + the two extras above), stdlib-only harness pattern (tempfile fixtures, rows-in == rows-out, positive passes + negative fails, one failing-before/passing-after test per arm):

1. `LEAKAGE-FLOOR-OVERCLAIM`: inject a lead with leakage_status UNCALIBRATED + ratio 0.9% into the claim assembler; engine must not emit leakage_floor_pass (currently G05 catches it only as a cap -- implement as gate).
2. `PROPER-MOTION-EPOCH-MISMATCH`: propagate B0736-style high-PM counterpart with dt=0; positional gate must flip MATCHED->NEARBY at 2 arcsec (real lead: pm ~ hundreds of mas/yr moves positions >1 arcsec over dt~6-8 yr -- see census table).
3. `UNMATCHED-COVERAGE-CONFLATION`: replace an UNKNOWN_COVERAGE TESS cell with a fabricated NOT_DETECTED; G02/G04 must fail closed.
4. `CHANCE-ALIGNMENT-IGNORED`: drop f_i column from a census copy; G06 must fail.

## 8. Stop conditions

- STOP here: PREFLIGHT only. No engine scoring, no verdict JSONs, no commit, no push, no STATE.md edits (human review gate).
- TESS/X-ray/TIC planes STAY UNKNOWN_COVERAGE until services recover; re-probe evidence appended at end of run (see receipt service probes + this session).
- Before any engine module consumes A1 artifacts: G01-G08 implemented as gates with receipts (spine-gate pattern), mutant suite green, and this document reviewed.

## 9. Proposed scoped commit (NOT executed)

```
git add src/a1_preflight_common.py src/a1_p1_unit_epoch_audit.py \
        src/a1_p2_stage_queries.py src/a1_p3_nullmodel.py \
        src/a1_p4_forensics.py src/a1_p5_write_preflight.py \
        run/preflight/a1_null_model_spec.json run/preflight/a1_null_model_freeze.json \
        run/preflight/download_receipts_a1.json run/preflight/service_probes_a1.json \
        run/preflight/p1_unit_epoch_audit.json run/preflight/a1_null_model_results.json \
        run/preflight/a1_census_full.csv run/preflight/a1_leakage_forensics.csv \
        run/preflight/a1_schema_audit.csv run/preflight/a1_forensics_summary.json \
        run/preflight/PREFLIGHT_A1.md data/staging_a1/
git commit -m "A1-PREFLIGHT: unit/epoch census (30 det/26 entities), frozen-query acquisition + outage evidence, null model frozen pre-inspection, LEAKAGE_UNCALIBRATED + UNKNOWN_COVERAGE classes, G01-G08 oracle contract proposal"
```
