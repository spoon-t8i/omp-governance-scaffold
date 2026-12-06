# CFS-G9-04 - closure report: blind real-sky ON/OFF cadence on the Breakthrough Listen Parkes UWL 3I/ATLAS beams
Campaign `CFS-G9`, node `CFS-G9-04`, generated 2026-12-05T06:29:35Z. Engine `src/g09_onoff_engine.py` sha256 `3403e9962d31bff5b7fb9fa5b2f14f905cefa0c74b5ef9fba9bee33f894e1b72`. Pre-registration `docs/PRE_REGISTRATION.md` sha256 `d8a12947dbbc865c50e8c62f7f5aca8d1c8e481a4c956deaf49b4573cd9ae018` with amendments `docs/AMENDMENT_A1.md` sha256 `cdc3d478662df92fcb0e08ba043094d4eb786f65e7b83a8a1755a5f6a73f76c7` and `docs/AMENDMENT_A2.md` sha256 `f23ce64fc0a65b523334c825bc6622f298be3e7c7dea1b8e780be32864e5c644`; the node-3 gate receipt binds the same three files as its `preregistration_sha256`, `amendment_a1_sha256` and `amendment_a2_sha256`, and the node-2 receipt binds the same stage bytes as its `stage_scientific_sha256` `run/receipts/g09_stage.json` scientific_sha256 `8ac03e36a9024390bc9a8b1b667069aa3cca495a704c6444f0257b62d867886e`.

## 0. Verdict
`run/receipts/g09_s4_gate.json` scientific_sha256 `373a95101fad97b0c45423dfa802e6366645bd7c394d92b1a030161083ffb4f1` records `campaign_outcome` **NEGATIVE_PROVEN**. That gate ran 15 of 15 checks green and 0 red, on 12 staged real-sky scans totalling 368640000 bytes (0.73728 of the 500000000 byte budget, `run/receipts/g09_stage.json` scientific_sha256 `8ac03e36a9024390bc9a8b1b667069aa3cca495a704c6444f0257b62d867886e`). The strongest candidate the blind sweep found is `blc` blc20 in role ON-2 at `dm` 14.875 pc cm^-3, `snr` 7.9880, `width_ms` 128.0000. `run/receipts/g09_waterfall.json` scientific_sha256 `33d0331471b2d5f51ed54d727076d59673ab2286b3cb3345647033e7fca47c18` carries the same `campaign_outcome` NEGATIVE_PROVEN.

| frozen bar | value | receipt |
|---|---|---
| CHAN_CONC_MAX | 0.2500 | run/receipts/g09_s4_gate.json `frozen_bars` |
| DISP_RATIO | 3.0000 | run/receipts/g09_s4_gate.json `frozen_bars` |
| DM_HI | 1000.0000 | run/receipts/g09_s4_gate.json `frozen_bars` |
| DM_LO | 0.0000 | run/receipts/g09_s4_gate.json `frozen_bars` |
| DM_STEP | 0.1250 | run/receipts/g09_s4_gate.json `frozen_bars` |
| DM_TOL | 10.0000 | run/receipts/g09_s4_gate.json `frozen_bars` |
| F2_FORMULA | 1.0000 | run/receipts/g09_s4_gate.json `frozen_bars` |
| K_MS | 4148808.0000 | run/receipts/g09_s4_gate.json `frozen_bars` |
| MASK_DEGENERATE_FRAC | 0.2000 | run/receipts/g09_s4_gate.json `frozen_bars` |
| ROLL_CONTROLS | 200.0000 | run/receipts/g09_s4_gate.json `frozen_bars` |
| ROLL_SEED | 20261130.0000 | run/receipts/g09_s4_gate.json `frozen_bars` |
| RSS_CEILING_MIB | 4096.0000 | run/receipts/g09_s4_gate.json `frozen_bars` |
| SNR_BAR | 25.0000 | run/receipts/g09_s4_gate.json `frozen_bars` |
| SUBBAND_MIN | 3.0000 | run/receipts/g09_s4_gate.json `frozen_bars` |
| SUBBAND_N | 4.0000 | run/receipts/g09_s4_gate.json `frozen_bars` |
| SUBBAND_SNR | 8.0000 | run/receipts/g09_s4_gate.json `frozen_bars` |
| VETO_CHAN_COS | 0.5000 | run/receipts/g09_s4_gate.json `frozen_bars` |
| W_MS | [1.0, 2.0, 4.0, 8.0, 16.0, 32.0, 64.0, 128.0] | run/receipts/g09_s4_gate.json `frozen_bars` |
| ZAP_BANDPASS_Z | 5.0000 | run/receipts/g09_s4_gate.json `frozen_bars` |
| ZAP_NARROW_FRAC | 0.0500 | run/receipts/g09_s4_gate.json `frozen_bars` |
| ZAP_NARROW_K | 8.0000 | run/receipts/g09_s4_gate.json `frozen_bars` |

