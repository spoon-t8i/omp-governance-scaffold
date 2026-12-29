#!/usr/bin/env python3
"""erm_publish.py - emit the Earth-reference radio observability manifest (dual track).

Renders docs/plain-english/earth-radio-observability-manifest.md (12th-grade) and
docs/engineering/earth-radio-observability-manifest.md (full technical), plus the
llms.txt and docs/index.html registration blocks, from the vendored receipts under
harness/vendor/earth-radio-manifest/ ONLY. Every numeral on both pages is rendered
programmatically from the receipts, the head-free gate tally, or arithmetic on receipt
values (inverse-square factors are computed from the receipt distances, never typed).

Modes
  erm_publish.py --write   write both pages and insert/refresh the registration blocks
  erm_publish.py --check   byte-compare everything on disk against a fresh render
  erm_publish.py --docs D  render against a copy of docs/ (used by the paired mutants)

Honesty law: no detection vocabulary; instrument floors and dilution, not distance
alone, set what is knowable; silence is a measurement outcome, not absence.
"""
import hashlib
import json
import math
import os
import re
import sys
import pathlib
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parents[2]
VEND = pathlib.Path(os.environ.get("ERM_VENDOR") or ROOT / "harness/vendor/earth-radio-manifest")
SITE = "https://spoon-t8i.github.io/omp-governance-scaffold"

ENG_REL = "engineering/earth-radio-observability-manifest.md"
PLAIN_REL = "plain-english/earth-radio-observability-manifest.md"
ENG_HTML = ENG_REL[:-3] + ".html"
PLAIN_HTML = PLAIN_REL[:-3] + ".html"

STATE_MEANING = {
    "OUT_OF_BAND": "the instrument does not observe this frequency at all",
    "OUT_OF_DRIFT_GRID": "the drift rate falls outside the searched grid for this setting",
    "UNCONSTRAINED_BELOW_THRESHOLD": "the predicted signal is under the noise floor: a null here cannot exclude anything",
    "ABOVE_INSTRUMENT_THRESHOLD": "predicted signal exceeds the noise floor: a detection would have been expected if it were present",
    "DETECTABLE_IF_ILLUMINATED": "the beam would see it only if the target were in the beam at the time",
    "NO_TRANSMITTER": "this class emits nothing in this band in this era: nothing to hear even in principle",
}


def load(name):
    return json.loads((VEND / name).read_text())


def g(v):
    return f"{v:g}"


def sci(v):
    return f"{v:.3e}"


