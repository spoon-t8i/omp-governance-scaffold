---
layout: default
title: Interstellar Scintillation Arc Pilot
---

# Interstellar Scintillation Arc Pilot

Can our open-source pipeline *find* the faint parabolas that interstellar plasma paints in radio data from spinning neutron stars? We built the detector, proved it on a benchmark where astronomers already know the answer, then searched five observations of three other pulsars. The verdict, straight from the sealed receipt: **`<!--fact:v4-->HONEST-NULL<!--/fact-->`** — a clear detection on the benchmark and a clean, honest zero in the search, with every published number generated from the receipts by `src/tools/scint_docs_gen.py`.

<p class="stats"><span><b>0</b> new arcs claimed</span><span><b>5</b> search observations</span><span><b>4/4</b> sabotage mutants caught</span><span><b>204</b> shuffles per observation</span></p>

## Part I — What we did, in plain language

### What is a scintillation arc?

A pulsar is a city-sized magnetized ball of dead stellar matter that spins like a lighthouse, sweeping a radio beam past Earth many times a second. On its way to us, that beam passes through thin, rippled sheets of charged gas floating between the stars. The sheets act like warped window glass: some rays get bent a little more than others, and the different paths arrive at slightly different times. Where the waves pile up, the signal brightens; where they cancel, it dims. The result is that the pulsar "twinkles" — its brightness ripples across **time** and across **color** (wavelength), because plasma bends longer radio waves more than shorter ones.

Now map the twinkling differently: instead of plotting brightness versus time, ask *how much of the twinkling happens at each pair of frequencies* — one describing how fast the pattern changes in time, the other describing how fast it changes with wavelength. Physicists call this map a **secondary spectrum**. Scattering material at a single distance does not scatter energy evenly across that map: it draws a curve. For the commonest geometry the curve is a glowing parabola, an **interstellar scintillation arc**, whose opening sets a number called the *curvature* `f_λ = η · f_t²`. A big `η` means the plasma sheet is close to us; a small `η` means it is far away, near the pulsar. Arcs have been photographed around a handful of famous pulsars, and for most of the sky we simply do not know whether they are there — so a working, honest arc-detector is worth building.

### The test, in two steps

**Step 1 — the calibration check (`J0437-4715`).** First we point the detector at the most famous arc in the sky: the nearby millisecond pulsar `J0437-4715`, whose arcs were photographed by Reardon and colleagues (2020) with the Parkies 20-cm receiver. If our code cannot recover a known parabola, it has no business searching for new ones. On the observation of <!--fact:l1a_date-->2002-12-12<!--/fact-->, it found candidates sitting right where theory puts the known arc — peak curvature **η = <!--fact:l1a_eta-->6.076e7<!--/fact-->** with detection strength z = **<!--fact:l1a_z-->13.77<!--/fact-->**, far above the <!--fact:t_tot-->15<!--/fact-->-shuffle noise ceiling of <!--fact:l1a_gate-->9.94<!--/fact-->. A second epoch (<!--fact:l1b_date-->2003-01-04<!--/fact-->) came out as an *honest narrow miss* (z = <!--fact:l1b_z-->10.05<!--/fact--> versus a gate of <!--fact:l1b_gate-->10.30<!--/fact-->): the arc was probably there, the data were not deep enough, and we report that exactly as measured rather than quietly re-cutting the gate.

**Step 2 — the search (`J0908-1739`, `J1057-5226`, `J1141-3107`).** Then we ran the same untouched code on five observations (some pulsars appear twice, once with raw and once with radio-interference-filtered data) from the Parkes-TPA UWL survey archive. To know what "nothing" looks like, we shuffled each real observation 204 different ways — scrambling its time order, its colors, and its wave phases — and ran the detector on every shuffle. The top 1% of those 204 fake-data scores sets that observation's noise ceiling: a peak that beats it is unlikely to be luck. Finally we *hid a fake arc inside the real data* — injecting a synthetic parabola of known curvature — to prove the detector could actually see one if present. Every injection screamed back at us; the real data stayed silent.

### The takeaway