The bars above are the bytes of `docs/PRE_REGISTRATION.md` section 1 as the gate read them; `run/receipts/g09_engine_gate.json` scientific_sha256 `6db5e3e349752416459aa579c432e79aab4e500c2ffd812845dd5e974deef6a3` carries the same `frozen_bars` block, so the engine that judged the sky and the gate that judged the engine agree on the thresholds without any per-candidate tuning.

## 1. Claim boundary
- **No astrophysical detection is claimed.** The campaign asks one narrow question: does the frozen CFS bar set, applied blind to a real-sky ON/OFF cadence with zero tuning, produce a lock, and does the pre-registered ON/OFF spatial veto behave as a load-bearing control. The outcome recorded is NEGATIVE_PROVEN (`run/receipts/g09_s4_gate.json` scientific_sha256 `373a95101fad97b0c45423dfa802e6366645bd7c394d92b1a030161083ffb4f1`).
- The staged bytes are published Breakthrough Listen Parkes UWL `PKS` beams on the 3I/ATLAS fields, `256` channels of `0.0001` ms at `nbits` 8, 300.0 s per scan (`run/receipts/g09_stage.json` sha256 `2f5d50b598f2d1547dc6745d4fe20a01115352979d6166dd30b1ea1a1b211b2c`). Their published classification is not re-derived here.
- `S4` means the frozen checks of `docs/PRE_REGISTRATION.md` section 1 plus the ON/OFF veto of amendment `docs/AMENDMENT_A1.md`, not a catalogue promotion.

## 2. Node CFS-G9-01 - archive probe and bounded ON/OFF staging
12 scans were staged by bounded HTTP Range reads, 368640000 bytes of 9216004116 available, `stage_exit_code` 0, `stage_violations` []. The probe that chose them is `run/receipts/g09_archive_probe.json` sha256 `e508ed9859d693328ca691d391533cc029954d9dce8ccb40f019657589663abb`.

