---
layout: default
title: "CFS Gate 6: Voyager 1 as the Positive Control - 14 Checks, 4 Arms"
---

# CFS-G6: Voyager 1 as the Positive Control &mdash; 14 Checks, 4 Arms

> *Every numeral here is a leaf of the four receipts vendored at `harness/vendor/guppi_gate6/run/`, written by `src/tools/g6_docs_gen.py`. The lock is re-derived from the staged slices by `src/g06_gate_runner.py` (schema `cfs-g6-law2-gate/v1`, anchor commit `8acf5ec`); the verdict is computed from the data, never from prose.*

## Part 1 &mdash; what happened, in plain language

![The detector looking at Voyager 1: one narrow drifting line in the ON scan, nothing at all in the OFF scan](assets/g6_voyager1_waterfall.png)

*Figure. Every panel is the same 2.79 Hz-per-bin spectrum of channel 6, one row per staged block, stacked in time. **Top pair**: the ON scan (left) holds a single bright line that walks across the band as the received frequency falls at 0.6147 Hz/s, while the OFF scan (right) &mdash; same receiver, same bandwidth &mdash; holds no line at all: its best block reaches 30.1 against the ON scan's 952.5. **Middle**: the same channel across the full 187.5 kHz cursor, where the carrier is one bin wide and ON-only, and a second ON-only line sits 22.657 kHz away &mdash; a transmitter, not broadband interference. **Bottom pair**: the identical bytes read with the axes in the wrong order (left) keep only a ripple; read in the order the format actually uses (right) the line stands clear of the OFF trace (grey). Drawn by `guppi_gate6/src/g06_voyager2020_figure.py` from the same staged slices the gate re-derives.*

- **This page tests the detector, not the universe.** Voyager 1 is a spacecraft whose radio downlink near 8419.3 MHz we already know is real. Point a detector at it and a "no signal" answer can only mean the detector is broken. That is a *positive control* &mdash; the opposite of Gate 5, where the honest answer about terrestrial radio noise was "nothing here".
- **The archive hands over a matched pair.** Berkeley's BLP23 Voyager 2020 set holds 84 raw files: scan 0011 tracked the spacecraft (ON), scan 0012 pointed away (OFF), same receiver, same frequency. Both were staged with byte-range requests only &mdash; no bulk download &mdash; and both passed all 12 staging checks.
- **The carrier was found where it must be, and nowhere else.** 8419.542736 MHz, drifting 0.614721 Hz every second, at significance 952.54 &mdash; a signal-to-noise score where 5 is a discovery in this field, while the loudest noise in these same blocks scores 30.11 &mdash; so the carrier sits 31.6&times; above a floor measured from the OFF blocks alone.
- **One bright block is not a signal.** The rule is that the same cell must stay above `z >= 20.0` in at least 12 of 16 blocks. The carrier persists in 16/16 ON blocks and 0/16 OFF blocks.
- **A fake flash was planted, and the machinery refused it.** A deliberate half-step tone was injected so it appears in exactly 4/16 ON blocks. It is counted as a transient and never promoted to the carrier state &mdash; the naive "anything loud is the signal" rule would have called it real.
- **A second file said "nothing", and that answer was checked too.** A local 32-block file near 8493.75 MHz gives no carrier. The null is honest because a planted tone in the same file is recovered at 1383.15 and an intermittent one is rejected.
- **The mistake that nearly hid the signal.** Reading the file with the wrong array shape &mdash; time-major instead of channel-major &mdash; smears every channel into copies of channel 0 and destroys the coherent gain. It produced a confident false null (7.14 against a bar of 29.42) before the reshape was fixed.
- **Four arms, one honest verdict.** The baseline must pass all 14 checks; three deliberately broken versions of the same data must each fail. A gate that cannot catch its own sabotage is not a gate.

## Part 2 &mdash; engineering specification

### 1 Staging: read-only, byte-range, both roles

| item | value |
|---|---|
| archive listing | 84 `.raw` files, HTTP 200, scans 0011-0016 &times; 14 subfiles |
| ON / OFF role | scan 0011 / 0012, `SRC_NAME = VOYAGER-1` on both |
| header cards | `OBSFREQ` 8345.21484 MHz, `OBSBW` -187.5 MHz (axis inverted), `NPOL` 4, `NBITS` 8, `TBIN` 3.413333e-07 s |
| passband | [8251.46484, 8438.96484] MHz, contains the 8419.3 MHz downlink in coarse channel 6 (centre 8419.921875 MHz) |
| block geometry | `BLOCSIZE` 134,217,728 B, stride 134,224,384 B, 524,288 rows/block, 128 blocks/subfile |
| staging gate | 12 checks true on both scans, `staging_gate_pass` = true |

### 2 Layout: the reshape is the result

GUPPI FFS output is channel-major `(NCHAN, NTIME, NPOL)` = `(64, 524288, 4)`. The layout is proven, not assumed: per-channel PFB band-edge roll-off and coarse per-channel structure must both appear on ON and OFF &mdash; "edge/center < 0.85 and coarse max/min > 1.2 on both roles" &mdash; measured coarse `max/min` 1.491 ON / 1.494 OFF. A time-major misread gives `edge/center` ~1.0 and a flat coarse band.

### 3 The lock: 14 pre-registered checks, re-derived from the slices