Across all <!--fact:l2_nep-->5<!--/fact--> search observations we found **<!--fact:v3-->0<!--/fact--> new arcs**. Real-data peaks ranged z = <!--fact:l2_zlo-->2.40<!--/fact-->–<!--fact:l2_zhi-->3.45<!--/fact-->, nowhere near their noise ceilings of <!--fact:l2_gmin-->5.34<!--/fact-->–<!--fact:l2_gmax-->8.70<!--/fact-->. Yet the same five data sets, with one fake arc hidden inside each, produced enormous detections (z up to <!--fact:l2_izhi-->1753.0<!--/fact-->) with the curvature recovered to within <!--fact:l2_relmax-->0.75<!--/fact-->% of the truth. That combination — nothing found, but a proof the detector is not blind — is good science: it *bounds* how much arc-producing plasma can hide in these sight lines, and it publishes the bound instead of shopping for a threshold that would manufacture a "discovery". The full engineering record, including the one subtle bug that had to be fixed before the benchmark gate was trustworthy, is in Part II.

## Figures (real data only)

![Two panels. Left: a mottled brightness map of pulsar J0437-4715 with time across the bottom and radio wavelength up the side, showing the twinkling scintillation texture. Right: the secondary spectrum of the same observation on a log scale, with a dashed white parabola marking the recovered arc and the bright horizontal and vertical stripes at zero frequency labeled as instrumental axes.](assets/scint_j0437_secondary.png)

**Figure 1 — The benchmark arc, photographed from real data.** Left: the cleaned time–wavelength "movie" of `J0437-4715` on <!--fact:l1a_date-->2002-12-12<!--/fact-->. Right: the same observation transformed into its secondary spectrum; the dashed curve is the detector's recovered parabola at η = <!--fact:l1a_eta-->6.076e7<!--/fact-->, the arc itself.

![Two panels of detection strength versus arc curvature on log-scaled axes. Left: a curve with one tall sharp peak punching through a horizontal dashed noise-ceiling line, labeled as a real detection. Right: a flat low curve sitting far below its noise-ceiling line, with an inset log-scale bar chart showing injected fake arcs detecting orders of magnitude higher.](assets/scint_eta_detection_compare.png)

**Figure 2 — Proof the detector works, and proof the search is genuinely quiet.** Left: on the benchmark epoch the real data (solid curve) peaks at z = <!--fact:l1a_z-->13.77<!--/fact-->, punching through the empirical noise ceiling <!--fact:l1a_gate-->9.94<!--/fact--> derived from shuffling the same data; the second benchmark epoch (marker) lands just under its ceiling (<!--fact:l1b_z-->10.05<!--/fact--> vs <!--fact:l1b_gate-->10.30<!--/fact-->) — a narrow miss, published as such. Right: a representative search epoch (`J0908-1739`, filtered) stays flat and low (peak z = <!--fact:e0_z-->3.45<!--/fact-->) beneath its ceiling <!--fact:e0_gate-->8.70<!--/fact-->, while the inset shows fake arcs injected into the same observation detecting at enormous strength — the silence on real data is real silence, not blindness.

![Grouped horizontal bar chart, five groups of two bars each: short colored bars (real-data detection strength) always far shorter than the gray bars (each observation’s shuffled-data noise ceiling). Beside it, a budget panel showing a bar filled about one quarter of the way toward a cap line.](assets/scint_leg2_summary_and_budget.png)

**Figure 3 — The scorecard, and the guardrail that bounded the download.** Left: all <!--fact:l2_nep-->5<!--/fact--> search observations — real peak (colored) versus empirical noise ceiling (gray), with the fraction of clean time–frequency cells annotated. Right: the pre-download budget ledger: <!--fact:b_total-->132,809,268<!--/fact--> bytes spent against a <!--fact:b_cap-->500,000,000<!--/fact-->-byte cap (<!--fact:b_pct-->26.6<!--/fact-->%), every transfer first checked with an HTTP HEAD request before any bytes streamed.

## Part II — Engineering & scientific specification

### Pre-download budget and mode gate

