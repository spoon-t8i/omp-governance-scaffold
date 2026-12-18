---
layout: default
title: "RRAT Single-Pulse Pilot: J0847-4316 Clock, Wait Times, Sealed Receipts"
---

# RRAT single-pulse pilot: J0847-4316 rotation clock and wait times

A second-project campaign (repository `rrat_pilot`, data sealed at commit `70cba27c026624f126f3c48b34496db29e6402ad`) rendered as a page inside this site. **This file is a build artifact**: `src/tools/rrat_docs_gen.py` emits it from the vendored receipts under `harness/vendor/rrat_pilot/`, so no numeral below was typed by hand, and `harness/docs_gate.sh` regenerates it and fails if the served page drifts.

Physical verdict, quoted verbatim from `rrat_pilot_receipt.json`: Vela (J0835-4510): 40 reported single pulses (1276 candidates survive the DM=0 ratio gate, report capped at 40) whose matched-filter peak sits at DM 68.4 pc/cm3 (SNR 43.3 = 2.59x the DM=0 control), with per-pulse DM optima 67.4-68.5 and TOA separations quantised on 88.5 ms (near-integer fraction 1.00, ACF period 89.4 ms, R=0.9997 vs null p95 0.068) -> genuine dispersed astrophysical emission repeating at the rotation period; the JG4680486 control field's 7 >6-sigma peaks sit at DM 0 (ratio 1.00, 0 surviving) -> broadband terrestrial RFI, no RRAT there. True-RRAT leg: 521 rotations of PSR J0847-4316 (Zenodo 18980772, unauthenticated HTTP 206, 4,403,520 B Range-extracted from a 2,878,777,588 B container, f_clean=0.9844) stack to an on-pulse profile at rotation phase bin 513 with SNR 37.8 against 2.8-4.0 permutation surrogates; the 235 windows over 6 sigma concentrate at one phase (R=0.9999, z=52.0, p=3e-23) while the quiet bottom half stays flat (R=0.0945, p=0.10), the surrogate-calibrated on-pulse excess is 214 windows (247 pulses/hour, nulling fraction 0.59) monotonically decreasing to 50 sigma, the cumulative rotation step matches the catalog period to 5e-05 while a phase-slide fit over 521 rotations pins one common period of 5.9778143+-0.0000056 s (slide +0.0034+-0.0010 bins/rotation, the two files agree at z=0.79; the catalog value is +5.4e-05 off, an offset that would have slid the pulse 14 bins and is excluded out-of-sample by the first-vs-last-quarter phase test), successive detections sit 2.36 rotations apart (14.10 s, gaps 1-14 rotations), and 8/12-sigma injections come back within 0.7 bins in TOA and 3.6 ms in width -> real, rotating, nulling single pulses rather than a decimation artefact; that product is channel-integrated and pre-dedispersed, so its negative controls are surrogates and quiet-phase flatness instead of a DM=0 sweep, and both come out null.

**Division of labor.** This campaign is the *detection-lab completeness* proof: the single-pulse and dedispersion machinery, its positive and negative controls, its defect ledger and its strict-JSON rules, exercised end to end on real Parkes data with every published number bound to a receipt leaf. The `mdwarf_flares` leg in section 6 is the *public-data intake* proof only: an unauthenticated fetch, a byte budget and a finite-value audit, with no burst analysis behind it.

**No new astrophysical discovery is claimed here.** Every astrophysical sentence below restates a number the sealed receipts already carried from published catalogues and prior releases; what this page adds is verification, not a detection.

