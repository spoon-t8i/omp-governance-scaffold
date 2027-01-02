#!/usr/bin/env python3
"""STEP 3A schedule: the frozen 48-trial execution order for the 4-arm benchmark.

Deterministic from the pre-committed SEED = 20270101 (CONTRACT.json order_seed). Running
this module twice byte-identically is the determinism gate.

Construction (12 positional case slots x 4 arms):
  round(slot s, arm a) = (5*s + 3*a + K) mod 12
    - multiplier 5 is coprime to 12, so for every arm the slot->round map is a bijection:
      each arm meets each slot exactly once, and every round carries each arm exactly once;
    - a slot's four rounds are {5s+K, 5s+K+3, 5s+K+6, 5s+K+9} mod 12: any two differ by a
      nonzero multiple of 3, so a slot NEVER appears in two consecutive trials (trials run
      4 per round) — no back-to-back same-slot contamination;
    - K = SEED-derived constant offset, pre-committed, shifts the whole lattice.
  position_in_round(slot s, arm a, round r) = (a + r) mod 4
    - arms rotate through first/second/third/fourth position inside the round block: each
      arm occupies each position exactly 3 times across the 12 rounds (counterbalancing);
  trial_index = 4*r + position_in_round; trial nonces are 16 hex chars drawn from
  random.Random(SEED) in trial order.

The schedule references slots and opaque job ids only — never case ids (holdout is
blind). Writes FROZEN_SCHEDULE.json.
"""
from __future__ import annotations

import json
import pathlib
import random

SEED = 20270101
ARMS = ("A", "B", "C", "D")
NUM_SLOTS = 12
NUM_ROUNDS = 12
TRIALS = NUM_SLOTS * len(ARMS)

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCHEDULE_PATH = ROOT / "benchmark" / "FROZEN_SCHEDULE.json"


def opaque_job_id(slot_index: int) -> str:
    return f"VF-JOB-{slot_index + 1:02d}"


def build_schedule() -> dict:
    rng = random.Random(SEED)
    offset_k = rng.randrange(NUM_ROUNDS)  # consumed first: fixes the lattice

    trials: list[dict] = []
    for r in range(NUM_ROUNDS):
        round_slots: set[int] = set()
        for a, arm in enumerate(ARMS):
            # invert s -> (5s + 3a + K) mod 12 = r ; 5^-1 mod 12 = 5
            slot = (5 * (r - 3 * a - offset_k)) % NUM_SLOTS
            assert slot not in round_slots, "two arms drew the same slot in one round"
            round_slots.add(slot)
            position = (a + r) % len(ARMS)
            trials.append({
                "arm": arm,
                "position_in_round": position,
                "round": r,
                "slot_index": slot,
                "opaque_job_id": opaque_job_id(slot),
                "trial_index": r * len(ARMS) + position,
            })

    # Position rotation means append order is not trial order; sort first, then draw
    # nonces so the nonce stream follows trial_index order (determinism contract).
    trials.sort(key=lambda t: t["trial_index"])
    for trial in trials:
        trial["trial_nonce"] = rng.randbytes(8).hex()

    schedule = {
        "arms": list(ARMS),
        "num_rounds": NUM_ROUNDS,
        "num_slots": NUM_SLOTS,
        "order_seed": SEED,
        "position_rule": "(arm_index + round) % 4",
        "round_rule": "(5*slot + 3*arm_index + K) % 12, K = Random(SEED).randrange(12) first draw",
        "seed": SEED,
        "trials": trials,
        "trials_total": TRIALS,
    }
    validate_schedule(schedule)
    return schedule


def validate_schedule(schedule: dict) -> None:
    trials = schedule["trials"]
    assert len(trials) == TRIALS, f"expected {TRIALS} trials, got {len(trials)}"
    assert [t["trial_index"] for t in trials] == list(range(TRIALS)), "trial_index not 0..47"
    pairs = {(t["arm"], t["slot_index"]) for t in trials}
    assert len(pairs) == TRIALS, "an (arm, slot) pair repeats"
    nonces = [t["trial_nonce"] for t in trials]
    assert len(set(nonces)) == TRIALS, "trial nonces repeat"
    assert all(len(n) == 16 and all(c in "0123456789abcdef" for c in n) for n in nonces)
    for r in range(NUM_ROUNDS):
        block = [t for t in trials if t["round"] == r]
        assert len(block) == len(ARMS), "round is not 4 trials"
        assert sorted(t["arm"] for t in block) == sorted(ARMS), "arm repeats within a round"
        assert sorted(t["position_in_round"] for t in block) == list(range(len(ARMS)))
    for earlier, later in zip(trials, trials[1:]):
        assert earlier["slot_index"] != later["slot_index"], "same slot on consecutive trials"
    for arm_index, arm in enumerate(ARMS):
        for position in range(len(ARMS)):
            hits = sum(1 for t in trials
                       if t["arm"] == arm and t["position_in_round"] == position)
            assert hits == 3, f"arm {arm} at position {position} appears {hits} != 3 times"


def render(schedule: dict) -> str:
    return json.dumps(schedule, indent=2, sort_keys=True) + "\n"


def write_schedule(path: pathlib.Path = SCHEDULE_PATH) -> pathlib.Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render(build_schedule()), encoding="utf-8")
    return path


def load_schedule(path: pathlib.Path = SCHEDULE_PATH) -> dict:
    schedule = json.loads(path.read_text(encoding="utf-8"))
    validate_schedule(schedule)
    return schedule


def main() -> int:
    import argparse
    parser = argparse.ArgumentParser(prog="benchmark/schedule.py")
    parser.add_argument("--out", default=str(SCHEDULE_PATH))
    args = parser.parse_args()
    path = write_schedule(pathlib.Path(args.out))
    schedule = load_schedule(path)
    print(f"wrote {path} ({schedule['trials_total']} trials, seed {schedule['seed']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
