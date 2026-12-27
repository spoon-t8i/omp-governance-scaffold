# ASKAP RACS-low2 Stokes V Pulsar-Governance Audit (Modules 1-6) - Engineering Report
*Engineering track. Sibling plain-English track:*
[`docs/plain-english/askap-racs-low2-stokesv-governance.md`](../plain-english/askap-racs-low2-stokesv-governance.html) · [Home](../index.html).*

Every number below is recomputed from `harness/vendor/askap_racs_low2/` at build time by `src/tools/askap_docs_gen.py` +
`src/tools/askap_vendor.py`; the generator holds no metric literals. The snapshot is digest-pinned at source HEAD
`60a4758` (`12` files) against the source repo's `run/preflight/SHA256SUMS`.
The source audit repo is local-only (0 git remotes); the vendored receipts are its public record.

## Module 1 - Catalog ingest and spatial-tile splits
Table `AS110.racs_low2_v_v01` fetched over CDS TAP: `221 × 55` rows (`221` x `55`)
(csv `sha256[:12]=74528235bf8d`, `20` tables discovered, paired Stokes I release
`AS110.racs_low2_v02` = `5,324,477` rows noted but not ingested). Splits are seeded
(seed `20261226`) tile-groups of `field_id` with a `300.0"` adjacency radius; rows `133/44/44`:

| split | rows | tiles |
|---|---|---|
| train | 133 | 97 |
| val | 44 | 28 |
| test | 44 | 32 |

Isolation: `10,262.6"` minimum cross-split separation, `0` tile overlap,
`0` row-hash overlap, `0` source-id overlap - every row assigned exactly once.

Because the paired Stokes I release (`AS110.racs_low2_v02`, `5,324,477` rows) was recorded but
never ingested, the train-derived `LEAK_ABS` / `LEAK_FRAC` floors and the bright-Stokes-I-
neighbour veto (`LEAKAGE_SUSPECT`) act as a **bounded substitute** for the full instrumental
leakage characterization, not a complete one.
## Module 2 - Control-matched cross-arms and the signed-to-absolute amendment
Two cross-match arms (`gaia_dr3`, `catwise_allwise`) share the sealed ceiling rule
`k_max = floor(alpha x N_ctrl)` with `alpha = 0.025` on `N_ctrl = 44` controls, radii
`6.0" / 3.0"`. Controls are `sec(delta)`-weighted coordinate shifts at `30.0'`
(true shift `1800"`), a `300×` ratio of shift to largest real radius,
`k_max = 1` observed on both arms. On the test split Gaia matched `61.4%`
real vs `13.6%` shifted positions (`77.8%` reduction); CatWISE/AllWISE
`65.9%` vs `47.7%` (`27.6%`).
The original `snr_V` threshold used *signed* `p95(train)` = `28.389`, which discarded the
negative (left-circular) tail. The pre-registered amendment re-derives the cut as `p95(train |snr_V|)`
= `33.067` - train-only, floors otherwise untouched.
## Module 3 - Optically-dark classification and the claim-bearing lead
After the amendment, `7 val and 10 test` optically-dark rows are evaluated and exactly one lead clears
every locked floor: `RACS_1110+43` (RA `166.3415`, Dec `43.5270`, polarity `-V`,
`snr_V = -102.415928`, `abs_fvpi = 48.66%`, row-hash `bed70bef9cf8`) - status
`N1-CLAIM-BEARING-LEAD` (`0` pre-amendment, `1` post). No floors were retuned in Module 3; measured
max-shift-to-radius ratio `300.0x` exceeds the preregistered `100` floor.
![Every source the survey detected in circular polarisation: how significant the detection looks under the sign-bearing convention along the bottom, how strongly circularly polarised the source is up the side. The starred lead is a loud left-handed signal: the retired signed cut discarded it, the amended absolute cut keeps it](../assets/askap/stokesv_snr_polarization.png)

