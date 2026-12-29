# Narrowband Feasibility and Drift-Mode Recovery at 10/65/120 ly: Engineering Ledger

*Engineering track. Sibling plain-English track:*
[bl-narrowband-120ly-feasibility](../plain-english/bl-narrowband-120ly-feasibility.html) &middot; [Home](../index.html).

Machine-emitted from four pinned artifacts &mdash; `nb1_feasibility_receipt.json`,
`nb2_drift_recovery_receipt.json`, `nb1g_verdict.json`, `nb2g_verdict.json`; the two receipts
and the figure manifest are vendored under `harness/vendor/bl-narrowband-120ly/`, and the two gate verdicts are read
from `run/receipts/` in the audit repo. Every numeral is rendered by the generator from receipt values;
`src/nbp_publish.py --check` byte-reproduces this page and the gate re-derives every count.

## Headline: flips per regime and drift mode

|---|---|---|---|---|---|
| distance (ly) | regime A flips | regime B above-threshold flips | regime B detectable-if-illuminated flips | bounded-dedopplerer flips | ideal drift-compensation flips |
|---|---|---|---|---|---|
| 10 | 0 | 0 | 4 | 0 | 0 |
| 65 | 0 | 2 | 0 | 0 | 4 |
| 120 | 0 | 0 | 0 | 0 | 0 |

Detection-state vocabulary (exhaustive; no cell is reported as an observed detection, and no
universal visibility horizon is claimed anywhere): `OUT_OF_BAND`, `OUT_OF_DRIFT_GRID`
(0 cells), `UNCONSTRAINED_BELOW_THRESHOLD`,
`ABOVE_INSTRUMENT_THRESHOLD`, `DETECTABLE_IF_ILLUMINATED` (illumination is never assumed).

## Constants and instrument floors

`dnu_channel_hz` 2.79 &middot; `dnu_carrier_hz` 1
&middot; `carrier_power_fraction` 0.5 &middot; `snr_min`
10 &middot; `t_obs_s` 300 &middot; `t_dump_s`
18.2 &middot; `nu_dot_per_hz` 1.131e-10 &middot; drift-grid
bound |dot-nu| 4 Hz/s &middot; SEFD bounds (Jy): GBT
5&ndash;30,
Parkes UWL 15&ndash;80.

| band | channel (Hz) | SEFD (Jy) | survey floor (Jy) | s_min 300 s (Jy) | mode |
|---|---|---|---|---|---|
| `ASKAP_VAST_CONT_744-1032` | 2.88e+08 | &mdash; | 1.20e-03 | 1.200e-03 | `CONTINUUM_IMAGING` |
| `GBT_L_1100-1900` | 2.79 | 10 | &mdash; | 2.444e+00 | `NARROWBAND_SEARCH` |
| `GBT_S_1800-2700_notch2300-2360` | 2.79 | 10 | &mdash; | 2.444e+00 | `NARROWBAND_SEARCH` |
| `GBT_C_4000-7800` | 2.79 | 12 | &mdash; | 2.933e+00 | `NARROWBAND_SEARCH` |
| `GBT_X_7800-11200` | 2.79 | 15 | &mdash; | 3.666e+00 | `NARROWBAND_SEARCH` |
| `PARKES_UWL_704-1088` | 2.79 | 33 | &mdash; | 8.066e+00 | `NARROWBAND_SEARCH` |
| `PARKES_UWL_1088-1600` | 2.79 | 30 | &mdash; | 7.332e+00 | `NARROWBAND_SEARCH` |
| `PARKES_UWL_1600-2150` | 2.79 | 31 | &mdash; | 7.577e+00 | `NARROWBAND_SEARCH` |
| `PARKES_UWL_2150-2650` | 2.79 | 34 | &mdash; | 8.310e+00 | `NARROWBAND_SEARCH` |
| `PARKES_UWL_2650-3300` | 2.79 | 37 | &mdash; | 9.043e+00 | `NARROWBAND_SEARCH` |
| `PARKES_UWL_3300-4032` | 2.79 | 40 | &mdash; | 9.776e+00 | `NARROWBAND_SEARCH` |

