---
layout: default
title: UV Ceti (GJ 65B) Radio Burst Pilot]
---

# UV Ceti (GJ 65B) Radio Burst Pilot]: Parkes UWL Phase 3/4 burst search

**Verdict: 0 established astrophysical bursts.** 392 nominal &gt;5&#963; MAD excursions in 377.5 s on-source; 367 clear the shuffled-background gate (19.32), 10 of those also clear the coherence-preserving inter-scan null, 0 also clear the sign-flip negative-tail null. The array's own largest opposite-sign excursion is 91.43&#963; against a largest positive one of 80.23&#963;, so no amplitude-only claim survives. The 10 survivors collapse to 4 time-localised events and every one of them is vetoed by the injection-calibrated physical screen. An honest null under a heavy-tailed background is a pass, and no gate was lowered to reach it.

## 0. What was asked, what was decided

A pre-registered brief: search the cached Parkes UWL subband with a multi-scale matched-filter bank, calibrate the false-alarm rate on empirical surrogate nulls instead of Gaussian tails, prove the detector alive with positive injections, and report nominal and null-surviving counts separately. The decision that shapes everything below: the claim bar is the most conservative null available (shuffle, then inter-scan coherence, then sign-flip), not the 5&#963; MAD threshold, because the background here is demonstrably heavy-tailed.

## 1. Data, integrity, byte budget

* Target UV Ceti B (GJ 65B, L2.5V), collection `csiro:56451`, 902.5/965.5 MHz, 94377550 B cached subband, 0.1049 h on-source, time bin 0.000512 s, channel width 1 MHz, 64 channels, 184320 bins/scan.
* `subband.npz` SHA-256 `e01a997bc419d9de…`, intake expectation match true; 47185920 decoded values, 0 non-finite; polarization slots 0/3 are not an RR/LL pair, so they serve as an imbalance floor and never as a polarization fraction.
* `bytes_downloaded_this_run = 0`, `network_access_this_run = false`: the Phase 1/2 cache is the only input, so the run that audits the data cannot reshape it.

## 2. Normalization, filter bank, heavy tail

* Two-pass robust MAD normalization with wideband excision at 8&#963; kept `f_clean_min = 0.9531` of pixels.
* The 11-filter bank (8 boxcars + 3 FRED) self-calibrated on seeded white noise (seed `20261218`) to MAD = 1.00, max error 5.848e-08.
* Real tails are heavy: the tail-inflation factor spans 1.599/13.74, so nominal 5&#963; MAD significance is null-safe = false. The negative tail is not symmetric with the positive one (counts ratio 0.5884 at 5&#963;, 0.3 at 6&#963;), which is why a sign-flipped image is a conservative null rather than an adequate one.

## 3. Empirical surrogate nulls

| null | realizations | gate (SNR) | what it destroys |
|---|---|---|---|
| N1 per-channel time shuffle | 160/scan | — | intra-channel time order |
| N2 whole-image time shuffle | 240/scan | — | global time/frequency structure |
| N3 frequency shuffle | 240/scan | — | channel-to-channel coherence |
| pooled N1+N3 gate | 5600 total | 19.32 (p99 15.85) | time and frequency order |
| N4 inter-scan coherence | per scan×filter | 19.62–80.23 | keeps red wander; RFI-like excursions die |
| N5 sign-flip, own image | 10 candidates gated | 17.26–91.43 | keeps the amplitude distribution |

The array-wide sign-flip comparison is decisive: the largest positive excursion anywhere in the calibrated images is 80.23, the largest negative one 91.43, and 0 of 10 coherence-surviving candidates clear even their own image's negative tail (gate 91.43). Off-burst feed imbalance alone reaches 10.43&#963; MAD: a polarization ratio cannot establish a burst at this depth.

## 4. Positive controls (injection-recovery)

| injection | best filter | nominal SNR | tail-cal SNR | nominal 5&#963; | N1-N3 gate | N4 gate | N5 gate |
|---|---|---|---|---|---|---|---|
| A: 8&#963; undrifted FRED | `fred8x32` | 30.65 | 4.754 | true | true | false | false |
| B: 12&#963; drifting Gaussian | `box4` | 17.73 | 11.09 | true | false | false | false |