| scan | role | blc | f_lo MHz | f_hi MHz | range start | bytes | MJD | staged digest |
|---|---|---|---|---|---|---|---|---
| 3IATLAS_S | ON-1 | blc00 | 704.0 | 831.5 | 76800343 | 30720000 | 60953.225532 | `data/blc00_ON-1_60953_19456_6712500976_3IATLAS_S.fil` sha256 `5ac4398c67c89c03edd97d265f5be56778cf076cc326f4515991bd214b9b8068` |
| 3IATLAS_R | OFF | blc00 | 704.0 | 831.5 | 76800343 | 30720000 | 60953.229537 | `data/blc00_OFF_60953_19802_6712502296_3IATLAS_R.fil` sha256 `c05be46cf0f213d193a22f191e7e1a456d3055ec7c31957ca1ba98ea0238301c` |
| 3IATLAS_S | ON-2 | blc00 | 704.0 | 831.5 | 76800343 | 30720000 | 60953.233484 | `data/blc00_ON-2_60953_20143_6712503597_3IATLAS_S.fil` sha256 `c874c4a02ac75bd3e163283ebfd0e3690dde8da234faab70a99234cfd3380ae6` |
| 3IATLAS_S | ON-1 | blc11 | 1856.5 | 1984.0 | 76800343 | 30720000 | 60953.225532 | `data/blc11_ON-1_60953_19456_6712500976_3IATLAS_S.fil` sha256 `5fcb4552251fcaa02b7bbe71889bd1f04e7df9ad6b29bb2a0dd149f3a0b18af3` |
| 3IATLAS_R | OFF | blc11 | 1856.5 | 1984.0 | 76800343 | 30720000 | 60953.229537 | `data/blc11_OFF_60953_19802_6712502296_3IATLAS_R.fil` sha256 `02e5d63842b5b38625984beb37d045824a37ee021c4682d273cb058997128c25` |
| 3IATLAS_S | ON-2 | blc11 | 1856.5 | 1984.0 | 76800343 | 30720000 | 60953.233484 | `data/blc11_ON-2_60953_20143_6712503597_3IATLAS_S.fil` sha256 `239af8f74882eb9a0fcc528ed6494d5e305e9b0f164d76b41e2515d9adcf2859` |
| 3IATLAS_S | ON-1 | blc20 | 2752.5 | 2880.0 | 76800343 | 30720000 | 60953.225532 | `data/blc20_ON-1_60953_19456_6712500976_3IATLAS_S.fil` sha256 `184c10629fdbe14b08256fb056929d0cca852f18fb27f0c352bf57f2ea3c6a08` |
| 3IATLAS_R | OFF | blc20 | 2752.5 | 2880.0 | 76800343 | 30720000 | 60953.229537 | `data/blc20_OFF_60953_19802_6712502296_3IATLAS_R.fil` sha256 `82e859d1a49f729518e722968f35edd1a41eb672720ccd70a7483147dae6160b` |
| 3IATLAS_S | ON-2 | blc20 | 2752.5 | 2880.0 | 76800343 | 30720000 | 60953.233484 | `data/blc20_ON-2_60953_20143_6712503597_3IATLAS_S.fil` sha256 `e8731d37ae1e63ce0e67397c239844fac732b18b88ac8259811452d057aaeadd` |
| 3IATLAS_S | ON-1 | blc32 | 3904.5 | 4032.0 | 76800343 | 30720000 | 60953.225532 | `data/blc32_ON-1_60953_19456_6712500976_3IATLAS_S.fil` sha256 `22840f301bd9c3553e7636ec69cb7c1db22750a5c9332af4f0df52ff1afcf7b9` |
| 3IATLAS_R | OFF | blc32 | 3904.5 | 4032.0 | 76800343 | 30720000 | 60953.229537 | `data/blc32_OFF_60953_19802_6712502296_3IATLAS_R.fil` sha256 `e4f8d0e7ce6c4b90af9febf35bfb29befe14046c1156a0cc3b4be445ecd42e83` |
| 3IATLAS_S | ON-2 | blc32 | 3904.5 | 4032.0 | 76800343 | 30720000 | 60953.233484 | `data/blc32_ON-2_60953_20143_6712503597_3IATLAS_S.fil` sha256 `ef7b85b35cc1902a56321f3d2e4568711c508839a1448981d890538fed4dc58c` |

| blc | on1 scan | off scan | on2 scan | gap on1 to off | gap off to on2 | dtau at DM hi |
|---|---|---|---|---|---|---
| blc00 | 60953_19456_6712500976_3IATLAS_S | 60953_19802_6712502296_3IATLAS_R | 60953_20143_6712503597_3IATLAS_S | 346.000 | 341.000 | 2370.356 |
| blc11 | 60953_19456_6712500976_3IATLAS_S | 60953_19802_6712502296_3IATLAS_R | 60953_20143_6712503597_3IATLAS_S | 346.000 | 341.000 | 149.744 |
| blc20 | 60953_19456_6712500976_3IATLAS_S | 60953_19802_6712502296_3IATLAS_R | 60953_20143_6712503597_3IATLAS_S | 346.000 | 341.000 | 47.413 |
| blc32 | 60953_19456_6712500976_3IATLAS_S | 60953_19802_6712502296_3IATLAS_R | 60953_20143_6712503597_3IATLAS_S | 346.000 | 341.000 | 16.939 |

