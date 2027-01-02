#!/usr/bin/env python3
"""OMP-VF-EVAL-02 schedule generator: deterministic, reproducible 36-trial plan.

SEED=20270102; 12 slots x arms A2/C2/D2; slot s runs the arm order rotated left by
s mod 3 so each arm occupies each within-slot position equally (counterbalancing).
Each trial carries a 16-hex nonce derived only from seed|trial_id; the harness must
emit it as token 0 of the LLM system prompt, defeating the Strata 1024-token prefix
cache. The frozen schedule stores NO timestamps and, for holdout, case_id=null -
the operator fills case ids at execution time, never the other way around.

Usage:
  schedule_v2.py --slots 12 --freeze benchmark/FROZEN_SCHEDULE_V2.json [--cases FILE]
  schedule_v2.py --verify benchmark/FROZEN_SCHEDULE_V2.json [--cases FILE]

Stdlib only. Python 3.12+.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import sys

SEED = 20270102
ARMS = ("A2", "C2", "D2")
DEFAULT_SLOTS = 12


def nonce_for(trial_id: str, seed: int = SEED) -> str:
    return hashlib.sha256(f"{seed}|{trial_id}".encode("utf-8")).hexdigest()[:16]


def nonce_header(nonce: str) -> str:
    return f"[VF-TRIAL-NONCE: {nonce}]"


def arm_order(slot: int) -> tuple[str, ...]:
    return ARMS[slot % 3:] + ARMS[:slot % 3]


def build_schedule(slots: int = DEFAULT_SLOTS, cases: list[str] | None = None,
                   seed: int = SEED) -> dict:
    if not 1 <= slots <= DEFAULT_SLOTS:
        raise ValueError(f"--slots must be 1..{DEFAULT_SLOTS}")
    if cases is not None and len(cases) < slots:
        raise ValueError(f"need {slots} case ids, got {len(cases)}")
    trials = []
    seq = 0
    for slot in range(slots):
        for arm in arm_order(slot):
            trial_id = f"VFT-{seq:03d}"
            nonce = nonce_for(trial_id, seed)
            trials.append({
                "trial_id": trial_id,
                "seq": seq,
                "slot": slot,
                "arm": arm,
                "nonce": nonce,
                "nonce_header": nonce_header(nonce),
                "case_id": cases[slot] if cases is not None else None,
            })
            seq += 1
    return {
        "schema_version": "2.0.0",
        "contract_id": "omp-vf-eval-02",
        "seed": seed,
        "slots": slots,
        "arms": list(ARMS),
        "trials_total": len(trials),
        "trials": trials,
    }


def load_cases_jsonl(path: pathlib.Path) -> list[str]:
    case_ids = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            case_ids.append(json.loads(line)["case_id"])
    return case_ids


def verify(path: pathlib.Path, slots: int, cases: list[str] | None) -> int:
    frozen = json.loads(path.read_text(encoding="utf-8"))
    rebuilt = build_schedule(slots, cases, frozen.get("seed", SEED))
    drift = []
    if frozen.get("seed") != rebuilt["seed"]:
        drift.append(f"seed {frozen.get('seed')!r} != {rebuilt['seed']}")
    for want, got in zip(rebuilt["trials"], frozen.get("trials", [])):
        for field in ("trial_id", "seq", "slot", "arm", "nonce", "nonce_header", "case_id"):
            if want[field] != got.get(field):
                drift.append(f"{want['trial_id']}: {field} {got.get(field)!r} != "
                             f"{want[field]!r}")
    if len(frozen.get("trials", [])) != len(rebuilt["trials"]):
        drift.append(f"trial count {len(frozen.get('trials', []))} != "
                     f"{len(rebuilt['trials'])}")
    if drift:
        print("schedule_v2 --verify: DRIFT:\n  " + "\n  ".join(drift), file=sys.stderr)
        return 1
    print(f"schedule_v2 --verify: OK ({len(rebuilt['trials'])} trials reproduce from "
          f"seed {rebuilt['seed']})")
    return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="benchmark/schedule_v2.py",
                                     description=__doc__.splitlines()[0])
    parser.add_argument("--slots", type=int, default=DEFAULT_SLOTS)
    parser.add_argument("--cases", type=pathlib.Path,
                        help="JSONL of case records; slot i takes case i (positional)")
    parser.add_argument("--freeze", type=pathlib.Path, help="write schedule JSON here")
    parser.add_argument("--verify", type=pathlib.Path, help="recompute and diff a frozen file")
    parser.add_argument("--stdout", action="store_true", help="print schedule JSON")
    args = parser.parse_args(argv)

    cases = load_cases_jsonl(args.cases) if args.cases else None
    try:
        if args.verify:
            return verify(args.verify, args.slots, cases)
        schedule = build_schedule(args.slots, cases)
        text = json.dumps(schedule, indent=2, sort_keys=True) + "\n"
        if args.freeze:
            args.freeze.parent.mkdir(parents=True, exist_ok=True)
            args.freeze.write_text(text, encoding="utf-8")
            digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
            print(f"froze {args.freeze} ({schedule['trials_total']} trials) "
                  f"sha256={digest}")
        if args.stdout or not args.freeze:
            print(text, end="")
        return 0
    except ValueError as exc:
        print(f"schedule_v2: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