The detector is alive: injection A recovers at nominal SNR 30.65 with TOA error -1.536 ms, FWHM ratio 1.489 against the ideal response and feed ratio 7.046, clearing the shuffle-null gate in 4 of 4 scans (aggregate flag true). It still fails the coherence leg and the sign-flip leg (false, false): the claim bar is stricter than the pipeline's injection-calibrated sensitivity, so a {g("injA_amp")}&#963; burst of exactly the shape the brief asked for would not be claimed by this rule. That is published rather than relaxed.

Injection B is the weaker instrument: a 12&#963; drifting burst is measured at only 17.73 nominal SNR (tail-calibrated 11.09) and clears the shuffle gate in 1 of 4 scans, so its aggregate flag is false. The cause is the aperture, not the amplitude: the de-drift ridge integrates 3 kept channels where the injected footprint spans 64, and the drift fit itself sees 3 channels. Drift itself is recovered — truth 0.25 ch/bin, first-scan estimate 0.269 ± 0.02437 ch/bin, drift estimated on 3 of 4 scans with 2 within 3&#963;. A drifting burst therefore reaches the null test with far less collecting power than an undrifted one, and a null result constrains drifting emission much more weakly than it constrains the A-shaped one.

## 5. Real-data funnel and physical screen

392 nominal &gt;5&#963; candidates → 367 clear the shuffle-null gate → 10 also clear the inter-scan coherence null → 0 also clear the array-wide sign-flip null → 0 claimed bursts (claimed rate 0/h). The catalogue keeps 34 records; had the survivors been taken at face value they would imply a burst rate of 95.37/h with a mean inter-arrival of 34.32 s. The physical screen is calibrated by the injections themselves: its own leaf reads "every bound below is the value the two injected bursts themselves measure when passed through the identical detector and characterizer". It collapses the survivors to 4 distinct time-localised events:

| event | scan | best filter | nominal SNR | tail-cal SNR | N4 gate | kept ch in footprint | vetoed by |
|---|---|---|---|---|---|---|---|
| 0 | `220622_231151` | `box256` | 79.62 | 7.492 | 55.12 | 1 | R2_multichannel_footprint, N5_negative_tail_null |
| 1 | `220622_231151` | `box512` | 71.56 | 5.4 | 69.88 | 12 | N5_negative_tail_null |
| 2 | `220622_231151` | `box256` | 56.97 | 5.361 | 55.12 | 1 | R2_multichannel_footprint, N5_negative_tail_null |
| 3 | `220622_191114` | `box64` | 55.01 | 9.081 | 52.64 | 1 | R2_multichannel_footprint, N5_negative_tail_null |

Three of the four occupy a single kept channel — less than the drifting injection (3) and far less than the undrifted one (64) — which is the signature of a terrestrial or instrumental excursion, not of an incoherent stellar corona; the fourth is wideband but sits below the 91.43&#963; opposite-sign envelope. No burst is claimed.

## 6. Defects, limits, honest nulls

* The payload is 2-bit quantized with per-(pol,channel,row) scale/offset; the decode is bit-exact against the loader, but quantization feeds the heavy tail, which is why the sign-flip null is reported per image and not globally.
* The de-drift ridge window is a known detector defect (injection B: 3 of 64 injected channels reach the fit, drift estimated on 3 of 4 scans): a real drifting burst can be under-measured in amplitude, never over-claimed, because amplitude is only reported against a null.
* The inter-scan coherence null is built from 3 surrogates per scan and filter, so its per-image false-alarm floor is 0.25 — the loosest link in the chain (gates 19.62–80.23). The sign-flip leg needs no extra scan and is what actually closes the argument; if the coherence leg is dropped entirely the statement weakens to 10 surviving candidates with 4 distinct events, all still vetoed by the physical screen.
* Receipt strictness is harness-enforced: 22/22 JSON receipts parse with `allow_nan=False`, so no receipt can carry a bare `NaN` or `Infinity`.

## 7. Reproduce