Regime A (1485 rows) spreads power over the channel and drifts; regime B
(360 rows) is the coherent carrier (1 Hz,
power fraction 0.5, classes `DEEP_SPACE_NETWORK`, `PLANETARY_RADAR`,
epochs 2000/2025). Best drift-adjusted margin, regime A:

| receiver | distance (ly) | best margin |
|---|---|---|
| ASKAP | 10 | 1.899e-08 |
| ASKAP | 65 | 4.494e-10 |
| ASKAP | 120 | 1.318e-10 |
| GBT | 10 | 5.762e-06 |
| GBT | 65 | 1.364e-07 |
| GBT | 120 | 4.001e-08 |
| PARKES | 10 | 1.703e-06 |
| PARKES | 65 | 4.031e-08 |
| PARKES | 120 | 1.183e-08 |

Regime A: 0 detectable flips, best margin anywhere
5.762e-06. Regime B: stationary best 5.378e+01,
drift-adjusted best 9.695e+00; carrier cells:

| class | epoch | distance (ly) | ASKAP | GBT | Parkes |
|---|---|---|---|---|---|
| `DEEP_SPACE_NETWORK` | 2000 | 10 | `OUT_OF_BAND` | `DETECTABLE_IF_ILLUMINATED` | `DETECTABLE_IF_ILLUMINATED` |
| `DEEP_SPACE_NETWORK` | 2000 | 65 | `OUT_OF_BAND` | `ABOVE_INSTRUMENT_THRESHOLD` | `UNCONSTRAINED_BELOW_THRESHOLD` |
| `DEEP_SPACE_NETWORK` | 2000 | 120 | `OUT_OF_BAND` | `UNCONSTRAINED_BELOW_THRESHOLD` | `UNCONSTRAINED_BELOW_THRESHOLD` |
| `DEEP_SPACE_NETWORK` | 2025 | 10 | `OUT_OF_BAND` | `DETECTABLE_IF_ILLUMINATED` | `DETECTABLE_IF_ILLUMINATED` |
| `DEEP_SPACE_NETWORK` | 2025 | 65 | `OUT_OF_BAND` | `ABOVE_INSTRUMENT_THRESHOLD` | `UNCONSTRAINED_BELOW_THRESHOLD` |
| `DEEP_SPACE_NETWORK` | 2025 | 120 | `OUT_OF_BAND` | `UNCONSTRAINED_BELOW_THRESHOLD` | `UNCONSTRAINED_BELOW_THRESHOLD` |
| `PLANETARY_RADAR` | 2000 | 10 | `OUT_OF_BAND` | `DETECTABLE_IF_ILLUMINATED` | `DETECTABLE_IF_ILLUMINATED` |
| `PLANETARY_RADAR` | 2000 | 65 | `OUT_OF_BAND` | `UNCONSTRAINED_BELOW_THRESHOLD` | `UNCONSTRAINED_BELOW_THRESHOLD` |
| `PLANETARY_RADAR` | 2000 | 120 | `OUT_OF_BAND` | `UNCONSTRAINED_BELOW_THRESHOLD` | `UNCONSTRAINED_BELOW_THRESHOLD` |
| `PLANETARY_RADAR` | 2025 | 10 | `OUT_OF_BAND` | `DETECTABLE_IF_ILLUMINATED` | `DETECTABLE_IF_ILLUMINATED` |
| `PLANETARY_RADAR` | 2025 | 65 | `OUT_OF_BAND` | `UNCONSTRAINED_BELOW_THRESHOLD` | `UNCONSTRAINED_BELOW_THRESHOLD` |
| `PLANETARY_RADAR` | 2025 | 120 | `OUT_OF_BAND` | `UNCONSTRAINED_BELOW_THRESHOLD` | `UNCONSTRAINED_BELOW_THRESHOLD` |

## Figures and verdicts

![Narrowband margins: wideband envelope versus coherent carrier, per receiver and distance, with the recovered flips labelled on the carrier panel](../assets/nb_120ly/nb_narrowband_vs_continuum_flips.png)

![Drift-mode recovery: cells flipping to detectable per distance and integration time for bounded and ideal drift processing against the uncorrected baseline, beside the per-band radiometer floors at the two integration times](../assets/nb_120ly/nb_drift_recovery_matrix.png)