| check | measured | bar | verdict |
|---|---|---|---|
| `carrier_lock` | 8419.542736 | 8419.542736 | PASS |
| `drift_lock` | 0.614721 | 0.614721 | PASS |
| `off_s3_zero` | 0 | 0 | PASS |
| `on_over_floor` | 31.634001 | 30.000000 | PASS |
| `persist_off_0of16` | 0 | 0 | PASS |
| `persist_on_16of16` | 16 | 16 | PASS |
| `probe_transient_4of16` | 4 | 4 | PASS |
| `sha256_off` | `d989eee2eecfa872`&hellip; | `d989eee2eecfa872`&hellip; | PASS |
| `sha256_on` | `c197e7cec2345394`&hellip; | `c197e7cec2345394`&hellip; | PASS |
| `sideband_khz` | -22.656000 | -22.657000 | PASS |
| `transient_not_in_S3` | 0 | 0 | PASS |
| `z3_off_max` | 30.111276 | 35.000000 | PASS |
| `z3_on_min` | 952.540129 | 900.000000 | PASS |
| `zoom_top1_lock` | 8419.542734 | 8419.542734 | PASS |

All 14 pass on arm `baseline`; `verdict = PASS`. The anchor claim is `z3_off_max`: the OFF-only floor re-derives to `30.111276`, the value the frozen anchor `30.11127626852341` rounds to, so the channel-major view reproduces the anchor exactly &mdash; which is also what the `carrier_lock` and `drift_lock` bars test at `1e-6`. The receipt is byte-deterministic across runs (sorted keys, rounded floats, no timestamps).

### 4 Persistence and the RFI state machine

- Persistence rule: the locked cell must reach `z >= 20.0` in at least 12/16 blocks. ON 16/16, OFF 0/16.
- State `S3` (carrier standing) is empty on OFF blocks: 0 cells, `off_in_S3 = false`.
- The injected half-LSB transient lives in 4/16 ON blocks and `probe_in_S3 = false` &mdash; counted, never promoted.
- Zoom census on the locked cell: top-1 8419.542734 MHz, ON/OFF ratio 24.9, SNR 111.5 ON vs 1.7 OFF; runner-up 8419.520077 MHz, sideband -22.656 kHz.
- The other polarisation pairing is a null: `CR_CI` best 33.64 against the same 30.11 floor.
- Injection calibration: a 0.5-LSB tone at 8419.224963 MHz recovers 5521.92 (`recovered = true`), so the floor is measured, not theorised.

### 5 The 8493.75 MHz null, re-verified channel-major

| control | value |
|---|---|
| carrier search | best `z3` 21.91 vs OFF-only floor 20.86; at the predicted cell 7.93 |
| persistence | 0/32 blocks (rule met: false) |
| zoom census, channels 4-8 | no cell above `z = 7.7` |
| persistent tone control | 1383.15, kept 32/32 |
| intermittent tone control | 101.19, rejected at 8/32 |
| tone-on-zeros | recovered to 0.000645 Hz and 0.001241 Hz/s |
| superseded time-major read | 7.14 vs 29.42 |

The null is layout-independent: it survives the correct reshape, and the same file still recovers a planted tone, so the instrument works and the sky is empty.

### 6 Law 2: the four-arm gate

A gate earns trust only by failing on sabotage. `src/g06_gate_runner.py` runs the baseline plus three mutants; each mutant must exit `rc=1`, and a usage error exits `rc=2` and leaves the receipt untouched.

| arm | sabotage | checks that trip | checks that stay green | `rc` |
|---|---|---|---|---|
| `baseline` | none | none | all 14 | 0 |
| `sign-flipped-drift` | the drift grid is negated, so every block is de-chirped the wrong way | `z3_on_min` (452.8), `drift_lock`, `on_over_floor` | `carrier_lock` | 1 |
| `block-shuffle` | the 16 ON blocks are permuted, so the time order is wrong | `z3_on_min` (312.4), `drift_lock`, `on_over_floor` | `carrier_lock` | 1 |
| `rfi-state-collapse` | `S3 = z3 >= 20 OR persists`, the naive rule | `off_s3_zero`, `transient_not_in_S3` | `probe_transient_4of16`, `z3_off_max` | 1 |

What each arm is actually for: **`sign-flipped-drift`** &mdash; the power spectrum still peaks on the carrier; only the coherent sum notices; **`block-shuffle`** &mdash; a power-only check waves this mutant through; kinematics plus coherence does not; **`rfi-state-collapse`** &mdash; the state machine, not the threshold, is the gate.

### 7 Resources

| run | VmHWM | runtime | workers |
|---|---|---|---|
| BLP23 channel-major detection | 1714.6 MiB | 442.4 s | 12 |
| 8493.75 MHz null | 2430.6 MiB | 703.0 s | 12 |

Both sit under the 4,096 MiB ceiling.

### 8 Honest boundaries

- The lock is one carrier in one scan pair of one 2020 observation; it certifies the detector and the state machine, not the spacecraft, and not the rest of the archive.
- The persistence rule is calibrated on injected tones, not on an un-injected intermittent real signal: the archive offers no discoverable un-injected CW control.
- Mutant z3 figures come from the recorded gate log in `harness/vendor/guppi_gate6/perm-record.md`; only the baseline receipt is committed, and this module refuses to print a mutant figure that no longer trips its bar.
- Where this page and `harness/g06_law2_gate.sh` disagree, the gate wins.

## Related

- [CFS Gate 5](cfs-g5.html) &mdash; the promotion seam and the 63 vetoed RFI locks.
- [CFS Gate 4](cfs-gate4.html) &mdash; the multi-rotation fold and its receipted null.
- [The Laws of Governed Compaction](omp-governance.html) &mdash; the rules this page is built under.
- [Projects](projects.html) &mdash; what is running, what is closed.

_Apache License 2.0 &middot; built by `src/tools/g6_docs_gen.py` from `harness/vendor/guppi_gate6/run/`._