Cadence gaps are in seconds and `dtau` is in milliseconds at the DM ceiling of the band. Header facts the stager refused to move: {"duration_s": 300.0, "header_bytes": 343, "nbits": 8, "nchans": 256, "nsamples_derived": 3000000, "total_bytes": 768000343, "tsamp": 0.0001} (`run/receipts/g09_stage.json` scientific_sha256 `8ac03e36a9024390bc9a8b1b667069aa3cca495a704c6444f0257b62d867886e`). The node-1 gate `run/receipts/g09_stage_gate.json` scientific_sha256 `c8bf0bd71308128c56db15efe8320b0b5ddff443ffc965de486ed51fd0693cd0` ran 53 of 53 checks green with `canonical_untouched` True.

## 3. Node CFS-G9-02 - ON/OFF engine and synthetic reachability
`run/receipts/g09_engine_gate.json` scientific_sha256 `6db5e3e349752416459aa579c432e79aab4e500c2ffd812845dd5e974deef6a3` ran 25 of 25 checks green in 7976.34 s at peak RSS 1043.6 MiB, on the same stage bytes the sky sweep later read (`stage_scientific_sha256` 8ac03e36a9024390bc9a8b1b667069aa3cca495a704c6444f0257b62d867886e). The injected positive control reaches `S4`, which is what makes the real-sky result a measurement rather than a broken engine.

| arm | rc | verdict | tripped | wall s | receipt digest |
|---|---|---|---|---|---
| g09_fx_cw_both | 1 | VETOED | dispersion_required | 676.2 | `run/evidence/g09_fx_cw_both.json` scientific_sha256 `504c6d507aaa36147f62bfb2d2ba6560afe941f4ab74a5fa63d96c9168d084c9` |
| g09_fx_cw_on | 1 | NULL | dispersion_required | 702.9 | `run/evidence/g09_fx_cw_on.json` scientific_sha256 `5f9c306061eb2cace6ec1733ba782eca426ed040a98d1cf2e6433622844ef7fc` |
| g09_fx_mut_off_dm_smear | 1 | NULL | dispersion_required | 668.7 | `run/evidence/g09_fx_mut_off_dm_smear.json` scientific_sha256 `6ce9243d27262541f18e938d978f55b34ea0877a0027b801095a510396b277cb` |
| g09_fx_mut_sign_flipped_dm | 1 | NULL | dispersion_required | 664.8 | `run/evidence/g09_fx_mut_sign_flipped_dm.json` scientific_sha256 `e57318c6faf3c28e25cc269ed1c92ca10a4bcb2269257ecbbc5e28ecaf865f4f` |
| g09_fx_mut_swap_on_off | 1 | NULL | snr_bar | 647.0 | `run/evidence/g09_fx_mut_swap_on_off.json` scientific_sha256 `cda04ca9fb5d95f477374ed634b48c66019740b681a2031a3782139154e154f9` |
| g09_fx_mut_zero_dm | 1 | NULL | dispersion_required | 652.9 | `run/evidence/g09_fx_mut_zero_dm.json` scientific_sha256 `7d56f23d69f4d2f1856ba4f454a4b5d2821eb02ee7c0fa4c3f094fa778c95185` |
| g09_fx_norss | 1 | NULL | rss_ceiling | 661.5 | `run/evidence/g09_fx_norss.json` scientific_sha256 `82484de0d8c1a7bc7a4c81dbb54b706a605f3eb4078d5ba0208bfdfdb33f643d` |
| g09_fx_noveto | 0 | S4 | - | 651.3 | `run/evidence/g09_fx_noveto.json` scientific_sha256 `0601f6a5fc6a639fba0bab01f8c561e82990493c5bdebbb7a412ceef694a092c` |
| g09_fx_reach300 | 0 | S4 | - | 658.3 | `run/evidence/g09_fx_reach300.json` scientific_sha256 `d5302f8661d49d31cfa874790b222f617cf01003a4067062b7594cf9dd5340bd` |
| g09_fx_reach300_b | 0 | S4 | - | 677.5 | `run/evidence/g09_fx_reach300_b.json` scientific_sha256 `d5302f8661d49d31cfa874790b222f617cf01003a4067062b7594cf9dd5340bd` |
| g09_fx_under40 | 1 | NULL | dispersion_required | 660.3 | `run/evidence/g09_fx_under40.json` scientific_sha256 `7b7bd251f486da838fafcd6bd5803353ad05f0fa26121d7f27ac1cc8186d8575` |
| g09_fx_veto | 1 | VETOED | veto | 654.6 | `run/evidence/g09_fx_veto.json` scientific_sha256 `0a47aacd2337ecef71d9854a35d6824b6922c23222037a710a7ed38b8dc51e54` |