## Drift grid and recovery

Grid: 2160 drift-grid rows + 60 control rows =
2220 rows over 240 cells; control invariance max abs deviation
0.000e+00 (drift correction must not move a control), and the
uncorrected arm agrees with the NB1 engine to 3.842e-16 relative.
Largest populated |dot-nu| anywhere: 1.07 Hz/s &mdash;
**distance-invariant**. Locked convention numerics:

| quantity | value |
|---|---|


Flips versus the uncorrected baseline (per integration time; both distances beyond
10 ly are identical because drift is distance-invariant while flux is not):

| distance (ly) | bounded 60 s | bounded 300 s | ideal 60 s | ideal 300 s |
|---|---|---|---|---|
| 10 | 0 | 0 | 0 | 0 |
| 65 | 0 | 0 | 0 | 4 |
| 120 | 0 | 0 | 0 | 0 |

Radiometer floors per band (the 300/60 integration ratio enters as a square-root-of-time
gain, so floors differ between columns):

| band | SEFD (Jy) | s_min 60 s (Jy) | s_min 300 s (Jy) |
|---|---|---|---|
| `GBT_C_4000-7800` | 1.200e+01 | 6.558e+00 | 2.933e+00 |
| `GBT_L_1100-1900` | 1.000e+01 | 5.465e+00 | 2.444e+00 |
| `GBT_S_1800-2700_notch2300-2360` | 1.000e+01 | 5.465e+00 | 2.444e+00 |
| `GBT_X_7800-11200` | 1.500e+01 | 8.198e+00 | 3.666e+00 |
| `PARKES_UWL_1088-1600` | 3.000e+01 | 1.640e+01 | 7.332e+00 |
| `PARKES_UWL_1600-2150` | 3.100e+01 | 1.694e+01 | 7.577e+00 |
| `PARKES_UWL_2150-2650` | 3.400e+01 | 1.858e+01 | 8.310e+00 |
| `PARKES_UWL_2650-3300` | 3.700e+01 | 2.022e+01 | 9.043e+00 |
| `PARKES_UWL_3300-4032` | 4.000e+01 | 2.186e+01 | 9.776e+00 |
| `PARKES_UWL_704-1088` | 3.300e+01 | 1.804e+01 | 8.066e+00 |

## Distance versus drift: two laws, never conflated

Attenuation is inverse-square in distance: 42.2&times; at 65 ly,
144&times; at 120 ly, computed from the bracket distances. The
drift rate dot-nu is a property of the transmitter's motion and the observing frequency
(`nu_dot_per_hz` 1.131e-10), identical across brackets. `OUT_OF_DRIFT_GRID`
exists as a state (0 cells fire it) and would flag any cell whose
physical drift population exceeded the grid bound &mdash; it does not, so recovery counts are
not clipping artifacts.

## Governance ledger (bugs caught by the gates)

| bug | symptom | pinned mutant | caught by | fix commits |
|---|---|---|---|---|
| SEFD unit blow-up | receiver noise floors ~2 orders of magnitude above the cited spec and above the gate's own physical bounds | `SEFD-PHYSICS-BLOWUP` | `nb1g_verdict.json` | `9fec9ce` &rarr; `660cf6c` |
| zero-slide scalloping | dot-nu = 0 carriers sculpted artificial scalloped detection structure into the drift maps | `NU_DOT-ZERO-SCALLOP` | `nb2g_verdict.json` | `e141219` |

## Verdicts and artifacts

