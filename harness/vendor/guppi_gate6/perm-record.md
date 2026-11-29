# CFS-G6 Phase 0 - durable record

Closeout of Phase 0 Discovery: can a real, un-injected, downloadable GUPPI
raw-voltage file serve as the physical positive control for CFS-G6?

## Durable findings (each bound to the receipt that makes it true)

1. A Voyager 1 X-band GUPPI `.raw` IS downloadable and header-verified; 32
   blocks were staged with Range requests only, no bulk download.
   `run/g06_layout_probe.json`, `run/g06_layout_sweep.json`.
2. It contains NO detectable carrier. A fully coherent 5.67 s chirp search over
   the contiguous series reached z_at_predicted = 7.14 against an empirical
   threshold of 29.42, and the search sits 17.5 dB deeper than the pessimistic
   link-budget carrier. The null is physical, not a sensitivity failure.
   `run/g06_voyager_coherent.json`.
   RE-VERIFIED 2026-11-28 under the correct channel-major layout (proven
   channel-major by BLP23): z3 at the predicted carrier 7.93, best cell 21.9
   vs empirical floor 20.9, persistence 0/32, zoom census over channels 4-8
   shows no cell (max z 7.7); tone controls two-sided (32/32 kept, 8/32
   rejected, tone-on-zeros recovered to 0.0006 Hz). The null is
   layout-independent. `run/g06_8493_chanmajor.json`.
3. The PKTIDX shortfall equals the declared OVERLAP (512) with ndrop_max = 0,
   so the series is contiguous and the coherent gain is real.
   `run/g06_voyager_coherent.json` (coherence_audit).
4. FALSIFIED for BLP23 2020-07-16 0011 (2026-11-28): the coherent cell
   persists 16/16 blocks ON, 0/16 OFF. The 0-cell result stands only for blc4
   ON/OFF and the local 8493.75 MHz file, and those were measured under the
   wrong time-major reshape - unverified. The persistence rule itself is
   sound: a 16/16 tone is recovered, a 4/16 tone rejected.
   `run/g06_persist_probe.json`, `run/g06_voyager2020_chanmajor.json`.
5. PSR J1543+0929 is the only un-injected positive control the archive offers:
   16929030144 B = 128 x (6400 + 132251648) exactly, OVERLAP = 0, L-band
   1687.5-1875.0 MHz, no NCH card (NCH = 64 derived from the 256-B row).
   `run/g06_pulsar_candidate.json`.
6. An un-injected CW control is NOT discoverable, by three independent routes:
   the open-data index names none, the archive returns HTTP/1.1 403 Forbidden
   to autoindex so SRC_NAME cannot be enumerated, and the 569 `.raw` URLs
   recorded by gates 4-6 name only HIP78709, HIP78709_OFF, PSR_J1543+0929,
   PSR_J0034-0721. `run/g06_cw_control_search.json`.

## Method facts worth carrying forward

- GUPPI `.raw` headers begin with `BACKEND = 'GUPPI   '`, NOT `SIMPLE = `;
  testing for the SIMPLE card is the wrong probe and produced a false negative
  against a perfectly valid file.
- `1/TBIN` is already the post-decimation per-channel sample rate, so the PFB
  channel width is `fs`, not `fs/NCH`. Mixing these up silently pins the search
  to channel 0 and makes an injection test vacuous.
- Block payload offset is `b*(HDR+BLK) + HDR`; using `HDR + b*BLK` shifts each
  stream in time, which is invisible in a power spectrum but fatal to a
  coherent sum.
- Sub-LSB injected tones calibrate the detection floor honestly (z is quadratic
  in power); report the empirical floor, never a theoretical threshold.
- GUPPI FFS output is CHANNEL-major `(NCHAN, NTIME, NPOL)`. A time-major
  reshape silently aliases every channel into copies of channel 0 and
  decimates each channel's time series by NCH - invisible in a single-stream
  power spectrum, fatal to coherent gain. Verify layout by per-channel coarse
  power structure and PFB roll-off, never by one stream's spectrum.
- The empirical noise floor must come from OFF (signal-free) blocks only;
  taking the global max across ON too lets the signal contaminate its own
  threshold.

## Gate

    python3 harness/g06_phase0_harness.py     # 94/94, offline, no network
    python3 harness/g06_voyager2020_harness.py  # 20/20, offline, no network
    python3 harness/g06_8493_chanmajor_harness.py  # 19/19, offline, no network
    bash harness/g06_law2_gate.sh  # 5/5, ~6 min, needs data/ slices + committed receipt

The gate is two-sided: the persistence rule must keep a persistent cell and
reject an intermittent one, the injection calibration must recover a 16/16 tone
and reject a 4/16 tone, and the report is required to quote numbers that are
present in the receipts, so prose cannot drift from data.

