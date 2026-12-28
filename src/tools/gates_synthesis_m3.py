#!/usr/bin/env python3
"""gates_synthesis_m3.py - S3G: independent gate for the authoritative-receipt immutability guard.

S3G never imports receipt_immutability_guard.py; it drives that tool's own CLI inside an
isolated copy of the vendor tree, so no leg can touch a tracked receipt. The control leg pins the
copy, reads every pinned receipt through, and must be told IMMUTABILITY-OK (rc=0). The two mutant
legs reproduce the Module 5 defect - an in-place write-through truncation, and truncation through
a HARD LINK alias of a vendored receipt - and each is PAIRED with an untouched sibling copy built
by the same builder, so a refusal can only be blamed on the mutation, never on the fixture. Then
S3G re-hashes the real harness/vendor/ two ways (the guard's own --verify and its own digests) and
requires both to show the pre-leg state, grades the docs_gate.sh wiring by line order (snapshot
before every mutant arm, verify after the last one and before the tally), refuses a guard invoked
with both modes or handed a foreign snapshot, and requires 0 machine-local path marks. Writes
harness/vendor/transfer_synthesis/s3g_verdict.json (PASS rc=0 / FAIL rc=1).
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SCAFFOLD = Path(__file__).resolve().parents[2]

sys.path.insert(0, str(SCAFFOLD / "src"))  # omp_core sits beside the tools
from omp_core import atomic_mutant
ASKAP = SCAFFOLD.parent / "askap-racs-low2-stokesv-audit"
TESS = SCAFFOLD.parent / "tess-toi-gaia-dr4-audit"
GUARD_REL = "src/tools/receipt_immutability_guard.py"
PKG_REL = "src/omp_core"
GATE_REL = "harness/docs_gate.sh"
VERDICT_REL = "harness/vendor/transfer_synthesis/s3g_verdict.json"
ROOTS = ["harness/vendor"]
EXT = (".csv", ".json")
TOKEN_OK = "IMMUTABILITY-OK"
TOKEN_BAD = "RECEIPT-WRITE-THROUGH"
TOKEN_UNSAFE = "SNAPSHOT-UNSAFE"
LEAKS = ("/home/", ".omp", "/tmp/")
RC_OK, RC_BAD, RC_USAGE = 0, 1, 2


def read(p):
    try:
        return Path(p).read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def porcelain(root, pathspec=None):
    cmd = ["git", "-C", str(root), "status", "--porcelain"]
    if pathspec:
        cmd += ["--", pathspec]
    out = subprocess.run(cmd, capture_output=True, text=True)
    return [ln for ln in out.stdout.splitlines() if ln.strip()]


def authoritative(root):
    """Every .json/.csv under `root`/harness/vendor, repo-relative, sorted."""
    found = []
    for base in ROOTS:
        d = root / base
        if not d.is_dir():
            continue
        for dirpath, dirnames, names in os.walk(d):
            dirnames.sort()
            for n in sorted(names):
                if os.path.splitext(n)[1].lower() in EXT:
                    found.append(Path(dirpath, n).relative_to(root).as_posix())
    return sorted(found)


def digests(root, rels):
    return {r: sha256_file(root / r) for r in rels}


def build_copy(dst, rels):
    """An isolated repo fragment: the guard, the omp_core package it delegates to, and the
    authoritative receipts - copied, never linked."""
    (dst / "src" / "tools").mkdir(parents=True, exist_ok=True)
    shutil.copy2(SCAFFOLD / GUARD_REL, dst / GUARD_REL)
    shutil.copytree(SCAFFOLD / PKG_REL, dst / PKG_REL, dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("__pycache__"))
    for rel in rels:
        d = dst / rel
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(SCAFFOLD / rel, d)
    return dst


def run_guard(root, args):
    """The copied guard's own CLI, graded against its own copy of the tree (never imported)."""
    p = subprocess.run([sys.executable, str(root / GUARD_REL)] + list(args),
                       capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def snapshot_of(root):
    return root / "s3g_snapshot.json"


def pin(root):
    return run_guard(root, ["--snapshot", str(snapshot_of(root)), "--roots"] + ROOTS)


def check(root):
    return run_guard(root, ["--verify", str(snapshot_of(root))])


def truncate_in_place(path, keep):
    """Write a shortened file straight back through its own handle, then push it to the store."""
    with open(path, "r+b") as fh:
        fh.truncate(keep)
        fh.flush()
        os.fsync(fh.fileno())


def refuse_shared_inode(path, rel, want_nlink):
    """F1G: never drive bytes through an inode an authoritative receipt still points at. The
    Module 5 defect was a fixture built from HARD LINKS: truncating what looked like a copy
    truncated the live receipt too - the 2,584,179 -> 0 transition. A mutant arm may damage only
    a PRIVATE inode (its own copy, or exactly one alias it just made), so a planted truncation
    stays at its planted size and an intact receipt can never reach 0 bytes.
    The refusal itself is omp_core.atomic_mutant.refuse_shared_inode, so the arm this gate grades
    and the primitive a future audit imports cannot drift apart."""
    atomic_mutant.refuse_shared_inode(path, twin=SCAFFOLD / rel, want_nlink=want_nlink, label=rel)


def link_and_truncate(victim, alias, rel):
    """The Module 5 defect: the fixture shares the receipt's inode, so its truncation is the
    receipt's truncation. Re-enacted only on a copy whose inode is provably private: the fresh
    alias must hold exactly the two links it just made and must not be the scaffold twin."""
    os.link(victim, alias)
    try:
        refuse_shared_inode(alias, rel, 2)
    except RuntimeError:
        os.unlink(alias)
        raise
    truncate_in_place(alias, 0)


def victim_for(root, rels, rank):
    """The (rank+1)-largest pinned receipt: the biggest one is where a lost byte hurts most, and
    a different file per mutant arm proves the refused path is reported, not hardcoded."""
    sized = sorted((( (SCAFFOLD / r).stat().st_size, r) for r in rels), reverse=True)
    return sized[rank][1]


def arm(name, verb, tmp, rels, add, notes):
    # rank walks the size-descending list so the two arms damage different receipts
    """One paired mutant leg: mutate a copy, refuse it; leave the twin untouched, keep passing it."""
    bad = build_copy(tmp / f"{name}-mutant", rels)
    good = build_copy(tmp / f"{name}-control", rels)
    victim = victim_for(bad, rels, rank=arm.rank)
    arm.rank += 1
    rc_pin_bad, _ = pin(bad)
    rc_pin_good, _ = pin(good)
    before = sha256_file(bad / victim)
    verb(bad, victim)
    rc_mut, out_mut = check(bad)
    rc_ctl, out_ctl = check(good)
    notes.append(out_mut)
    damaged = sha256_file(bad / victim) != before
    add(f"{name}_mutation_is_real", damaged and rc_pin_bad == RC_OK and rc_pin_good == RC_OK,
        f"digest_moved={damaged} pin_rc={rc_pin_bad}/{rc_pin_good}")
    add(f"{name}_refused", rc_mut == RC_BAD and TOKEN_BAD in out_mut, f"rc={rc_mut}")
    add(f"{name}_names_offending_receipt", f"{TOKEN_BAD} {victim}" in out_mut, victim)
    add(f"{name}_paired_control_still_ok", rc_ctl == RC_OK and TOKEN_OK in out_ctl, f"rc={rc_ctl}")
    return {"arm": name, "victim": victim, "rc": rc_mut, "control_rc": rc_ctl,
            "token": TOKEN_BAD if rc_mut == RC_BAD else "NONE"}


def wiring_checks(text, add):
    lines = text.splitlines()
    idx = lambda needle: [i for i, ln in enumerate(lines) if needle in ln]
    snap = idx('--snapshot "$RCSNAP" --roots harness/vendor')
    ver = idx('--verify "$RCSNAP"')
    tally = idx('echo "passed: $PASS failed: $FAIL"')
    # An arm BODY starts with `if [ "$MODE" = <name> ]; then`; the tail exit convention only
    # chains `[ "$MODE" = name ] ||` tests, so it is not a body and must not set the last arm.
    arms_at = [i for i, ln in enumerate(lines)
               if re.match(r'^if \[ "\$MODE" = [A-Za-z0-9_-]+ \]; then', ln)]
    add("docs_gate_invokes_guard_both_ends", bool(snap) and bool(ver), f"snapshot={snap} verify={ver}")
    add("guard_snapshot_precedes_every_arm_body", bool(snap) and bool(arms_at) and snap[0] < min(arms_at),
        f"snapshot={snap[:1]} first_arm={min(arms_at) if arms_at else None}")
    add("guard_verify_follows_the_last_arm_body", bool(ver) and bool(arms_at) and ver[0] > max(arms_at),
        f"verify={ver[:1]} last_arm={max(arms_at) if arms_at else None}")
    add("guard_verify_precedes_the_tally", bool(ver) and bool(tally) and ver[0] < tally[0],
        f"verify={ver[:1]} tally={tally[:1]}")
    block = "\n".join(lines[ver[0] - 2:ver[0] + 12]) if ver else ""
    add("write_through_fails_closed_in_every_mode", "exit 1" in block, "")
    exempt = idx("--sync-*)")
    add("sync_arms_are_the_only_exempt_path", bool(exempt) and bool(snap)
        and exempt[0] < snap[0] and "sync" in "\n".join(lines[exempt[0] - 4:exempt[0]]),
        f"exempt={exempt[:1]}")


def main():
    checks = []
    artifacts = []

    def add(name, ok, detail=""):
        checks.append({"check": name, "ok": bool(ok), "detail": detail})

    rels = authoritative(SCAFFOLD)
    pre = digests(SCAFFOLD, rels)
    tmp = Path(tempfile.mkdtemp(prefix="s3g-"))
    arms_run, notes = [], []
    try:
        rc_real, out_real = run_guard(SCAFFOLD, ["--snapshot", str(tmp / "real_snapshot.json"),
                                                 "--roots"] + ROOTS)
        notes.append(out_real)
        add("real_tree_pinnable", rc_real == RC_OK and TOKEN_OK in out_real, f"rc={rc_real}")

        control = build_copy(tmp / "control", rels)
        rc_pin, out_pin = pin(control)
        notes.append(out_pin)
        seen = digests(control, authoritative(control))          # benign read-only pass
        rc_ctl, out_ctl = check(control)
        notes.append(out_ctl)
        add("control_leg_ok", rc_pin == RC_OK and rc_ctl == RC_OK and TOKEN_OK in out_ctl,
            f"pin_rc={rc_pin} verify_rc={rc_ctl}")
        add("control_leg_read_every_receipt", len(seen) == len(rels) and len(rels) > 0,
            f"read={len(seen)} pinned={len(rels)}")
        copy_rels = authoritative(control)
        add("isolated_copy_is_faithful", copy_rels == rels and seen == pre,
            f"rels_equal={copy_rels == rels} digests_equal={seen == pre}")

        def write_through(root, victim):
            size = (root / victim).stat().st_size
            refuse_shared_inode(root / victim, victim, 1)
            truncate_in_place(root / victim, size // 2)

        def hardlink_truncate(root, victim):
            link_and_truncate(root / victim, root / "harness" / "vendor" / "fixture_alias.json",
                              victim)

        arm.rank = 0
        arms_run.append(arm("mutant_write_through_truncation", write_through, tmp, rels, add, notes))
        arms_run.append(arm("mutant_hardlink_truncation", hardlink_truncate, tmp, rels, add, notes))

        rc_both, out_both = run_guard(control, ["--snapshot", str(tmp / "both.json"),
                                                "--verify", str(snapshot_of(control))])
        add("guard_refuses_both_modes_at_once", rc_both == RC_USAGE and TOKEN_OK not in out_both
            and TOKEN_BAD not in out_both, f"rc={rc_both}")
        foreign = tmp / "foreign.json"
        foreign.write_text(json.dumps({"artifact": "SOMETHING-ELSE"}) + "\n", encoding="utf-8")
        rc_for, out_for = run_guard(control, ["--verify", str(foreign)])
        notes.append(out_for)
        add("guard_refuses_a_foreign_snapshot", rc_for == RC_USAGE and TOKEN_UNSAFE in out_for,
            f"rc={rc_for}")

        rc_after, out_after = run_guard(SCAFFOLD, ["--verify", str(tmp / "real_snapshot.json")])
        notes.append(out_after)
        add("real_vendor_unchanged_by_the_guard", rc_after == RC_OK and TOKEN_OK in out_after,
            f"rc={rc_after}")
        post = digests(SCAFFOLD, authoritative(SCAFFOLD))
        moved = sorted(k for k in set(pre) | set(post) if pre.get(k) != post.get(k))
        add("real_vendor_digests_identical_pre_post", not moved and post == pre, str(moved[:5]))
        # None of the pinned receipts may be dirty in git afterwards. The gate's own verdict is
        # exempt: rewriting it is S3G's job, and it is not an authoritative receipt.
        dirty_rows = [ln for ln in porcelain(SCAFFOLD, "harness/vendor")
                      if VERDICT_REL not in ln]
        add("real_vendor_worktree_clean", not dirty_rows, str(dirty_rows[:3]))

        gate_text = read(SCAFFOLD / GATE_REL)
        wiring_checks(gate_text, add)

        dirty = {r.name: porcelain(r) for r in (ASKAP, TESS)}
        add("frozen_repos_clean", all(not v for v in dirty.values()),
            str({k: v[:3] for k, v in dirty.items() if v}))
        # The leak contract binds the files this module delivers and the text the guard emits -
        # not all of docs_gate.sh, which legitimately quotes $HOME for a live campaign run.
        wiring = "\n".join(ln for ln in gate_text.splitlines()
                           if any(k in ln for k in ("RIGUARD", "RCSNAP", "rcguard", "immutability")))
        # This module's own source is not scanned: it names the marks it hunts for. What it
        # emits is caught by the verdict scan before the verdict is ever written.
        texts = [read(SCAFFOLD / GUARD_REL), wiring, read(tmp / "real_snapshot.json")] + notes
        return finish(checks, rels, arms_run, texts, add)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def finish(checks, rels, arms_run, texts, add):
    blob = "\n".join(texts)
    marks = [m for m in LEAKS if m in blob]
    add("path_leaks_zero", not marks, str(marks))
    fails = [c for c in checks if not c["ok"]]
    verdict = "PASS" if checks and not fails else "FAIL"
    doc = {"artifact": "S3G-VERDICT", "gate": "S3G", "schema_version": "1.0",
           "verdict": verdict, "rc": 0 if verdict == "PASS" else 1,
           "receipts_protected": len(rels),
           "control_rc": 0 if any(c["check"] == "control_leg_ok" and c["ok"] for c in checks) else 1,
           "mutant_arms": arms_run, "mutant_token": TOKEN_BAD,
           "docs_gate_wired": all(c["ok"] for c in checks if c["check"].startswith(("docs_gate", "guard_", "write_", "sync_"))),
           "checks_run": len(checks), "checks_failed": len(fails),
           "failed_checks": [c["check"] for c in fails],
           "path_leaks": len(marks), "checks": checks}
    text = json.dumps(doc, indent=1, sort_keys=True) + "\n"
    marks = [m for m in LEAKS if m in text]
    if marks:
        print("PATH-LEAK-IN-VERDICT", marks, file=sys.stderr)
        return 1
    out = SCAFFOLD / VERDICT_REL
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(f"S3G {verdict} receipts={len(rels)} checks={len(checks)} failed={len(fails)} "
          f"failed_names={[c['check'] for c in fails]} leaks=0 "
          f"arms={[(a['arm'], a['rc']) for a in arms_run]}")
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