```bash
python3 src/tools/mdwarf_docs_gen.py --live-file docs/radio-mdwarf.md  # facts from harness/vendor only
harness/docs_gate.sh --gate                     # positive arm, includes the mdwarf legs
harness/docs_gate.sh --mutant-stale-mdwarf       # must fail
harness/docs_gate.sh --mutant-stale-mdwarf-region # must fail
harness/docs_gate.sh --mutant-stale-mdwarf-llms  # must fail
harness/docs_gate.sh --mutant-fact-drift-mdwarf  # must fail
harness/docs_gate.sh --mutant-vendor-drift-mdwarf # must fail
harness/docs_gate.sh --mutant-pin-stale-mdwarf    # must fail
```

The full pipeline lives outside this repository, at `$HOME/tmp/mdwarf_flares/scripts/mdwarf_phase34.py` (the project tree is not version-controlled; integrity is the receipt's SHA-256 of `subband.npz`, `e01a997bc419d9de…`, re-verified by `scripts/mdwarf_harness.py`: 11/11 checks and 17/17 mutation arms, verdict `PASS`). Vendored under `harness/vendor/mdwarf_flares/`: receipt, harness log and analysis scripts. Vendored pin: commit `a53fb3c194e9980561e7dc5fab07cd6cbb4ca4e4`, snapshot digest `f92b59e01fd07171…`, sealed 2026-12-18T17:07:58Z.

## 8. Machine-verified facts

Each cell is one receipt leaf. `src/tools/mdwarf_docs_gen.py --live-file <served page>` re-derives all of them from the vendored receipts and fails on any drift, so the published page cannot quote a stale number.

<!-- BEGIN GENERATED: mdwarf-facts -->
<table>
<tr><th>fact</th><th>value</th><th>receipt leaf</th></tr>
<tr><td><code>target</code></td><td data-fact="target">UV Ceti B (GJ 65B, L2.5V)</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>dap_id</code></td><td data-fact="dap_id">csiro:56451</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>band_MHz</code></td><td data-fact="band_MHz">[902.5, 965.5]</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>npz_bytes</code></td><td data-fact="npz_bytes">94377550</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>npz_sha</code></td><td data-fact="npz_sha">e01a997bc419d9defc2f43704f64585b935486f6a213a7a132b286a96895b83f</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>sha_match</code></td><td data-fact="sha_match">True</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>bytes_dl</code></td><td data-fact="bytes_dl">0</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>net_access</code></td><td data-fact="net_access">False</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>dt_s</code></td><td data-fact="dt_s">0.000512</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>df_MHz</code></td><td data-fact="df_MHz">1.0</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>n_chan</code></td><td data-fact="n_chan">64</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>tbins_scan</code></td><td data-fact="tbins_scan">184320</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>hours</code></td><td data-fact="hours">0.1048576</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>sec_onsource</code></td><td data-fact="sec_onsource">377.48735999999997</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>injA_nscans</code></td><td data-fact="injA_nscans">4</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>injB_nscans</code></td><td data-fact="injB_nscans">4</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>injA_agg</code></td><td data-fact="injA_agg">True</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>injB_agg</code></td><td data-fact="injB_agg">False</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>injA_amp</code></td><td data-fact="injA_amp">8.0</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>injB_amp</code></td><td data-fact="injB_amp">12.0</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>n_checked</code></td><td data-fact="n_checked">47185920</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>n_nonfinite</code></td><td data-fact="n_nonfinite">0</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>pol_slots</code></td><td data-fact="pol_slots">[0, 3]</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>f_clean_min</code></td><td data-fact="f_clean_min">0.953125</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>wb_k_sigma</code></td><td data-fact="wb_k_sigma">8.0</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>cal_seed</code></td><td data-fact="cal_seed">20261218</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>mad_max_err</code></td><td data-fact="mad_max_err">5.8478117015425823e-08</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>sigma_tail_range</code></td><td data-fact="sigma_tail_range">[1.5988940162446679, 13.739417080840804]</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>tail_null_safe</code></td><td data-fact="tail_null_safe">False</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>sym_ratio_5sigma</code></td><td data-fact="sym_ratio_5sigma">0.5884019299656408</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>sym_ratio_6sigma</code></td><td data-fact="sym_ratio_6sigma">0.29997403464520195</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>n_real_N1</code></td><td data-fact="n_real_N1">160</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>n_real_N2</code></td><td data-fact="n_real_N2">240</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>n_real_N3</code></td><td data-fact="n_real_N3">240</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>n_real_total</code></td><td data-fact="n_real_total">5600</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>gate_N123</code></td><td data-fact="gate_N123">19.322031021118164</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>gate_N123_p99</code></td><td data-fact="gate_N123_p99">15.853242597579959</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>gate_N4_min</code></td><td data-fact="gate_N4_min">19.6215877532959</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>gate_N4_max</code></td><td data-fact="gate_N4_max">80.23120880126953</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>gate_N5_own_min</code></td><td data-fact="gate_N5_own_min">17.255038550855026</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>gate_N5_own_max</code></td><td data-fact="gate_N5_own_max">91.43088133557995</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>gate_N5_arr</code></td><td data-fact="gate_N5_arr">91.43088133557995</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>arr_max_pos</code></td><td data-fact="arr_max_pos">80.2312083997748</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>arr_max_neg</code></td><td data-fact="arr_max_neg">91.43088133557995</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>n4_nsur</code></td><td data-fact="n4_nsur">3</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>n4_fap</code></td><td data-fact="n4_fap">0.25</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>n_tested_N5</code></td><td data-fact="n_tested_N5">10</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>n_pass_N5</code></td><td data-fact="n_pass_N5">0</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>rho_feed_floor_max</code></td><td data-fact="rho_feed_floor_max">10.433955192565918</td><td><code>mdwarf_pilot_receipt.json max(rho_feed_max_sigma)</code></td></tr>
<tr><td><code>injA_filter</code></td><td data-fact="injA_filter">fred8x32</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>injA_snr</code></td><td data-fact="injA_snr">30.64921760559082</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>injA_tail_snr</code></td><td data-fact="injA_tail_snr">4.753532999872878</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>injA_nom</code></td><td data-fact="injA_nom">True</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>injA_gate</code></td><td data-fact="injA_gate">True</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>injA_N4_pass</code></td><td data-fact="injA_N4_pass">False</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>injA_N5_pass</code></td><td data-fact="injA_N5_pass">False</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>injA_dt_ms</code></td><td data-fact="injA_dt_ms">-1.5360000000015361</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>injA_fwhm_ratio</code></td><td data-fact="injA_fwhm_ratio">1.488888888888889</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>injA_feed_ratio</code></td><td data-fact="injA_feed_ratio">7.045811232886388</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>injA_scans_pass</code></td><td data-fact="injA_scans_pass">4</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>injA_nch_meas</code></td><td data-fact="injA_nch_meas">64</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>injB_filter</code></td><td data-fact="injB_filter">box4</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>injB_snr</code></td><td data-fact="injB_snr">17.72930335998535</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>injB_tail_snr</code></td><td data-fact="injB_tail_snr">11.08848292026697</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>injB_nom</code></td><td data-fact="injB_nom">True</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>injB_gate</code></td><td data-fact="injB_gate">False</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>injB_N4_pass</code></td><td data-fact="injB_N4_pass">False</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>injB_N5_pass</code></td><td data-fact="injB_N5_pass">False</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>injB_dt_ms</code></td><td data-fact="injB_dt_ms">0.25600000000736145</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>injB_fwhm_ratio</code></td><td data-fact="injB_fwhm_ratio">1.0</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>injB_scans_pass</code></td><td data-fact="injB_scans_pass">1</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>injB_nch_meas</code></td><td data-fact="injB_nch_meas">3</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>injB_drift_truth</code></td><td data-fact="injB_drift_truth">0.25</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>injB_drift_meas0</code></td><td data-fact="injB_drift_meas0">0.2690110726654951</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>injB_drift_err0</code></td><td data-fact="injB_drift_err0">0.024371750353863544</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>injB_drift_nch0</code></td><td data-fact="injB_drift_nch0">3</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>injB_drift_measured</code></td><td data-fact="injB_drift_measured">3</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>injB_drift_within3</code></td><td data-fact="injB_drift_within3">2</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>n_nominal_gt5</code></td><td data-fact="n_nominal_gt5">392</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>n_records</code></td><td data-fact="n_records">34</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>n_surv</code></td><td data-fact="n_surv">10</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>n_surv_shuffle</code></td><td data-fact="n_surv_shuffle">367</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>n_surv_all3</code></td><td data-fact="n_surv_all3">0</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>n_events</code></td><td data-fact="n_events">4</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>n_claimed</code></td><td data-fact="n_claimed">0</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>wait_s</code></td><td data-fact="wait_s">34.317032727272725</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>burst_rate</code></td><td data-fact="burst_rate">95.367431640625</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>claimed_rate</code></td><td data-fact="claimed_rate">0.0</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>screen_cal</code></td><td data-fact="screen_cal">every bound below is the value the two injected bursts themselves measure when passed through the identical detector and characterizer</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>ev0_scan</code></td><td data-fact="ev0_scan">220622_231151</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>ev0_filt</code></td><td data-fact="ev0_filt">box256</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>ev0_snr</code></td><td data-fact="ev0_snr">79.6243896484375</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>ev0_tsnr</code></td><td data-fact="ev0_tsnr">7.492355797413902</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>ev0_gn4</code></td><td data-fact="ev0_gn4">55.12394332885742</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>ev0_nch</code></td><td data-fact="ev0_nch">1</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>ev0_veto</code></td><td data-fact="ev0_veto">['R2_multichannel_footprint', 'N5_negative_tail_null']</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>ev1_scan</code></td><td data-fact="ev1_scan">220622_231151</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>ev1_filt</code></td><td data-fact="ev1_filt">box512</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>ev1_snr</code></td><td data-fact="ev1_snr">71.5625228881836</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>ev1_tsnr</code></td><td data-fact="ev1_tsnr">5.399914489621154</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>ev1_gn4</code></td><td data-fact="ev1_gn4">69.88038635253906</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>ev1_nch</code></td><td data-fact="ev1_nch">12</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>ev1_veto</code></td><td data-fact="ev1_veto">['N5_negative_tail_null']</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>ev2_scan</code></td><td data-fact="ev2_scan">220622_231151</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>ev2_filt</code></td><td data-fact="ev2_filt">box256</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>ev2_snr</code></td><td data-fact="ev2_snr">56.97389221191406</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>ev2_tsnr</code></td><td data-fact="ev2_tsnr">5.361029120598674</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>ev2_gn4</code></td><td data-fact="ev2_gn4">55.12394332885742</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>ev2_nch</code></td><td data-fact="ev2_nch">1</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>ev2_veto</code></td><td data-fact="ev2_veto">['R2_multichannel_footprint', 'N5_negative_tail_null']</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>ev3_scan</code></td><td data-fact="ev3_scan">220622_191114</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>ev3_filt</code></td><td data-fact="ev3_filt">box64</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>ev3_snr</code></td><td data-fact="ev3_snr">55.009056091308594</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>ev3_tsnr</code></td><td data-fact="ev3_tsnr">9.081288268922561</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>ev3_gn4</code></td><td data-fact="ev3_gn4">52.641883850097656</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>ev3_nch</code></td><td data-fact="ev3_nch">1</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>ev3_veto</code></td><td data-fact="ev3_veto">['R2_multichannel_footprint', 'N5_negative_tail_null']</td><td><code>mdwarf_pilot_receipt.json</code></td></tr>
<tr><td><code>hs_checks</code></td><td data-fact="hs_checks">11/11</td><td><code>logs/mdwarf_harness.log</code></td></tr>
<tr><td><code>hs_mutants</code></td><td data-fact="hs_mutants">17/17</td><td><code>logs/mdwarf_harness.log</code></td></tr>
<tr><td><code>hs_verdict</code></td><td data-fact="hs_verdict">PASS</td><td><code>logs/mdwarf_harness.log</code></td></tr>
<tr><td><code>hs_strict</code></td><td data-fact="hs_strict">22/22</td><td><code>logs/mdwarf_harness.log</code></td></tr>
</table>
<!-- END GENERATED: mdwarf-facts -->

[← Back to Home](index.html) &middot; [RRAT pilot](radio-rrat.html) &middot; [Projects](projects.html)