## BLP23 2020-07-16 ON/OFF cadence (2026-11-28)
1. bldata.berkeley.edu/voyager_2020/raw/BLP23/ serves 84 .raw files (scans
   0011-0016 x 14 subfiles); HEAD+Range only, Accept-Ranges: bytes, HTTP 206
   honored, Range bytes exact. Headers (0011 ON / 0012 OFF): BACKEND GUPPI,
   SRC_NAME VOYAGER-1, OBSFREQ 8345.21484375 MHz, OBSBW -187.5 MHz (inverted
   axis), passband [8251.46, 8438.96] contains the 8419.3 MHz X-band downlink
   (coarse channel 6, center 8419.921875 MHz), 64 chan x 4 pol x 8 bit,
   TBIN 3.41333e-7 s, OVERLAP 0, BLOCSIZE 134217728 B (stride 134224384).
   run/g06_voyager2020_probe.json (verdict: all checks true, both scans)
2. 16-block ON + OFF slices (2.0 GiB each) staged by Range only; exact stride,
   PKTIDX contiguous, dropped=0. run/g06_voyager2020_sha256.json
3. SUPERSEDED: the time-major NULL (run/g06_voyager2020_detect.json) was a
   layout error. Re-reading the same 16-block slices channel-major
   (NCHAN, NTIME, NPOL) finds the carrier: 8419.542736 MHz, drift
   0.6147 Hz/s, z3 952.54 ON vs 30.11 OFF
   (OFF-only empirical floor 30.11), persistence 16/16 ON / 0/16 OFF,
   zoom SNR 111.5 ON / 1.7 OFF, sideband -22.657 kHz;
   0.5-LSB tone control recovered z3 5521.92. The CR_CI
   pairing gives no detection. detect.json is retained only as the
   layout-error artifact. run/g06_voyager2020_chanmajor.json
4. The carrier lives in the AA_BB pairing (streams 0+1); CR_CI (streams 2+3)
   best z3 33.6 vs floor 30.11.
5. VmHWM 1714.6 MiB < 4096 MiB at workers=12; runtime
   442.4 s; f32/f64 parity |dz| 2.0e-04.
Gate: python3 harness/g06_voyager2020_harness.py  # offline synthetic + receipts, 21/21

## CFS-G6 CLOSEOUT (2026-11-28) - CLOSED, Phase 0 verdict ACCEPTED
Voyager 1 X-band carrier PROVEN on BLP23 scan 0011 (ON), absent on 0012 (OFF):
8419.542736 MHz, refined drift 0.6147 Hz/s, z3 952.54 vs OFF-only empirical
floor 30.11, persistence 16/16 ON / 0/16 OFF (rule: >= 12/16 blocks at z >= 20),
zoom SNR 111.5 ON / 1.7 OFF, sideband -22.657 kHz; CR_CI null (33.64 vs 30.11).
Probe: 84 .raw files, HTTP 206 + Accept-Ranges: bytes, Content-Length
17180721152/subfile, OBSBW -187.5 MHz, passband [8251.46484375, 8438.96484375]
contains 8419.3 MHz. Local 8493.75 MHz file null re-verified channel-major:
z3 at predicted 7.93, best cell 21.91 vs floor 20.86, persistence 0/32;
tone controls two-sided (32/32 kept, 8/32 rejected, tone-on-zeros recovered to
0.0006 Hz / 0.0012 Hz/s). VmHWM 1714.6 / 2430.6 MiB < 4096 at workers=12.
Gates all rc=0: g06_voyager2020_harness 21/21, g06_phase0_harness 94/94,
g06_8493_chanmajor_harness 19/19.
Receipts: run/g06_voyager2020_probe.json, run/g06_voyager2020_sha256.json,
run/g06_voyager2020_chanmajor.json, run/g06_8493_chanmajor.json. main@8acf5ec.

## CFS-G6 Law-2 four-arm gate (2026-11-28)
src/g06_gate_runner.py re-derives the BLP23 lock from the staged slices with
pre-registered assertions; the verdict is computed from the data, never from
prose. Baseline: 14/14 checks PASS - carrier 8419.542736 MHz and drift
0.614721 Hz/s reproduce the frozen anchor, z3_on 952.540 >= 900, z3_off
30.111276 reproduces the frozen floor to the last digit (the tightest proof
the chan-major view matches the anchor), persistence 16/16 ON vs 0/16 OFF,
OFF state machine S3=0, 0.5-LSB transient in exactly 4/16 ON blocks and never
in S3, zoom top-1 = locked carrier, sideband -22.656 kHz, slice SHA-256
frozen, VmHWM 1040.5 MiB < 4096 at workers=12, runtime 146.9 s.
Receipt run/g06_voyager2020_gate_receipt.json is byte-deterministic across
runs (sorted keys, rounded floats, no timestamps).
Three mutants, each must trip (rc=1):
- sign-flipped-drift (grid negated): trips z3_on_min (452.8), drift_lock,
  on_over_floor.
- block-shuffle (blocks permuted): trips z3_on_min (312.4), drift_lock,
  on_over_floor while carrier_lock stays GREEN - a power-only check would
  pass this mutant; the kinematic+coherence checks do not.
- rfi-state-collapse (S3 = z3>=20 OR persist, the naive rule): trips
  off_s3_zero and transient_not_in_S3 while the honest 4/16 probe and the
  OFF floor stay green - the state machine, not the threshold, is the gate.
Usage errors (missing --mutant, bad choice, bad flag) exit 2 and leave the
receipt untouched.
Gate: bash harness/g06_law2_gate.sh  # 5/5, ~6 min, needs data/ slices + committed receipt