| gate | artifact | checks | paired mutants caught |
|---|---|---|---|
| NB1 feasibility | `nb1g_verdict.json` | 18 | 7 of 7: `{'control_rc': 0, 'control_why': 'flux agrees', 'mutant_rc': 1, 'mutant_why': 'flux mismatch oracle=1.778160e-12 claim=6.373333e-05', 'name': 'SIGNAL-WIDTH-COLLAPSE'}`, `{'control_rc': 0, 'control_why': 'state agrees', 'mutant_rc': 1, 'mutant_why': 'state mismatch oracle=OUT_OF_BAND claim=DETECTABLE_IF_ILLUMINATED', 'name': 'OUT-OF-BAND-LEAK'}`, `{'control_rc': 0, 'control_why': 'state agrees', 'mutant_rc': 1, 'mutant_why': 'state mismatch oracle=UNCONSTRAINED_BELOW_THRESHOLD claim=ABOVE_INSTRUMENT_THRESHOLD', 'name': 'BELOW-THRESHOLD-CONSTRAINT-CLAIM'}`, `{'control_rc': 0, 'control_why': 'state agrees', 'mutant_rc': 1, 'mutant_why': 'state mismatch oracle=NO_TRANSMITTER claim=UNCONSTRAINED_BELOW_THRESHOLD', 'name': 'OUT-OF-ERA-BAND-LEAK'}`, `{'control_rc': 0, 'control_why': 'state agrees', 'mutant_rc': 1, 'mutant_why': 'state mismatch oracle=ABOVE_INSTRUMENT_THRESHOLD claim=DETECTABLE_IF_ILLUMINATED', 'name': 'DRIFT-SMEAR'}`, `{'control_rc': 0, 'control_why': 'state agrees', 'mutant_rc': 1, 'mutant_why': 'state mismatch oracle=UNCONSTRAINED_BELOW_THRESHOLD claim=ABOVE_INSTRUMENT_THRESHOLD', 'name': 'DUTY-CYCLE-ALIAS'}`, `{'control_rc': 0, 'control_why': 'state agrees', 'mutant_rc': 1, 'mutant_why': 'SEFD 1000.0 Jy outside physical bounds [5.0, 80.0] Jy - refused before physics (unit-blow-up regime)', 'name': 'SEFD-PHYSICS-BLOWUP'}` |
| NB2 drift recovery | `nb2g_verdict.json` | 22 | 4 of 4: `{'control_rc': 0, 'control_why': 'nu_dot distance-invariant', 'expected_code': 'DISTANCE-DRIFT-CONFLATION', 'mutant_rc': 1, 'mutant_why': 'DISTANCE-DRIFT-CONFLATION: nu_dot ratio oracle=1.000000 claim=42.250000 - 1/d^2 flux attenuation is not Doppler drift', 'name': 'DISTANCE-DRIFT-CONFLATION'}`, `{'control_rc': 0, 'control_why': 'synthetic state agrees', 'expected_code': 'DRIFT-GRID-OUT-OF-BOUNDS', 'mutant_rc': 1, 'mutant_why': 'DRIFT-GRID-OUT-OF-BOUNDS: |nu_dot|=6.000 Hz/s exceeds the 4.0 Hz/s bounded grid; state is OUT_OF_DRIFT_GRID, claim=DETECTABLE_IF_ILLUMINATED', 'name': 'DRIFT-GRID-OUT-OF-BOUNDS'}`, `{'control_rc': 0, 'control_why': 'synthetic state agrees', 'expected_code': 'INCOHERENT-OVERCLAIM', 'mutant_rc': 1, 'mutant_why': 'INCOHERENT-OVERCLAIM: bounded search claims L=1 but intra-dump drift over t_dump=18.25 s forces L=3.671561 under the locked sqrt(N_ch) convention', 'name': 'INCOHERENT-OVERCLAIM'}`, `{'control_rc': 0, 'control_why': 'sqrt(t) integration scaling agrees', 'expected_code': 'INTEGRATION-SCALING-FLIP', 'mutant_rc': 1, 'mutant_why': 'INTEGRATION-SCALING-FLIP: oracle Smin(60)/Smin(300)=2.236068 claim=0.500000 - longer integration is MORE, not less, sensitive (1/sqrt(t))', 'name': 'INTEGRATION-SCALING-FLIP'}` |
| NBP publication | `nbpg_verdict.json` | graded live against this tree | `NUMERAL-DRIFT`, `DECISION-FLIP` |

Reproduce: `python3 src/nbp_figures.py --check` (figures), `python3 src/nbp_publish.py --check`
(pages + vendor + wiring), `python3 src/gates_nbp.py --json-out run/receipts/nbpg_verdict.json`,
`bash harness/docs_gate.sh` in the scaffold repo (the NBPG section grades the live scaffold).