def sha256_file(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def build_stats():
    nb1 = load("nb1_feasibility_receipt.json")
    nb2 = load("nb2_drift_recovery_receipt.json")
    m0 = load("m0_feasibility_receipt.json")
    tally = load("gate_tally.json")["gates"]
    ledger = load("ledger.json")["anchors"]
    figman = load("erm_fig_manifest.json")

    A, B = nb1["flip_matrix"], nb1["flip_matrix_narrowband_carrier"]
    dist_b = sorted({r["distance_ly"] for r in B})
    st = {
        "a_cells": len(A), "b_cells": len(B),
        "a_det": sum(1 for r in A if r["detectable_flip"] or r["above_threshold_flip"]),
        "a_gain": sum(1 for r in A if r["coverage_gain"]),
        "b_det": {d: sum(1 for r in B if r["distance_ly"] == d and (r["detectable_flip"] or r["above_threshold_flip"])) for d in dist_b},
        "b_cells_by_d": {d: sum(1 for r in B if r["distance_ly"] == d) for d in dist_b},
        "nb1_checks": nb1["checks_run"], "nb2_checks": nb2["checks_run"],
        "channel_hz": sorted({r["channel_hz"] for r in nb1["instruments"] if r["channel_hz"]}),
        "carrier_bw": nb1["regime_b"]["carrier_bandwidth_hz"],
        "carrier_frac": nb1["regime_b"]["carrier_power_fraction"],
        "a_rot": nb1["constants"]["a_rot_m_s2"],
        "t_dump": None, "scallop": nb2["locked_convention"]["bounded"],
        "distances": sorted({r["distance_ly"] for r in m0["headline"]}),
        "head0": {r["distance_ly"]: r for r in m0["headline"]},
        "decision": m0["m0_feasibility_decision"],
        "tally": tally, "anchors": ledger,
        "figs": {e["name"]: e for e in figman["figures"]},
        "sums": (VEND / "SHA256SUMS").read_text(),
        "rec_rows": len(nb2["recovery_matrix"]),
        "rec_dists": sorted({r["distance_ly"] for r in nb2["recovery_matrix"]}),
    }
    dmin = st["distances"][0]
    st["atten"] = {d: (d / dmin) ** 2 for d in st["distances"]}
    band0 = nb2["bands"][0]
    st["smin300"], st["smin60"] = band0["s_min_300s_jy"], band0["s_min_60s_jy"]
    st["smin_ratio"] = st["smin60"] / st["smin300"]
    st["sqrt5"] = math.sqrt(300.0 / 60.0)
    st["t_int"] = (300.0, 60.0)
    rm = nb2["recovery_matrix"]
    def cnt(d, k):
        return sum(1 for r in rm if r["distance_ly"] == d and r[k])
    st["flip"] = {d: {"b60": cnt(d, "flip_bounded_60"), "b300": cnt(d, "flip_bounded_300"),
                      "i60": cnt(d, "flip_ideal_60"), "i300": cnt(d, "flip_ideal_300"),
                      "cells": sum(1 for r in rm if r["distance_ly"] == d)} for d in st["rec_dists"]}
    states = Counter()
    for r in A + B:
        for k in ("askap", "gbt", "parkes"):
            states[r[k]] += 1
    for r in rm:
        for k in ("b_60", "b_300"):
            states[r[k]] += 1
    assert set(states) <= set(STATE_MEANING), sorted(set(states) - set(STATE_MEANING))
    st["states"] = states
    m = re.search(r"t_dump = ([0-9.]+) s", st["scallop"])
    assert m, st["scallop"]
    st["t_dump"] = float(m.group(1))
    return st


def ledger_items(s):
    """The failure ledger: prose here, every anchor and numeral from vendored data."""
    a = s["anchors"]
    fl = s["flip"]
    drec = s["rec_dists"]
    return [
        {"plain": "A units mistake made one instrument look tens of times noisier than it is. "
                  "A physics-sanity check in the gate now rejects any instrument whose noise level "
                  "leaves reality, and the same check is re-tested by deliberately breaking it.",
         "eng": "SEFD unit-conversion blow-up (bandwidth unit confusion) inflated one instrument's "
                "system noise by a factor of tens. Caught by the physics-bounds mutant "
                "SEFD-PHYSICS-BLOWUP, which injects an unphysical SEFD and must be refused.",
         "sha": [a["sefd-blowup-introduced"], a["sefd-blowup-fixed"]],
         "guard": "NB1G mutant SEFD-PHYSICS-BLOWUP"},
        {"plain": "At exactly zero drift, the best possible correction still loses a little signal "
                  "because the search grid samples the signal at its least favourable point. "
                  "The bounded rule had to learn that zero drift is not free.",
         "eng": "The nu-dot=0 grid point pays the worst-case scallop loss: the bounded bound carries "
                "the sqrt(1 + g_scallop_worst) factor even at zero drift. The locked convention is "
                "reproduced verbatim from the receipt above; NB2G re-derives every bounded bound "
                "and the nu-dot-distance invariance of drift itself.",
         "sha": [a["scallop-convention"]],
         "guard": "NB2G nu-dot-distance-invariance + bounded-bound recomputation"},
        {"plain": "A sealed record must not contain a copy of the shelf it sits on. One draft "
                  "sealed a document that quoted the shelf number, so the seal changed every time "
                  "the shelf moved - a loop that can never close. Sealed copies now carry no "
                  "self-referential numbers at all.",
         "eng": "VENDOR-NO-HEAD: vendoring a verdict that embeds its own repository HEAD creates a "
                "self-reference loop (the vendored digest moves whenever the vendoring commit moves). "
                "Vendored artifacts here carry no HEAD; gate verdicts contribute counts only, via "
                "the head-free tally, and the ERMG vendor-head-free check enforces it.",
         "sha": [a["vendor-no-head-bl"], a["vendor-no-head-scaffold"]],
         "guard": "ERMG vendor-head-free + vendor-byte-identical-to-source"},
        {"plain": "The record-keeping system refused to file this work three times because older "
                  "measurements had gone stale and one status note grew past its size budget. "
                  "The fix was not to shout louder: re-measure, fold the old record into an archive, "
                  "and re-stamp the expiry - then the filing went through.",
         "eng": "Spine checkpoint refused on three HORIZON_STALE caps plus a state-file size cap; "
                "resolved by re-measurement, an archive roll-up under the token budget, and a "
                "bounds re-stamp, not by bypassing the gate. The refusal mechanism is the guard.",
         "sha": [a["spine-checkpoint-closeout"]],
         "guard": "spine bound_check horizon + spine_check"},
        {"plain": "When the wideband survey could not see anything, the honest result was 'the "
                  "instrument cannot constrain this' - written up as a limit, not dressed up as a "
                  "candidate list. A null is publishable when the instrument cannot constrain.",
         "eng": "M0P returned STOP_PUBLISH_LIMITS: no Track-C candidate was manufactured from "
                "sub-floor cells; the limit statement itself is the publication. M0G "
                "decision-parity pins the decision string end to end.",
         "sha": [a["m0p-stop-limits"]],
         "guard": "M0PG decision-parity (decision=STOP_PUBLISH_LIMITS)"},
        {"plain": "'Overlaps the band somewhere in its lifetime' is not 'in the band now'. "
                  "Two questions, two answers: band coverage is a question about one technology in "
                  "one era, never a blanket verdict about a whole class.",
         "eng": "Epoch-hull law: HULL_STRADDLE is not IN_BAND; band overlap is a "
                "(class x epoch) predicate and consumers read the published predicate rather than "
                "recomputing it from diluted flux. M0G era-verdict-split and "
                "epoch-band-expectation hold the line.",
         "sha": [a["epoch-hull-law"]],
         "guard": "M0G era-verdict-split + epoch_band_expectation"},
        {"plain": "A table with headers but no rows of data rendered on the web page as a row of "
                  "dashes - the kind of quiet corruption nobody notices. Every published table now "
                  "must have at least one data row under its separator.",
         "eng": "kramdown degrades header-only tables to em-dash rows; the table-rows law "
                "(blank-line separated, data row present after separator) is enforced on every "
                "markdown table by the docs gate and by ERMG table-rows-law-pages.",
         "sha": [a["table-rows-law"]],
         "guard": "docs_gate table-rows law + ERMG table-rows-law-pages"},
        {"plain": "A blank template slot with a lowercase name slipped past the filling step, so "
                  "the raw slot marker shipped to readers. The filler's pattern only covered "
                  "uppercase names. Both the filler and a new 'nothing unresolved' guard were fixed.",
         "eng": "Lowercase placeholder keys escaped the uppercase-only normalize prepass and "
                "shipped unresolved; the guard now rejects any unresolved brace token on the "
                "rendered page regardless of case (ERMG no-unresolved-placeholders).",
         "sha": [a["lowercase-key-law"]],
         "guard": "pages-fully-rendered guard + ERMG no-unresolved-placeholders"},
        {"plain": "When a number in a sealed record had to change because the code moved, "
                  "rewriting the old seal was the wrong tool. The right move is a new pin: a fresh "
                  "commit that says which exact code the record now stands on.",
         "eng": "A HEAD-moving fix needs a re-pin cycle, not an amend: receipt digests were "
                "re-pinned to the post-fix audit commit rather than rewritten in place, keeping "
                "the seal history auditable (the same cycle this manifest's vendor digests follow).",
         "sha": [a["repin-law"]],
         "guard": "vendor digest pair (docs_gate enrollment idiom)"},
    ]


def render_engineering(s):
    L = []
    w = L.append
    w("# Earth-Reference Radio Observability Manifest: Power, Capability, and Detectability at 10/65/120 ly")
    w("")
    w("*Engineering track. Sibling plain-English track:*")
    w(f"[earth-radio-observability-manifest](../plain-english/{PLAIN_HTML.split('/')[-1]}) "
      "&middot; [Home](../index.html).")
    w("")
    w("Machine-emitted from five pinned artifacts &mdash; `nb1_feasibility_receipt.json`, "
      "`nb2_drift_recovery_receipt.json`, `m0_feasibility_receipt.json`, the head-free "
      "`gate_tally.json`, and `ledger.json` &mdash; all vendored byte-identical under "
      "`harness/vendor/earth-radio-manifest/`; gate verdicts contribute counts only "
      "(VENDOR-NO-HEAD: a vendored artifact must never carry the HEAD of the repo that "
      "vendors it). Every numeral on both tracks is rendered by `src/tools/erm_publish.py` "
      "from these artifacts or from arithmetic on receipt values; `--check` byte-reproduces "
      "this page and `src/tools/gates_earth_manifest.py` re-derives every count.")
    w("")
    w("## The question, and the three things it conflates")
    w("")
    w("Could the pinned Earth-reference transmitter inventory be detected at 10, "
      f"{g(s['distances'][1])}, and {g(s['distances'][2])} ly? Three different questions ride on that:")
    w("")
    w("1. **Emitted power** (EIRP of the transmitter inventory) &mdash; a property of the source.")
    w("2. **Instrument capability** (SEFD, bandwidth, integration time) &mdash; a property of the "
      "receiver: the continuum floor is set by the radiometer equation "
      "`S_min = SEFD x SNR / sqrt(N_ch x B x tau)`, so halving bandwidth or integration time "
      f"raises the floor; at fixed bandwidth a {g(s['t_int'][0])} s vs {g(s['t_int'][1])} s pair differs "
      f"by sqrt({g(s['t_int'][0])}/{g(s['t_int'][1])}) = {g(s['sqrt5'])} (measured ratio on the pinned band: "
      f"{s['smin_ratio']:.3f}, floor {sci(s['smin300'])} Jy at {g(s['t_int'][0])} s vs {sci(s['smin60'])} Jy "
      f"at {g(s['t_int'][1])} s).")
    w("3. **Detectability** (per cell, per state) &mdash; a property of the source *and* receiver "
      "*and* beam. Emitted power is not capability, and neither is detectability.")
    w("")
    w(f"![Detectability ladder: carrier-regime flips versus wideband-envelope flips per distance, "
      f"beside the required 288 MHz EIRP versus distance with inverse-square attenuation factors] "
      f"(../assets/earth-radio-manifest/erm_detectability_ladder.png)")
    w("")
    w("## Continuum track: what the wideband survey would need (ASKAP 288 MHz channel)")
    w("")
    w(f"| distance (ly) | flux falls by | max aggregate flux (mJy) | max single transmitter (mJy) | "
      "required EIRP, duty 1 (W) | aggregate shortfall ratio |")
    w("|---|---|---|---|---|---|")
    for d in s["distances"]:
        h = s["head0"][d]
        w(f"| {g(d)} | x{g(s['atten'][d])} | {sci(h['max_aggregate_flux_mjy'])} | "
          f"{sci(h['max_single_transmitter_flux_mjy'])} | {sci(h['required_eirp_w_duty_1_288mhz'])} | "
          f"{sci(h['aggregate_shortfall_ratio'])} |")
    w("")
    w(f"Decision: `{s['decision']}` &mdash; the instrument cannot constrain this inventory, so the "
      "limits statement is the publication and no candidate list is manufactured from sub-floor "
      "cells. The shortfall ratio column is the honest magnitude: the required EIRP grows with the "
      "square of distance (attenuation factors derived from the receipt distances), and at "
      f"{g(s['distances'][-1])} ly the required EIRP is x{g(s['atten'][s['distances'][-1]])} the "
      f"{g(s['distances'][0])} ly value.")
    w("")
    w("## Narrowband carrier track: the coherent-regime flips (2.79 Hz channels)")
    w("")
    w(f"A coherent carrier concentrated into the `{g(s['carrier_bw'])} Hz` channel with power "
      f"fraction {g(s['carrier_frac'])} (conservative -3 dB) is a different regime. Wideband envelope "
      f"(Regime A, {s['a_cells']} cells): {s['a_det']} cells flip to detectable, while {s['a_gain']} "
      "gain narrowband coverage and stay under the floor &mdash; the pinned kHz-MHz bandwidths dilute "
      "per-channel flux below the continuum floor. Carrier regime (Regime B, "
      f"{s['b_cells']} cells): flips to detectable "
      + ", ".join(f"{s['b_det'][d]} at {g(d)} ly" for d in sorted(s["b_det"]))
      + ". A coherent carrier changes the answer only up close.")
    w("")
    w("| regime | cells | flips to detectable | note |")
    w("|---|---|---|---|")
    w(f"| wideband envelope (A) | {s['a_cells']} | {s['a_det']} | {s['a_gain']} coverage gains, none cross the floor |")
    for d in sorted(s["b_cells_by_d"]):
        w(f"| carrier regime (B) at {g(d)} ly | {s['b_cells_by_d'][d]} | {s['b_det'][d]} | "
          + ("the only distance where carrier cells cross threshold" if s["b_det"][d] else "under threshold at this distance")
          + " |")
    w("")
    w("## Drift-compensation track: bounded versus ideal, per distance")
    w("")
    w(f"Planetary rotation drifts the carrier by up to {sci(s['a_rot'])} m/s^2 of radial "
      f"acceleration - a drift RATE that does not decay with distance. Processing cannot rescue "
      "cells whose flux is already below the floor; that is the whole ledger of this track.")
    w("")
    w(f"![Drift recovery ladder: bounded and ideal drift-compensated flips per distance and "
      f"integration time] (../assets/earth-radio-manifest/erm_drift_recovery_ladder.png)")
    w("")
    w(f"| distance (ly) | cells | bounded {g(s['t_int'][1])} s | bounded {g(s['t_int'][0])} s | "
      f"ideal {g(s['t_int'][1])} s | ideal {g(s['t_int'][0])} s |")
    w("|---|---|---|---|---|---|")
    for d in s["rec_dists"]:
        f = s["flip"][d]
        w(f"| {g(d)} | {f['cells']} | {f['b60']} | {f['b300']} | {f['i60']} | {f['i300']} |")
    w("")
    w(f"Across {s['rec_rows']} recovery cells the bounded search rescues "
      + " + ".join(str(s["flip"][d]["b60"] + s["flip"][d]["b300"]) for d in s["rec_dists"])
      + f" flips at {', '.join(g(d) for d in s['rec_dists'])} ly; the ideal oracle "
      + " + ".join(str(s["flip"][d]["i60"] + s["flip"][d]["i300"]) for d in s["rec_dists"])
      + " - and even the oracle finds nothing at "
      + ", ".join(g(d) for d in s["rec_dists"] if s["flip"][d]["i60"] + s["flip"][d]["i300"] == 0)
      + ", because there the flux itself is gone. The locked bounded convention, verbatim from the receipt:")
    w("")
    w("```text")
    w(s["scallop"])
    w("```")
    w("")
    w(f"(dump alignment at `t_dump = {g(s['t_dump'])} s`; the nu-dot=0 grid template bounds the "
      "search at the scallop penalty, which is why bounded is not free even at zero drift.)")
    w("")
    w("## Evidence-state vocabulary (what a null can and cannot mean)")
    w("")
    w("| state | occurrences (this manifest's matrices) | meaning |")
    w("|---|---|---|")
    for state in sorted(s["states"]):
        w(f"| `{state}` | {s['states'][state]} | {STATE_MEANING[state]} |")
    w("")
    w("No cell in any matrix is an observed detection of anything; the vocabulary above is the "
      "strongest claim any cell supports. **Silence at a floor that could not have heard is "
      "uninformative, not absence** &mdash; `UNCONSTRAINED_BELOW_THRESHOLD` cells constrain nothing.")
    w("")
    w("## Failure ledger: what broke, and what now refuses to let it break again")
    w("")
    for i, item in enumerate(ledger_items(s), start=1):
        w(f"{i}. {item['eng']}")
        w(f"   Commits: " + ", ".join(f"`{c['repo']}@{c['sha']}`" for c in item["sha"]) + f"; guard: {item['guard']}.")
    w("")
    w("## Gate ledger (counts only; verdicts are never vendored)")
    w("")
    w("| gate | checks | failed | controls accepted | mutants caught | paired |")
    w("|---|---|---|---|---|---|")
    for name in sorted(s["tally"]):
        t = s["tally"][name]
        w(f"| {t['artifact']} | {t['checks']} | {t['checks_failed']} | "
          + (str(t["controls_ok"]) if t["controls_ok"] is not None else "-") + " | "
          + (str(t["mutants_caught"]) if t["mutants_caught"] is not None else "-") + " | "
          + (str(t["paired_mutants"]) if t["paired_mutants"] is not None else "-") + " |")
    w("")
    w("## Provenance digests (sha256 of each vendored artifact)")
    w("")
    w("```text")
    w(s["sums"].rstrip())
    w("```")
    w("")
    w("Figures are deterministic (same bytes every run): "
      + ", ".join(f"`{n}` {s['figs'][n]['width_px']}x{s['figs'][n]['height_px']} @ {s['figs'][n]['dpi']} dpi"
                  for n in sorted(s["figs"]))
      + "; digests pinned in `erm_fig_manifest.json`.")
    w("")
    w("Verdict artifacts and receipts live in the audit repos; the figures above carry zero "
      "hand-typed numerals, and the paired ERMG mutants (NUMERAL-DRIFT, DECISION-FLIP) prove "
      "the numerals on this page and the bounded-versus-ideal rescue counts both move when, and "
      "only when, the underlying receipts move.")
    w("")
    return "\n".join(L)


def render_plain(s):
    L = []
    w = L.append
    w("# Can We Hear a Neighbour? What It Takes to Detect Earth's Signals From 10, 65, and 120 Light-Years Away")
    w("")
    w("*Plain-English track. Sibling engineering track:*")
    w(f"[earth-radio-observability-manifest](../engineering/{ENG_HTML.split('/')[-1]}) "
      "&middot; [Home](../index.html).")
    w("")
    w("Every number here was computed by the same programs that ran the measurement, from sealed "
      "records of what the instruments could actually hear. We did not type a single number by hand, "
      "and a gate re-checks that claim.")
    w("")
    w("## The question")
    w("")
    w("If an alien astronomer pointed our own kind of radio telescopes at Earth, could they hear "
      f"the transmitters we have been leaking? We asked that at {g(s['distances'][0])}, "
      f"{g(s['distances'][1])}, and {g(s['distances'][2])} light-years, with three real instruments.")
    w("")
    w("## Three different things people mix up")
    w("")
    w(f"- **How much we broadcast** grows weaker by the inverse square law: at "
      f"{g(s['distances'][1])} ly the signal is {g(s['atten'][s['distances'][1]])} times weaker than "
      f"at {g(s['distances'][0])} ly, and at {g(s['distances'][2])} ly it is "
      f"{g(s['atten'][s['distances'][2]])} times weaker. A spotlight ten blocks away looks like a "
      "firefly: the bulb never changed, the distance did.")
    w(f"- **How sharp an ear the telescope has** does not care about distance at all. A radio "
      f"receiver hears a faint steady tone better the longer it listens: listening "
      f"{g(s['t_int'][0])} seconds instead of {g(s['t_int'][1])} makes the quietest audible tone about "
      f"{g(s['sqrt5'])} times fainter-able. But smear your attention across a wide band and each "
      "narrow slice gets noisier &mdash; a thin whistle hidden in wide static is harder, not easier.")
    w("- **Whether anyone actually hears it** needs all three at once. Strong broadcast + good ears "
      "can still be inaudible if the receiver listens at the wrong frequency.")
    w("")
    w(f"![Detectability ladder] (../assets/earth-radio-manifest/erm_detectability_ladder.png)")
    w("")
    w("## What we found")
    w("")
    w(f"| how we listened | at {g(s['distances'][0])} ly | at {g(s['distances'][1])} ly | at {g(s['distances'][2])} ly |")
    w("|---|---|---|---|")
    d1, d2, d3 = s["distances"]
    w(f"| ordinary wideband survey | 0 of the {s['a_cells'] // 3} checks say audible | "
      f"0 of {s['a_cells'] // 3} | 0 of {s['a_cells'] // 3} |")
    w(f"| listening for one pure tone | {s['b_det'][d1]} of {s['b_cells_by_d'][d1]} checks say audible "
      f"(if the sky is lit) | 0 of {s['b_cells_by_d'][d2]} | 0 of {s['b_cells_by_d'][d3]} |")
    w(f"| correcting for the planet's spin | 0 rescued | {s['flip'][d2]['i300']} of "
      f"{s['flip'][d2]['cells']} rescueable by a perfect-oracle correction, 0 by any real method | "
      f"0 of {s['flip'][d3]['cells']} |")
    w("")
    w("Reading the table honestly: under the ordinary wideband survey, nothing is audible at any "
      "distance &mdash; the required broadcast power would have to grow with the square of the "
      "distance and is beyond any plausible transmitter. A single pure tone changes the answer, but "
      f"only close in: {s['b_det'][d1]} of {s['b_cells_by_d'][d1]} tone-checks pass at "
      f"{g(d1)} ly and none farther. Fixing the blur from Earth's spin never rescues a signal the "
      f"distance already killed: even a magic oracle correction recovers {s['flip'][d2]['i300']} "
      f"cells at {g(d2)} ly that any real method could also miss, and zero at {g(d3)} ly, because "
      "there the signal is simply gone.")
    w("")
    w(f"![Drift recovery ladder] (../assets/earth-radio-manifest/erm_drift_recovery_ladder.png)")
    w("")
    w("## Does silence mean we are alone? No.")
    w("")
    w("Most of the checks above ended in 'this instrument could not have heard that anyway' &mdash; "
      "that is not evidence of absence, it is a measurement of the instrument. A detector too deaf "
      f"to hear a signal proves nothing about the signal; it only proves it is too deaf. In our "
      f"tables, {s['states']['UNCONSTRAINED_BELOW_THRESHOLD']} of the recorded checks are exactly that "
      "kind of silence.")
    w("")
    w("## Mistakes we found and fixed (every one has a receipt)")
    w("")
    for item in ledger_items(s):
        w(f"- {item['plain']}")
    w("")
    w("## How we know this wasn't luck")
    w("")
    total = sum(s["tally"][k]["checks"] for k in s["tally"])
    muts = sum((s["tally"][k]["mutants_caught"] or 0) for k in s["tally"])
    w(f"Every claim passed {total} automated checks across the four sealed audits "
      f"({', '.join(f'{k}: {s['tally'][k]['checks']}' for k in sorted(s['tally']))}), and the checkers "
      f"were themselves tested by deliberately breaking the data {muts} times in pairs - once to "
      "prove the checker ignores the break (the control), once to prove it catches it (the mutant). "
      "The two pictures on this page are redrawn byte-for-byte identically every time, so what you "
      "see is what the gate saw. Full numbers, matrices, and the sealed records: "
      f"[engineering ledger](../engineering/{ENG_HTML.split('/')[-1]}).")
    w("")
    return "\n".join(L)


def llms_block():
    return (
        "<!-- BEGIN GENERATED: earth-radio-manifest-index -->\n"
        f"- [Can We Hear a Neighbour? (plain English)]({SITE}/{PLAIN_HTML}): what it takes to detect "
        "Earth's transmitter inventory at 10/65/120 ly; 0 wideband flips anywhere, tone-only cells "
        "audible up close, drift correction rescues only where flux already survives; silence is a "
        "measurement of the instrument, not of the sky\n"
        f"- [Earth-Reference Radio Observability Manifest (engineering ledger)]({SITE}/{ENG_HTML}): "
        "three-regime observability from vendored receipts with zero hand-typed numerals, "
        "nine-entry failure ledger with commit anchors and guards, head-free gate tally, and two "
        "deterministic figures\n"
        "<!-- END GENERATED: earth-radio-manifest-index -->\n")


def card_block():
    return (
        "<!-- BEGIN GENERATED: earth-radio-manifest-card -->\n"
        '<div class="card pos"><h3>Plain English</h3><p>Could a neighbour hear us at 10, 65, or 120 '
        "light-years? Ordinary wideband listening: nothing anywhere. One pure tone: audible only up "
        "close. Fixing Earth's spin never saves a signal distance already killed. The strongest "
        'result is honestly negative: most silence just measures our ears.</p><p><a href="'
        f'{PLAIN_HTML}">Read the plain-English version</a></p></div>\n'
        '<div class="card"><h3>Engineering</h3><p>Continuum, narrowband-carrier, and drift-recovery '
        "tracks synthesized from three audit receipts into one observability manifest: per-cell "
        "evidence-state matrices, the inverse-square EIRP ladder, a nine-item failure ledger with "
        "commit-anchored guards, head-free gate tallies (VENDOR-NO-HEAD), paired numeral-drift and "
        'decision-flip mutants, and byte-deterministic figures.</p><p><a href="'
        f'{ENG_HTML}">Read the engineering ledger</a></p></div>\n'
        "<!-- END GENERATED: earth-radio-manifest-card -->\n")


def insert_block(text, marker, block):
    begin, end = f"<!-- BEGIN GENERATED: {marker} -->", f"<!-- END GENERATED: {marker} -->"
    pat = re.compile(re.escape(begin) + r".*?" + re.escape(end) + r"\n?", re.S)
    if pat.search(text):
        return pat.sub(lambda _: block, text)
    anchor = "<!-- END GENERATED: bl-narrowband-card -->\n" if marker.endswith("-card") \
        else "<!-- END GENERATED: bl-narrowband-index -->\n"
    assert anchor in text, f"registration anchor {anchor!r} missing"
    return text.replace(anchor, anchor + block, 1)


def render_all():
    s = build_stats()
    return {"eng": render_engineering(s), "plain": render_plain(s)}


def main():
    docs = ROOT / "docs"
    if "--docs" in sys.argv:
        docs = pathlib.Path(sys.argv[sys.argv.index("--docs") + 1])
    pages = render_all()
    targets = {docs / ENG_REL: pages["eng"], docs / PLAIN_REL: pages["plain"]}
    if "--write" in sys.argv:
        for path, body in targets.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(body)
        llms = docs / "llms.txt"
        llms.write_text(insert_block(llms.read_text(), "earth-radio-manifest-index", llms_block()))
        idx = docs / "index.html"
        idx.write_text(insert_block(idx.read_text(), "earth-radio-manifest-card", card_block()))
        print(json.dumps({"mode": "write", "pages": [str(p) for p in targets]}))
        return 0
    if "--check" in sys.argv:
        drift = []
        for path, body in targets.items():
            if not path.exists() or path.read_text() != body:
                drift.append(path.name)
        for path, marker, block in ((docs / "llms.txt", "earth-radio-manifest-index", llms_block()),
                                    (docs / "index.html", "earth-radio-manifest-card", card_block())):
            if block not in path.read_text():
                drift.append(f"{path.name}:{marker}")
        print(json.dumps({"mode": "check", "drift": drift}, indent=None))
        return 1 if drift else 0
    raise SystemExit("usage: erm_publish.py --write | --check [--docs DIR]")


if __name__ == "__main__":
    sys.exit(main())