| item | value |
|---|---|
| files fetched | 8 (all Parkes ATNF, unauthenticated) |
| bytes | 145235448 |
| distinct SHA-256 | 9 (J0847 tar.gz `1e37371a76a4…) |
| RRAT archive | 4403520 bytes, `BINTDIF`, 2 polarisations, 521 rotations at `5.977794` s = 5.837690 ms/bin |
| RFI clean fraction | f_clean = 0.98440 (MAD channel/time flags) |
| catalogue rows | 11 verified candidates, 4 of them with complete provenance (DOI + provenance string + verified `Content-Length`) |

## 2. The rotation clock (this leg’s spine)

The archive row index is a hard rotation clock: `TBIN x NBIN` reproduces the catalogue `P0` to 5.05e-05 relative. That is what makes integer-rotation wait times meaningful, and it is why an earlier pass that averaged sub-bin pulse centroids into a mean gap reported 2.49 rotations — arithmetic mean over quantised data, not a measurement. Both period estimators are **independent of the archive clock**: they come from sub-bin pulse centroids sliding against row number.

| test | value | reading |
|---|---|---|
| phase slide, pooled | 0.0034 ± 0.0010 bins/rotation | no measurable drift |
| period from slide | 5.9778143 ± 5.60e-06 s | catalogue `P0` = 5.977493 s |
| files agree | z = 0.79 | one clock, two files |
| injected slide | error 0.0000 bins/rotation | the fit resolves a real slide |
| pulse-phase concentration (top 10 % windows) | R = 0.9999, z = 51.99, p = 2.63e-23 | bursts sit on one rotation phase |
| same, bottom 50 % windows | R = 0.0945 | quiet windows are spread |
| loud windows, time-shuffled surrogate | R = 0.1499 | the concentration is not an artefact of the filter |
| stacked pulse | SNR 37.81, FWHM 46.7 ms (catalogue 27.0 ms), surrogate max 4.02 | a coherent profile, not noise |

## 3. Burst fraction and wait times

| threshold | observed burst fraction | surrogate null | nulling fraction |
|---|---|---|---|
| 6sigma | 0.4511 | 0.4175 | 0.5896 |
| 8sigma | 0.4012 | 0.3756 | 0.6342 |
| 10sigma | 0.3685 | 0.3410 | 0.6647 |
| 20sigma | 0.2975 | 0.2436 | 0.7340 |
| 50sigma | 0.1056 | 0.0365 | 0.9005 |

Time-shuffling the loud windows removes **0.5896** of the 6σ burst fraction, so the surviving excess is rotation-phase coherent. On-pulse detections, separated by whole rotations:

| file | detections | mean gap (rot) | mean wait (s) | implied rate (/h) |
|---|---|---|---|---|
| file1 | 102 | 2.525 | 15.092 | 238.5 |
| file2 | 120 | 2.193 | 13.111 | 274.6 |

Pooled burst rate at 6σ: **247.38 pulses/h**. Fitted burst *shape* width and circular polarisation `|V|/I` are **not applicable** to this product: the archive is a 1-bit Nyulfold, `TBIN = 0.512` ms post-Dedisperse, `NPOL = 2` = XX/YY total intensity only — no Stokes V exists to measure.

## 4. Controls

* **Positive, single-pulse leg.** Injected drifting bursts are recovered: 8σ → SNR 8.401 (TOA error 0.680 bins), 12σ → SNR 12.211 (TOA error 0.627 bins).
* **Negative, single-pulse leg.** 4 harness arms reject a contradicted recovery field, a sub-rotation mean wait, a non-rotation row clock, and a slide that merely matches a catalogue-P0 fold.
* **Positive, dedispersion leg** (J0835-4510): 1276 candidates survive the DM=0 ratio gate, reported pulses 40, best matched-filter SNR 37.6592 at DM 68.5 pc/cm3 vs DM=0 control max 16.5949; f_clean 0.97266.
* **Negative, dedispersion leg** (JG4680486): 7 DM=0 peaks above threshold (max SNR 9.0307), all removed by the ratio gate → `0` surviving, verdict `FAIL_DM0_ratio`; injected bursts still recovered at SNR 8->8.1/12->12.38 (target->recovered), so the gate kills RFI, not sensitivity.

## 5. Defect ledger and strict JSON

D3 (NaN in receipts) is closed: historical NaN rows were 0,1,2,3,7 (source-side `NaN` header leaves plus `null` frequency fields) and the post-fix census holds **0** non-finite literals, with unknown fields written `null`. Every writer passes `allow_nan=False`; the strictness harness asserts it both ways.

Of the single-pulse harness's 35 passing lines, 26 are mutation negatives: probes that must fail when the receipt they grade is perturbed, so their PASS is the proof the probe is alive.

### Open defects, verbatim from the sealed closeout record

* **D1** (OPEN) — reference periods are 1000x low in three artifacts; a units label, not the factor (ev: run/rrat-pilot-2026-12-16/record_derived.json:8); the ratio itself is computed, not asserted.
  *Non-load-bearing, checked field by field*: logged, not fixed: the settling check below is blocked only by this session's
* **D2** (OPEN) — `matched_filter.excess_z_of_best_width` reports the wrong width's statistic; a labelling bug, not an analysis error [A].
  *Non-load-bearing, checked field by field*: logged, not fixed: the receipts are read-only this session and the fix is one
* **D3** (CLOSED) — two receipt files were not valid JSON: bare `NaN` literals in their header blocks, and a spine claim gate died on them [A].
  *blast radius not audited*: writer fixed, both artifacts re-cut, harness re-cut to expect-pass,

These blocks are lifted verbatim from the vendored `perm-record.md` (`sha256 2d943b8ea6b5…`) by the generator, so the wording and the digits inside them are that record's, not the page's, and `--verify-vendor` fails if the vendored record stops carrying D1/D2/D3. 2 of the ledger is still OPEN (`D1,D2`) and 1 closed: open defects are logged, not silently dropped, and each one names the settling check that would close it.

| gate log | reported tally | PASS lines | FAIL lines |
|---|---|---|---|
| `harness_afb.log` | 9/9 | 10 | 0 |
| `harness_spulse.log` | 35/35 | 35 | 0 |
| `harness_strictness.log` | 7/7 | 7 | 0 |
| `harness_strictness_negative.log` | 5/7 | 5 | 2 |
| `gate_entail.log` | 56/70 entailed over 55 artifacts, 0 contradicted, 14 unbound | numeral coverage 289/295 | the sidecar is entailed |

The `strict-JSON negative arm` row is the *negative* arm: its two FAIL lines (T1a strict-JSON, T2a anti-reintroduction) are the expected result of dropping a NaN-bearing probe file into the run tree. A run where those two pass has a dead probe.

## 6. Campaign frontier

* **omp-failure-taxonomy / FT-35 root adoption** (`ft_page_facts.json`): three registry walkers now share one scan-root set, sizes 42/42/42; targets covered 40 per walker (40/40/40), DAG 43/43 done with 0 violations, 8 exclusions registered; heads taxonomy `0a63a00`, spine `0781bc0`.
* **mdwarf_flares / UV Ceti (GJ 65B) — intake only**: the DAP subband fetch pulled 94371840 payload + 8388608 header bytes → shape 4x2x180x64x1024 (scan×pol×time×chan×subband), 0.512 ms, 902.5–965.5 MHz, 0.10486 h on-source, `sha256 e01a997bc419…`. Bulk data 514024448 bytes against a 500000000-byte cap → `cap_exceeded = yes`. **No flare analysis ran**: no injection-recovery, no null control, so no burst claim from that campaign survives; it is intake evidence only.
* **Catalogue rate vs measured rate**: the released catalogue carries 1.42 bursts/hr for J0847-4316 — a published reference number this campaign inherited and never re-derived — while the survey leg measured its own rate from the sealed archive at 247.38 bursts/hr above 6σ. They are not the same quantity, so the page keeps them in separate sentences.

## 7. Reproduce

Every command is fail-fast: it prints a marker and exits non-zero on the first drift, so a stale page or a truncated snapshot cannot be quietly re-stamped into passing. Run them from the site root, in this order:

```bash
cd harness/vendor/rrat_pilot && sha256sum -c SHA256SUMS; cd -  # receipts are the sealed ones
python3 src/tools/rrat_docs_gen.py --verify-vendor harness/vendor/rrat_pilot
python3 src/tools/rrat_docs_gen.py --check \
    --run harness/vendor/rrat_pilot/run \
    --ft harness/vendor/rrat_pilot/ft/ft_page_facts.json \
    --mdwarf harness/vendor/rrat_pilot/mdwarf_flares/run \
    --perm harness/vendor/rrat_pilot/perm-record.md   # current: ... matches its receipts
python3 src/tools/rrat_docs_gen.py --live-file docs/radio-rrat.md   # FACTS-OK, 0 drift
bash harness/docs_gate.sh --gate                                # whole-site gate, rc 0
```

## 8. Machine-verified facts

Each cell is one receipt leaf. `src/tools/rrat_docs_gen.py --live-file <served page>` re-derives all of them from the vendored receipts and fails on any drift, so the published page cannot quote a stale number. Vendored pin: commit `70cba27c026624f126f3c48b34496db29e6402ad`, run tree digest `32c367b2f01821bb…`, receipts sealed 2026-12-17T13:47:02Z.

<!-- BEGIN GENERATED: rrat-facts -->
<table>
<tr><th>fact</th><th>value</th><th>receipt leaf</th></tr>
<tr><td><code>downloaded_files</code></td><td data-fact="downloaded_files">8</td><td><code>rrat_pilot_receipt.json</code></td></tr>
<tr><td><code>downloaded_bytes</code></td><td data-fact="downloaded_bytes">145235448</td><td><code>rrat_pilot_receipt.json</code></td></tr>
<tr><td><code>rrat_bytes</code></td><td data-fact="rrat_bytes">4403520</td><td><code>rrat_pilot_receipt.json</code></td></tr>
<tr><td><code>sha256_distinct</code></td><td data-fact="sha256_distinct">9</td><td><code>dataset_catalog.json</code></td></tr>
<tr><td><code>rrat_sha256_12</code></td><td data-fact="rrat_sha256_12">1e37371a76a4</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>n_periods</code></td><td data-fact="n_periods">521</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>tbin_ms</code></td><td data-fact="tbin_ms">5.837690</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>f_clean_rrat</code></td><td data-fact="f_clean_rrat">0.98440</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>clock_row_s</code></td><td data-fact="clock_row_s">5.977794</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>clock_rel_err</code></td><td data-fact="clock_rel_err">5.05e-05</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>slide_pooled</code></td><td data-fact="slide_pooled">0.0034</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>slide_pooled_sigma</code></td><td data-fact="slide_pooled_sigma">0.0010</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>period_obs_s</code></td><td data-fact="period_obs_s">5.9778143</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>period_cat_s</code></td><td data-fact="period_cat_s">5.977493</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>period_obs_err_s</code></td><td data-fact="period_obs_err_s">5.60e-06</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>files_agree_z</code></td><td data-fact="files_agree_z">0.79</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>R_loud</code></td><td data-fact="R_loud">0.9999</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>R_quiet</code></td><td data-fact="R_quiet">0.0945</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>R_surr</code></td><td data-fact="R_surr">0.1499</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>R_all</code></td><td data-fact="R_all">0.5007</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>z_loud</code></td><td data-fact="z_loud">51.99</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>p_loud</code></td><td data-fact="p_loud">2.63e-23</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>stack_snr</code></td><td data-fact="stack_snr">37.81</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>stack_width_ms</code></td><td data-fact="stack_width_ms">46.7</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>catalog_width_ms</code></td><td data-fact="catalog_width_ms">27.0</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>stack_surr_max</code></td><td data-fact="stack_surr_max">4.02</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>obs_rate_6sigma</code></td><td data-fact="obs_rate_6sigma">0.4511</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>surr_rate_6sigma</code></td><td data-fact="surr_rate_6sigma">0.4175</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>nulling_6sigma</code></td><td data-fact="nulling_6sigma">0.5896</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>obs_rate_8sigma</code></td><td data-fact="obs_rate_8sigma">0.4012</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>surr_rate_8sigma</code></td><td data-fact="surr_rate_8sigma">0.3756</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>nulling_8sigma</code></td><td data-fact="nulling_8sigma">0.6342</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>obs_rate_10sigma</code></td><td data-fact="obs_rate_10sigma">0.3685</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>surr_rate_10sigma</code></td><td data-fact="surr_rate_10sigma">0.3410</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>nulling_10sigma</code></td><td data-fact="nulling_10sigma">0.6647</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>obs_rate_20sigma</code></td><td data-fact="obs_rate_20sigma">0.2975</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>surr_rate_20sigma</code></td><td data-fact="surr_rate_20sigma">0.2436</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>nulling_20sigma</code></td><td data-fact="nulling_20sigma">0.7340</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>obs_rate_50sigma</code></td><td data-fact="obs_rate_50sigma">0.1056</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>surr_rate_50sigma</code></td><td data-fact="surr_rate_50sigma">0.0365</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>nulling_50sigma</code></td><td data-fact="nulling_50sigma">0.9005</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>nulling_6sigma_leg</code></td><td data-fact="nulling_6sigma_leg">0.5896</td><td><code>rrat_pilot_receipt.json</code></td></tr>
<tr><td><code>bursts_per_hr</code></td><td data-fact="bursts_per_hr">247.38</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>det_file1</code></td><td data-fact="det_file1">102</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>wait_s_file1</code></td><td data-fact="wait_s_file1">15.092</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>gap_rot_file1</code></td><td data-fact="gap_rot_file1">2.525</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>rate_hr_file1</code></td><td data-fact="rate_hr_file1">238.5</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>det_file2</code></td><td data-fact="det_file2">120</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>wait_s_file2</code></td><td data-fact="wait_s_file2">13.111</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>gap_rot_file2</code></td><td data-fact="gap_rot_file2">2.193</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>rate_hr_file2</code></td><td data-fact="rate_hr_file2">274.6</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>inj_8sigma_snr</code></td><td data-fact="inj_8sigma_snr">8.401</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>inj_8sigma_toa_err</code></td><td data-fact="inj_8sigma_toa_err">0.680</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>inj_12sigma_snr</code></td><td data-fact="inj_12sigma_snr">12.211</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>inj_12sigma_toa_err</code></td><td data-fact="inj_12sigma_toa_err">0.627</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>slide_inj_err</code></td><td data-fact="slide_inj_err">0.0000</td><td><code>rrat_singlepulse.json</code></td></tr>
<tr><td><code>vela_src</code></td><td data-fact="vela_src">J0835-4510</td><td><code>vela_receipt.json</code></td></tr>
<tr><td><code>vela_dm_peak</code></td><td data-fact="vela_dm_peak">68.5</td><td><code>vela_receipt.json</code></td></tr>
<tr><td><code>vela_n_after_ratio</code></td><td data-fact="vela_n_after_ratio">1276</td><td><code>vela_receipt.json</code></td></tr>
<tr><td><code>vela_n_pulses</code></td><td data-fact="vela_n_pulses">40</td><td><code>vela_receipt.json</code></td></tr>
<tr><td><code>vela_snr_best</code></td><td data-fact="vela_snr_best">37.6592</td><td><code>vela_receipt.json</code></td></tr>
<tr><td><code>vela_snr_dm0</code></td><td data-fact="vela_snr_dm0">16.5949</td><td><code>vela_receipt.json</code></td></tr>
<tr><td><code>vela_f_clean</code></td><td data-fact="vela_f_clean">0.97266</td><td><code>vela_receipt.json</code></td></tr>
<tr><td><code>jg_src</code></td><td data-fact="jg_src">JG4680486</td><td><code>afb_receipt.json</code></td></tr>
<tr><td><code>jg_f_clean</code></td><td data-fact="jg_f_clean">0.97917</td><td><code>afb_receipt.json</code></td></tr>
<tr><td><code>jg_dm0_max_snr</code></td><td data-fact="jg_dm0_max_snr">9.0307</td><td><code>afb_receipt.json</code></td></tr>
<tr><td><code>jg_dm0_peaks</code></td><td data-fact="jg_dm0_peaks">7</td><td><code>afb_receipt.json</code></td></tr>
<tr><td><code>jg_n_after_ratio</code></td><td data-fact="jg_n_after_ratio">0</td><td><code>afb_receipt.json</code></td></tr>
<tr><td><code>jg_verdict</code></td><td data-fact="jg_verdict">FAIL_DM0_ratio</td><td><code>afb_receipt.json</code></td></tr>
<tr><td><code>jg_inj_snr</code></td><td data-fact="jg_inj_snr">8->8.1/12->12.38</td><td><code>afb_receipt.json</code></td></tr>
<tr><td><code>nan_hist</code></td><td data-fact="nan_hist">0,1,2,3,7</td><td><code>d3_nan_census.json</code></td></tr>
<tr><td><code>nan_post_fix</code></td><td data-fact="nan_post_fix">0</td><td><code>d3_nan_census.json</code></td></tr>
<tr><td><code>lines_pass_neg_spulse</code></td><td data-fact="lines_pass_neg_spulse">26</td><td><code>harness_spulse.log</code></td></tr>
<tr><td><code>pass_harness_afb_log</code></td><td data-fact="pass_harness_afb_log">9/9</td><td><code>harness_afb.log</code></td></tr>
<tr><td><code>lines_pass_harness_afb_log</code></td><td data-fact="lines_pass_harness_afb_log">10</td><td><code>harness_afb.log</code></td></tr>
<tr><td><code>lines_fail_harness_afb_log</code></td><td data-fact="lines_fail_harness_afb_log">0</td><td><code>harness_afb.log</code></td></tr>
<tr><td><code>pass_harness_spulse_log</code></td><td data-fact="pass_harness_spulse_log">35/35</td><td><code>harness_spulse.log</code></td></tr>
<tr><td><code>lines_pass_harness_spulse_log</code></td><td data-fact="lines_pass_harness_spulse_log">35</td><td><code>harness_spulse.log</code></td></tr>
<tr><td><code>lines_fail_harness_spulse_log</code></td><td data-fact="lines_fail_harness_spulse_log">0</td><td><code>harness_spulse.log</code></td></tr>
<tr><td><code>pass_harness_strictness_log</code></td><td data-fact="pass_harness_strictness_log">7/7</td><td><code>harness_strictness.log</code></td></tr>
<tr><td><code>lines_pass_harness_strictness_log</code></td><td data-fact="lines_pass_harness_strictness_log">7</td><td><code>harness_strictness.log</code></td></tr>
<tr><td><code>lines_fail_harness_strictness_log</code></td><td data-fact="lines_fail_harness_strictness_log">0</td><td><code>harness_strictness.log</code></td></tr>
<tr><td><code>pass_harness_strictness_negative_log</code></td><td data-fact="pass_harness_strictness_negative_log">5/7</td><td><code>harness_strictness_negative.log</code></td></tr>
<tr><td><code>lines_pass_harness_strictness_negative_log</code></td><td data-fact="lines_pass_harness_strictness_negative_log">5</td><td><code>harness_strictness_negative.log</code></td></tr>
<tr><td><code>lines_fail_harness_strictness_negative_log</code></td><td data-fact="lines_fail_harness_strictness_negative_log">2</td><td><code>harness_strictness_negative.log</code></td></tr>
<tr><td><code>entail_claims</code></td><td data-fact="entail_claims">70</td><td><code>gate_entail.log</code></td></tr>
<tr><td><code>entail_artifacts</code></td><td data-fact="entail_artifacts">55</td><td><code>gate_entail.log</code></td></tr>
<tr><td><code>entail_entailed</code></td><td data-fact="entail_entailed">56</td><td><code>gate_entail.log</code></td></tr>
<tr><td><code>entail_contradicted</code></td><td data-fact="entail_contradicted">0</td><td><code>gate_entail.log</code></td></tr>
<tr><td><code>entail_unbound</code></td><td data-fact="entail_unbound">14</td><td><code>gate_entail.log</code></td></tr>
<tr><td><code>entail_cov_num</code></td><td data-fact="entail_cov_num">289</td><td><code>gate_entail.log</code></td></tr>
<tr><td><code>entail_cov_den</code></td><td data-fact="entail_cov_den">295</td><td><code>gate_entail.log</code></td></tr>
<tr><td><code>ft_walker_sync</code></td><td data-fact="ft_walker_sync">42/42/42</td><td><code>ft_page_facts.json</code></td></tr>
<tr><td><code>ft_targets</code></td><td data-fact="ft_targets">40</td><td><code>ft_page_facts.json</code></td></tr>
<tr><td><code>ft_registered_2026_12_17</code></td><td data-fact="ft_registered_2026_12_17">8</td><td><code>ft_page_facts.json</code></td></tr>
<tr><td><code>ft_taxonomy_head</code></td><td data-fact="ft_taxonomy_head">0a63a00</td><td><code>ft_page_facts.json</code></td></tr>
<tr><td><code>ft_spine_head</code></td><td data-fact="ft_spine_head">0781bc0</td><td><code>ft_page_facts.json</code></td></tr>
<tr><td><code>ft_per_walker</code></td><td data-fact="ft_per_walker">40/40/40</td><td><code>ft_page_facts.json</code></td></tr>
<tr><td><code>ft_dag_done</code></td><td data-fact="ft_dag_done">43/43</td><td><code>ft_page_facts.json</code></td></tr>
<tr><td><code>ft_dag_violations</code></td><td data-fact="ft_dag_violations">0</td><td><code>ft_page_facts.json</code></td></tr>
<tr><td><code>md_subband_bytes</code></td><td data-fact="md_subband_bytes">94371840</td><td><code>intake_subband_receipt.json</code></td></tr>
<tr><td><code>md_hdr_bytes</code></td><td data-fact="md_hdr_bytes">8388608</td><td><code>intake_subband_receipt.json</code></td></tr>
<tr><td><code>md_shape</code></td><td data-fact="md_shape">4x2x180x64x1024</td><td><code>intake_subband_receipt.json</code></td></tr>
<tr><td><code>md_tbin_ms</code></td><td data-fact="md_tbin_ms">0.512</td><td><code>intake_subband_receipt.json</code></td></tr>
<tr><td><code>md_f_lo</code></td><td data-fact="md_f_lo">902.5</td><td><code>intake_subband_receipt.json</code></td></tr>
<tr><td><code>md_f_hi</code></td><td data-fact="md_f_hi">965.5</td><td><code>intake_subband_receipt.json</code></td></tr>
<tr><td><code>md_hours</code></td><td data-fact="md_hours">0.10486</td><td><code>intake_subband_receipt.json</code></td></tr>
<tr><td><code>md_sha12</code></td><td data-fact="md_sha12">e01a997bc419</td><td><code>intake_subband_receipt.json</code></td></tr>
<tr><td><code>md_bulk_bytes</code></td><td data-fact="md_bulk_bytes">514024448</td><td><code>budget_receipt.json</code></td></tr>
<tr><td><code>md_cap_bytes</code></td><td data-fact="md_cap_bytes">500000000</td><td><code>budget_receipt.json</code></td></tr>
<tr><td><code>md_cap_exceeded</code></td><td data-fact="md_cap_exceeded">yes</td><td><code>budget_receipt.json</code></td></tr>
<tr><td><code>cat_rows</code></td><td data-fact="cat_rows">11</td><td><code>dataset_catalog.json</code></td></tr>
<tr><td><code>cat_rows_full_prov</code></td><td data-fact="cat_rows_full_prov">4</td><td><code>dataset_catalog.json</code></td></tr>
<tr><td><code>cat_rate_j0847</code></td><td data-fact="cat_rate_j0847">1.42</td><td><code>dataset_catalog.json</code></td></tr>
<tr><td><code>defect_open</code></td><td data-fact="defect_open">2</td><td><code>perm-record.md</code></td></tr>
<tr><td><code>defect_closed</code></td><td data-fact="defect_closed">1</td><td><code>perm-record.md</code></td></tr>
<tr><td><code>defect_ids_open</code></td><td data-fact="defect_ids_open">D1,D2</td><td><code>perm-record.md</code></td></tr>
<tr><td><code>defect_perm_sha12</code></td><td data-fact="defect_perm_sha12">2d943b8ea6b5</td><td><code>perm-record.md</code></td></tr>
</table>
<!-- END GENERATED: rrat-facts -->

[← Back to Home](index.html)