## Module 4 - Sign-invariant operating-point sweep and novelty vet
`36 operating points` = `snr` percentiles x frac-floor multipliers `[1.0, 3.0, 5.0]` x alpha grid
`[0.001, 0.01, 0.025, 0.1]`; the locked point is `snr_p95|frac_x3|a0.025` (floor `37.4610%`,
`12` null points). All `36` points are `sign_invariant` (re-derived under both sign
conventions, same marginal). The lead is the sole test-split lead across the grid: `SOLE-TEST-LEAD-STABLE`.
The CDS/SIMBA novelty query stayed `TAP-UNRESOLVED` (0 live queries resolved), and Module 6 records
that honestly instead of synthesizing an answer: a failed observation is not a negative
observation.
## Module 5 - Gaia DR3 proper-motion epoch propagation and stellar veto
Gaia DR3 `778947608243864320` (`pmra = -4339.8496 mas/yr`, `pmdec = 960.6961 mas/yr`,
parallax `203.8323 mas` => `4.906` pc) is propagated from ref epoch `2016.0`
to the per-row `scan_start_mjd = 59659.60972` (RACS epoch `2022.21796`). Separation to
`RACS_1110+43`: `27.834"` static -> `2.292"` propagated (`12.14x`,
total pm `4.44"/yr`). Propagated separation <= 3.0" fires `PM-MATCHED-STELLAR`.
`RACS_1110+43` is thereby **retired by a high-confidence proper-motion match to Gaia DR3
`778947608243864320` (`WX UMa`)** - the claim chronology is `0 -> 1 -> 0`: the signed cut masked
the row (pre-amendment count `0`), the `|snr_V|` amendment uncovered it (`1`),
and the per-row proper-motion propagation retired it (post-veto `0` test, `0` val).

**Evidentiary boundaries.** A propagated `2.292"` match to a known nearby radio-active
M-dwarf (`4.906` pc) is strong supporting evidence for the stellar-veto reading, but
a positional cone match alone does not formally prove physical emission origin. A full causal
attribution would additionally incorporate positional error ellipses, local Gaia source density
and an explicit chance-coincidence probability (`P_cc`); none of those is computed here and no
`P_cc` value is asserted.
![How far the radio tile sits from the Gaia star as the sky moves: far outside the locked match circle at the Gaia reference epoch, inside it at the survey scan moment, and outside again by the survey midpoint and the survey end - the match is a coordinate accident that exists only at one epoch](../assets/askap/wx_uma_epoch_separation.png)

## Module 6 - Final cross-module review packet
Verdict `MODULES-1-5-CONSISTENT`: `119/119` headline keys re-derived with `0`
drift, `16/16` cross-module checks agree, `0` path leaks, and the packet issues
0 live network queries (synthesis-only). The vendored pin audit re-verifies
`775/775` `SHA256SUMS` digests; the sabotage ledger grades `13/13` mutants under
the law "exact failure token + green control on clean overlay copy".
## Vendored rulebook (locked laws, quoted)
- **Epoch law.** RACS-low2 carries a per-row `scan_start_mjd`; `t_racs` for every optically
- **Propagation law.** For each pinned Gaia DR3 row with non-null `pmra`/`pmdec`
- **Veto law.** `PM-MATCHED-STELLAR` iff any propagated separation <= 3.0" (the locked
- **Cone law.** Live ESA Gaia DR3 TAP (`gaiadr3.gaia_source`, the Module 2-verified table)
- **Gate M5G.** Independent re-derivation of `ra_prop`, `dec_prop`, both separations, every
- **Mutants.** M11 zeroes every pinned `pmra`/`pmdec` (with manifest digests re-pinned) ->

## Verification ledger

| check | value |
|---|---|
| source HEAD | 60a4758 |
| vendored files / SHA256SUMS pins | 12 / 775 |
| cross-module agreements | 16/16 |
| headline keys / drift | 119/119 / 0 |
| pin re-verification | 775/775 |
| mutant ledger | 13/13 |
| path leaks | 0 |
| post-veto test claim-bearing | 0 new pulsars |

## Reproduce
```bash
python3 src/tools/askap_vendor.py --verify-vendor
python3 src/tools/askap_docs_gen.py --check
bash harness/docs_gate.sh
```