The injected fixture specs are the frozen `fixture` block of `run/receipts/g09_engine_gate.json` scientific_sha256 `6db5e3e349752416459aa579c432e79aab4e500c2ffd812845dd5e974deef6a3`, the same block the node-3 gate re-reads as `frozen_fixture_specs_match_doc_and_amendments`. Every mutant arm exits `rc` 1 on the bytes the baseline promotes, and the `--no-rss` control exits `rc` 1 while leaving the canonical receipt byte-identical.

## 4. Node CFS-G9-03 - blind real-sky ON/OFF sweep and the Law-2 four-arm gate
Blind, frozen bars, zero per-candidate tuning, no injection in any sweep (`injection` null in every row). `run/receipts/g09_s4_gate.json` scientific_sha256 `373a95101fad97b0c45423dfa802e6366645bd7c394d92b1a030161083ffb4f1`.

| role | rc | mode | verdict | tripped | checks | snr | dm | width ms | wall s | receipt digest |
|---|---|---|---|---|---|---|---|---|---|---
| ON-1 | 1 | blind | NULL | snr_bar | 4 of 8 | 6.7734 | 348.125 | 2.0000 | 712.8 | `run/evidence/g09_sweep_on1.json` scientific_sha256 `89cdb6f33ab4c3d0f33daf4f3e2a6ce10120b414d1e9aa454e9a9eb94fec7ab7` |
| ON-2 | 1 | blind | NULL | snr_bar | 4 of 8 | 7.9880 | 14.875 | 128.0000 | 722.8 | `run/evidence/g09_sweep_on2.json` scientific_sha256 `8fa0c6b9658d37cd8f795b6fd1260f50da2f3f2d9cb9ff9f52eae57aa971c5c6` |

Non-vacuity invariants, from the gate's own `invariants` block: {"bars_match_preregistration": true, "negative_diagnosis_reproduces": true, "synthetic_reachability_s4": true}. The second-pass diagnosis of the strongest row is `run/evidence/g09_sweep_ON2_pass2.json` scientific_sha256 `8fa0c6b9658d37cd8f795b6fd1260f50da2f3f2d9cb9ff9f52eae57aa971c5c6` (role ON-2); the reachability control that proves the bars are attainable on these bytes is `run/evidence/g09_s3_reach.json` scientific_sha256 `d5302f8661d49d31cfa874790b222f617cf01003a4067062b7594cf9dd5340bd`.

The four-arm sabotage gate ran on ON-1 with the frozen injection dm=300.0,seed=20261131,n=3,amp=8.0,width_ms=2.0, engine jobs 24, 8 of 8 checks green: `run/receipts/g09_law2_gate.json` scientific_sha256 `f5cd464ca5b52d9baa599db4569b996d866bd1535adf1027132db6a8fb48530f`. Each arm's full failing set survives in `run/evidence/law2_arms/`, byte-identical to the receipt the gate judged.