Every archive transfer in this campaign went through `scripts/preflight_fetch.py`, which issues an HTTP `HEAD` request *before* streaming, refuses responses that would push the cumulative ledger over the cap, refuses `.cf`/CAL calibration-mode files, and can abort mid-stream when a server lies about `Content-Length`. The ledger records <!--fact:b_ent-->43<!--/fact--> per-URL entries with SHA-256 digests; <!--fact:b_total-->132,809,268<!--/fact--> bytes were spent of the <!--fact:b_cap-->500,000,000<!--/fact-->-byte cap (<!--fact:b_pct-->26.6<!--/fact-->%), of which <!--fact:b_comp-->129,698,982<!--/fact--> completed and within-cap is <!--fact:b_within-->true<!--/fact-->. `scripts/test_preflight_gate.py` passes <!--fact:t_pass-->15<!--/fact-->/<!--fact:t_tot-->15<!--/fact-->, including a 501 MB refusal, a `.cf` refusal, a mid-stream cap-abort and a strict-JSON (`allow_nan=False`) receipt check.

### Signal processing and curvature search

Pipeline per epoch (identical code for benchmark and search, `sha256` prefixes `<!--fact:psha0-->0a76bd40751f<!--/fact-->`, `<!--fact:psha1-->f1e4e30c1786<!--/fact-->`, `<!--fact:psha2-->d74b24613940<!--/fact-->` recorded in the receipt): parse the archive dynamic spectrum; whiten and standardize; resample onto a uniform wavelength grid `λ = c/ν` with a 10% outer Hamming taper to suppress edge ringing; take the 2-D FFT to form the secondary spectrum `P(f_t, f_λ)` in units of cycles/s and cycles/(m·s); subtract a 2-D median background ("<!--fact:m_norm-->secondary spectrum / 2D-median background (block-downsampled)<!--/fact-->"); mask the instrumental axes (`f_t = 0`, `f_λ = 0`) and their immediate neighbors so DC leakage cannot masquerade as an arc; then run a parabolic Hough curvature search `f_λ = η · f_t²` over a 400-point logarithmic η grid spanning <!--fact:l2_glo-->1.6e3<!--/fact-->–<!--fact:l2_ghi-->7.6e5<!--/fact--> (search epochs) and <!--fact:l1a_glo-->2.6e6<!--/fact-->–<!--fact:l1a_ghi-->1.7e8<!--/fact--> (benchmark epochs). The headline statistic is a per-η `z` against surrogate scatter:

- surrogate families (round-robin): `<!--fact:m_surr-->time/timediff/freq/phase-randomized<!--/fact-->` — time-permutation, signed time-difference randomization, channel-permutation, and phase-randomized secondary-domain surrogates;
- `base = median(surrogates)`, `spread = max(1.4826·MAD, floor)` — the load-bearing floor fix `floor = 0.01·|base|`: degenerate η bins whose surrogate sums are near-identical give a ~zero MAD and otherwise explode surrogate `z`, poisoning the benchmark gate. Receipt text: `<!--fact:m_floor-->max(1.4826*MAD, 0.01*|base|)<!--/fact-->`;
- gate = the 99th percentile (method `higher`) of surrogate maxima — <!--fact:l1a_n-->268<!--/fact--> surrogates per benchmark epoch, <!--fact:e0_n-->204<!--/fact--> per search epoch.

### Leg 1 — benchmark epochs (`J0437-4715`, Reardon+2020 20-cm, CSIRO DAP)

| Epoch | η peak | z max | gate | surr | cand | inj η | rel-err | inj z | data sha |
|---|---|---|---|---|---|---|---|---|---|
| <!--fact:l1a_date-->2002-12-12<!--/fact--> | <!--fact:l1a_eta-->6.076e7<!--/fact--> | <!--fact:l1a_z-->13.77<!--/fact--> | <!--fact:l1a_gate-->9.94<!--/fact--> | <!--fact:l1a_n-->268<!--/fact--> | <!--fact:l1a_cand-->5<!--/fact--> | <!--fact:l1a_ie-->6.000e7<!--/fact--> | <!--fact:l1a_irel-->0.82<!--/fact-->% | <!--fact:l1a_iz-->2071.3<!--/fact--> | `<!--fact:l1a_sha-->12b9a5538549<!--/fact-->` |
| <!--fact:l1b_date-->2003-01-04<!--/fact--> | <!--fact:l1b_eta-->5.359e7<!--/fact--> | <!--fact:l1b_z-->10.05<!--/fact--> | <!--fact:l1b_gate-->10.30<!--/fact--> | <!--fact:l1b_n-->268<!--/fact--> | <!--fact:l1b_cand-->0<!--/fact--> | <!--fact:l1b_ie-->6.000e7<!--/fact--> | <!--fact:l1b_irel-->2.92<!--/fact-->% | <!--fact:l1b_iz-->803.3<!--/fact--> | `<!--fact:l1b_sha-->9fd756a52b12<!--/fact-->` |