| arm | verdict | tripped | checks | snr | dm | arm receipt digest |
|---|---|---|---|---|---|---
| baseline | S4 | - | 8 of 8 | 583.0657 | 302.000 | sha256 `36c33298623183cdfca607790ae1e739c991ef735a742f65056442cfd5a6db09` |
| mut-off-dm-smear | NULL | dispersion_required | 6 of 8 | 536.1906 | 302.000 | sha256 `867274b0fdf6c7bb438f71ed2cd14ae6eaf2b84b59b3c34d0f0becba444e42a4` |
| mut-sign-flipped-dm | NULL | dispersion_required | 6 of 8 | 264.7266 | 0.000 | sha256 `c6acaced2f63ddeffb561cd3c6f59d368fbf0bae76d5657afe0b7851f7b8574e` |
| mut-swap-on-off | NULL | snr_bar | 5 of 8 | 9.1928 | 259.750 | sha256 `5df9a9c91cb32457ba24bd3e64ef1f307c0889f0f797711e7fefae2de338ac62` |
| mut-zero-dm | NULL | dispersion_required | 6 of 8 | 264.7266 | 0.000 | sha256 `1db600460c9e3a3c40fec6cd2986a0272b127b27f5d7125c2d42f54aa3b56e00` |
| veto-pair | VETOED | veto | 7 of 8 | 583.0657 | 302.000 | sha256 `75f2fc13c0f32ccccd2dac6a5c5544e947777db2cc53f624c94ad150f129ef42` |
| veto-pair-no-veto | S4 | - | 8 of 8 | 583.0657 | 302.000 | sha256 `091148891947e735a4ebe272d2998ea895e00568dc8868a3c9e5c322252d796f` |

The isolated-arm honest null ran `--arm-only` at `rc` 1 and left the canonical four-arm receipt byte-identical.

## 5. Node CFS-G9-04 - waterfall
`run/receipts/g09_waterfall.json` scientific_sha256 `33d0331471b2d5f51ed54d727076d59673ab2286b3cb3345647033e7fca47c18` renders 5 panels, 5 of them numerically equal to the gate's own candidate record within 0.0000 S/N, `all_panels_match_gate` True, subject `blc` blc32 role ON-1 at eval DM 300.375 pc cm^-3 and width 2.0000 ms. The figure is `run/receipts/g09_waterfall.png` sha256 `861d055561af10578f57940a6fbdb5b2e16130e0f3e6a7b19bd6e8b0c457d84e` (608960 bytes).

| panel | arm | kind | gate value | panel value | abs delta | match |
|---|---|---|---|---|---|---
| 2 | baseline-on | candidate.snr | 583.0657 | 583.0657 | 0.000000 | True |
| 3 | baseline-off | candidate.off_snr_matched | 4.4192 | 4.4192 | 0.000000 | True |
| 4 | mut-zero-dm | candidate.snr | 264.7266 | 264.7266 | 0.000000 | True |
| 5 | veto-pair-on | candidate.snr | 583.0657 | 583.0657 | 0.000000 | True |
| 5 | veto-pair-off | candidate.off_snr_matched | 579.1857 | 579.1857 | 0.000000 | True |

## 6. Closure
The five receipts this report quotes are the campaign's whole numeric surface: `run/receipts/g09_stage.json` scientific_sha256 `8ac03e36a9024390bc9a8b1b667069aa3cca495a704c6444f0257b62d867886e`; `run/receipts/g09_stage_gate.json` scientific_sha256 `c8bf0bd71308128c56db15efe8320b0b5ddff443ffc965de486ed51fd0693cd0`; `run/receipts/g09_engine_gate.json` scientific_sha256 `6db5e3e349752416459aa579c432e79aab4e500c2ffd812845dd5e974deef6a3`; `run/receipts/g09_s4_gate.json` scientific_sha256 `373a95101fad97b0c45423dfa802e6366645bd7c394d92b1a030161083ffb4f1`; `run/receipts/g09_law2_gate.json` scientific_sha256 `f5cd464ca5b52d9baa599db4569b996d866bd1535adf1027132db6a8fb48530f`; `run/receipts/g09_waterfall.json` scientific_sha256 `33d0331471b2d5f51ed54d727076d59673ab2286b3cb3345647033e7fca47c18`. Volatile fields excluded from every canonical digest: ["checks.rss_ceiling.observed", "generated_utc", "peak_rss_mib", "run_id", "wall_s"]. The closure gate grades these stored bytes on their own declaration, so a receipt that declares the wrong volatile set cannot deadlock its own re-reading.