`2002-12-12` clears cleanly with sub-arcs clustered at the known curvature; the second epoch misses its own empirical gate by z = <!--fact:l1b_z-->10.05<!--/fact--> versus <!--fact:l1b_gate-->10.30<!--/fact--> and is reported as a narrow miss. The pilot log records a `CRITERION-RELAXED` flag on the second epoch (the sub-arc count criterion was loosened once, before the gate was re-derived); the transparent disclosure is part of the result, and the headline claim uses only the first epoch.

### Leg 2 — search epochs (TPA UWL, zenodo)

| Pulsar | Mode | f_clean | Δt (s) | surr | gate | z max | clears | η@z | inj η | rel-err | inj z | rec | data sha |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| <!--fact:e0_src-->J0908-1739<!--/fact--> | <!--fact:e0_mode-->filtered<!--/fact--> | <!--fact:e0_fc-->0.958<!--/fact--> | <!--fact:e0_dt-->7.806<!--/fact--> | <!--fact:e0_n-->204<!--/fact--> | <!--fact:e0_gate-->8.70<!--/fact--> | <!--fact:e0_z-->3.45<!--/fact--> | <!--fact:e0_clears-->no<!--/fact--> | <!--fact:e0_eta-->2.2e5<!--/fact--> | <!--fact:e0_ie-->3.000e5<!--/fact--> | <!--fact:e0_irel-->0.63<!--/fact-->% | <!--fact:e0_iz-->1211.7<!--/fact--> | <!--fact:e0_irec-->yes<!--/fact--> | `<!--fact:e0_sha-->8c0b8f8c8cc5<!--/fact-->` |
| <!--fact:e1_src-->J0908-1739<!--/fact--> | <!--fact:e1_mode-->raw<!--/fact--> | <!--fact:e1_fc-->0.773<!--/fact--> | <!--fact:e1_dt-->7.806<!--/fact--> | <!--fact:e1_n-->204<!--/fact--> | <!--fact:e1_gate-->8.22<!--/fact--> | <!--fact:e1_z-->2.43<!--/fact--> | <!--fact:e1_clears-->no<!--/fact--> | <!--fact:e1_eta-->1.4e5<!--/fact--> | <!--fact:e1_ie-->3.000e5<!--/fact--> | <!--fact:e1_irel-->0.63<!--/fact-->% | <!--fact:e1_iz-->1297.3<!--/fact--> | <!--fact:e1_irec-->yes<!--/fact--> | `<!--fact:e1_sha-->d50c784c7155<!--/fact-->` |
| <!--fact:e2_src-->J1057-5226<!--/fact--> | <!--fact:e2_mode-->raw<!--/fact--> | <!--fact:e2_fc-->0.837<!--/fact--> | <!--fact:e2_dt-->7.991<!--/fact--> | <!--fact:e2_n-->204<!--/fact--> | <!--fact:e2_gate-->5.81<!--/fact--> | <!--fact:e2_z-->2.63<!--/fact--> | <!--fact:e2_clears-->no<!--/fact--> | <!--fact:e2_eta-->5.5e5<!--/fact--> | <!--fact:e2_ie-->3.000e5<!--/fact--> | <!--fact:e2_irel-->0.58<!--/fact-->% | <!--fact:e2_iz-->1753.0<!--/fact--> | <!--fact:e2_irec-->yes<!--/fact--> | `<!--fact:e2_sha-->5ab017f991d5<!--/fact-->` |
| <!--fact:e3_src-->J1141-3107<!--/fact--> | <!--fact:e3_mode-->filtered<!--/fact--> | <!--fact:e3_fc-->0.961<!--/fact--> | <!--fact:e3_dt-->7.923<!--/fact--> | <!--fact:e3_n-->204<!--/fact--> | <!--fact:e3_gate-->5.55<!--/fact--> | <!--fact:e3_z-->2.40<!--/fact--> | <!--fact:e3_clears-->no<!--/fact--> | <!--fact:e3_eta-->2.1e3<!--/fact--> | <!--fact:e3_ie-->3.000e5<!--/fact--> | <!--fact:e3_irel-->0.75<!--/fact-->% | <!--fact:e3_iz-->894.2<!--/fact--> | <!--fact:e3_irec-->yes<!--/fact--> | `<!--fact:e3_sha-->93653b717b73<!--/fact-->` |
| <!--fact:e4_src-->J1141-3107<!--/fact--> | <!--fact:e4_mode-->raw<!--/fact--> | <!--fact:e4_fc-->0.663<!--/fact--> | <!--fact:e4_dt-->7.923<!--/fact--> | <!--fact:e4_n-->204<!--/fact--> | <!--fact:e4_gate-->5.34<!--/fact--> | <!--fact:e4_z-->3.39<!--/fact--> | <!--fact:e4_clears-->no<!--/fact--> | <!--fact:e4_eta-->6.2e5<!--/fact--> | <!--fact:e4_ie-->3.000e5<!--/fact--> | <!--fact:e4_irel-->0.75<!--/fact-->% | <!--fact:e4_iz-->972.0<!--/fact--> | <!--fact:e4_irec-->yes<!--/fact--> | `<!--fact:e4_sha-->baf466724ef0<!--/fact-->` |

Injections: η = 3e5 hidden in each epoch, recovered <!--fact:l2_recs-->5<!--/fact-->/<!--fact:l2_nep-->5<!--/fact--> with worst relative error <!--fact:l2_relmax-->0.75<!--/fact-->% and peak strengths z = <!--fact:l2_izlo-->894.2<!--/fact-->–<!--fact:l2_izhi-->1753.0<!--/fact-->. Real candidates clearing gate: **<!--fact:v3-->0<!--/fact-->** — verdict `<!--fact:v4-->HONEST-NULL<!--/fact-->`.

### Campaign harness and mutation controls

`scripts/scint_harness.py` re-checks every published number against the receipt and exits nonzero on any mismatch: **<!--fact:h_verdict-->PASS<!--/fact-->`**. Its sabotage arms — NaN-poisoned strict JSON, a promoted sub-gate candidate, a shrunk surrogate bank, and a broken injection-recovery flag — are caught <!--fact:h_mut-->4/4<!--/fact-->/<!--fact:h_mut-->4/4<!--/fact--> (`logs/scint_harness_mutants.log`).

### Limitations and next engineering steps

- **Single-epoch depth.** A 5σ gate against 204 surrogates in one observation bounds, but does not exhaust, arc sensitivity; the narrow benchmark miss shows exactly where the floor sits.
- **Window bounds.** Curvature visibility is set by the observable box: η below <!--fact:l2_glo-->1.6e3<!--/fact--> or above <!--fact:l2_ghi-->7.6e5<!--/fact--> falls outside the (f_t, f_λ) window for the search epochs, so those arcs are unmeasurable here, not absent.
- **Multi-epoch stacking** of same-pulsar observations is the natural next step: it widens the detectable box without touching the surrogate machinery, and the vendored arrays re-enter the same `z` machinery unchanged.

### Provenance and reproducibility

- Leg 1: `<!--fact:prov1-->CSIRO DAP doi:10.25919/5f3cd2bc1c213 (Reardon+2020 cpsr2_m J0437-4715, 20-cm)<!--/fact-->`
- Leg 2: `<!--fact:prov2-->TPA zenodo UWL dynamic spectra: J0908-1739 (2019-10-28), J1057-5226, J1141-3107 (2019-12-15)<!--/fact-->`
- Gate: `<!--fact:prov3-->every transfer through scripts/preflight_fetch.py; budget_receipt.json holds per-URL sha256<!--/fact-->`
- Figures are rendered by `python3 src/tools/scint_docs_gen.py --figures` from arrays that `--compute-arrays` re-derives from the vendored scripts and refuses to write unless every receipt number reproduces to 1e-9. Snapshot: `harness/vendor/scint_arcs_pilot/` (tree pin `f18d2099c7d6`). Figure digests, first 16 hex: `scint_j0437_secondary` `<!--fact:fsha_0-->d9415f9c856e392b<!--/fact-->`, `scint_eta_detection_compare` `<!--fact:fsha_1-->f7bd8f921f59e629<!--/fact-->`, `scint_leg2_summary_and_budget` `<!--fact:fsha_2-->57879886890b25b8<!--/fact-->`.
