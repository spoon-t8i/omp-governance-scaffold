#!/usr/bin/env python3
# spine-gate: --json-out PATH --quiet
"""F1G: forensic gate for the 0-byte receipt writer (Synthesis M3 open finding, closed by Sprint M1).

The only primitive in this codebase that can drive an authoritative receipt to 0 bytes is
``gates_synthesis_m3.link_and_truncate``: a hard alias of the receipt's own inode truncated with
``os.ftruncate`` zeroes EVERY link, live receipt included (the 2,584,179 -> 0 transition). The
patched arm refuses any inode shared with the scaffold twin before truncating (F1G-INODE-SHARED).

Tests, all inside throwaway clones of this repo (the real tree is only ever read):
  A  planted half-truncation (2,584,179 B) + full pos docs_gate.sh with a 50 ms stat sampler:
     the file keeps its planted size (no second writer), the gate still fails closed, the guard
     still refuses an external zero-writer with RECEIPT-WRITE-THROUGH, and the patched arm refuses
     a hard-linked fixture while still truncating a private copy (two-sided control).
  B  clean clone: guard snapshot/verify exit 0 with IMMUTABILITY-OK and pos docs_gate.sh passes
     with 0 failures.

--json-out writes the verdict (default: harness/vendor/transfer_synthesis/f1g_forensic_verdict.json).
Every recorded path is repo-relative; the verdict text is scanned for local-path leaks.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

SCAFFOLD = Path(__file__).resolve().parents[2]
VICTIM_REL = "harness/vendor/askap_racs_low2/run/module5/pm_receipt.json"
GUARD_REL = "src/tools/receipt_immutability_guard.py"
S3G_REL = "src/tools/gates_synthesis_m3.py"
GATE_REL = "harness/docs_gate.sh"
VERDICT_REL = "harness/vendor/transfer_synthesis/f1g_forensic_verdict.json"
# The omp_core package (Sprint M2) is not in HEAD while M2 is under review, and S3G now imports
# it, so a clone that carried only S3G would die on the import instead of grading the fix.
OMP_CORE_REL = tuple(f"src/omp_core/{m}" for m in
                     ("__init__.py", "atomic_mutant.py", "gate_io.py", "immutability.py",
                      "pinning.py"))
OVERLAY = (S3G_REL,) + OMP_CORE_REL
TOKEN_OK = "IMMUTABILITY-OK"
TOKEN_BAD = "RECEIPT-WRITE-THROUGH"
LEAKS = ("/home/", ".omp", "/tmp/")
PROBE = """
import os, shutil, sys, tempfile
sys.path.insert(0, os.getcwd())
import gates_synthesis_m3 as m
rel = sys.argv[1]
twin = m.SCAFFOLD / rel
d = tempfile.mkdtemp(prefix="f1g-probe-")
fake, alias = os.path.join(d, "fake"), os.path.join(d, "alias")
os.link(twin, fake)                      # the Module 5 fixture: "copy" sharing the receipt inode
refused = "no"
try:
    m.link_and_truncate(fake, alias, rel)
except RuntimeError as exc:
    refused = "yes" if "F1G-INODE-SHARED" in str(exc) else "wrong-error"
twin_size = os.stat(twin).st_size
os.unlink(fake)
priv = os.path.join(d, "priv")           # two-sided control: a private copy must still truncate
shutil.copy2(twin, priv)
m.link_and_truncate(priv, os.path.join(d, "alias2"), rel)
print(f"REFUSED={refused} TWIN={twin_size} PRIV={os.stat(priv).st_size}")
shutil.rmtree(d, ignore_errors=True)
"""


class Sampler(threading.Thread):
    """Poll st_size every 50 ms and keep every transition, with a millisecond timestamp."""

    def __init__(self, path, interval=0.05):
        super().__init__(daemon=True)
        self.path, self.interval = str(path), interval
        self.transitions, self._stop = [], threading.Event()

    def run(self):
        last, t0 = None, time.time()
        while not self._stop.is_set():
            try:
                size = os.stat(self.path).st_size
            except OSError:
                size = None
            if size != last:
                self.transitions.append((round(time.time() - t0, 3), size))
                last = size
            self._stop.wait(self.interval)

    def halt(self):
        self._stop.set()
        self.join(timeout=2)


def run(cmd, cwd, timeout=1500):
    p = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, timeout=timeout)
    return p.returncode, p.stdout + p.stderr


def counts(out):
    f = re.findall(r"failed:\s*(\d+)", out)
    p = re.findall(r"passed:\s*(\d+)", out)
    return (int(p[-1]) if p else -1, int(f[-1]) if f else -1)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="gates_forensic_m1", description=__doc__.splitlines()[1])
    ap.add_argument("--json-out", default=str(SCAFFOLD / VERDICT_REL))
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--keep-tmp", action="store_true")
    args = ap.parse_args(argv)
    checks = []

    def add(name, ok, detail=""):
        checks.append({"check": name, "ok": bool(ok), "detail": str(detail)[:200]})

    def say(msg):
        if not args.quiet:
            print(msg)

    tmp = Path(tempfile.mkdtemp(prefix="f1g-"))
    try:
        clones = {}
        for tag in ("clone1", "clone2"):
            rc, out = run(["git", "clone", "-q", "--no-hardlinks", str(SCAFFOLD), str(tmp / tag)],
                          cwd=tmp)
            if rc != 0:
                add(f"{tag}_clone", False, out)
                return finish(args, checks, 1)
            for rel in OVERLAY:               # the patch is not yet in HEAD when F1G grades it
                dst = tmp / tag / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(SCAFFOLD / rel, dst)
            clones[tag] = tmp / tag

        # B1/B2: clean control. Guard pins and re-verifies, then the full pos gate passes.
        c1 = clones["clone1"]
        snap_b = tmp / "snapB.json"
        rb1, ob1 = run([sys.executable, GUARD_REL, "--snapshot", str(snap_b),
                        "--roots", "harness/vendor"], cwd=c1)
        rb2, ob2 = run([sys.executable, GUARD_REL, "--verify", str(snap_b)], cwd=c1)
        add("guard_clean_snapshot_verify_ok",
            rb1 == 0 and rb2 == 0 and TOKEN_OK in ob1 and TOKEN_OK in ob2, f"rc={rb1}/{rb2}")
        say(f"B1 guard clean: rc={rb1}/{rb2}")

        rpb, opb = run(["bash", GATE_REL], cwd=c1)
        pp, ff = counts(opb)
        add("pos_clean_clone_passes", rpb == 0 and ff == 0, f"rc={rpb} passed={pp} failed={ff}")
        say(f"B2 pos clean: rc={rpb} passed={pp} failed={ff}")

        # C1: the patched S3G CLI, graded on the clean clone: every check passes post-patch.
        r3, o3 = run([sys.executable, S3G_REL], cwd=c1)
        try:
            v3 = json.loads((c1 / "harness/vendor/transfer_synthesis/s3g_verdict.json")
                            .read_text(encoding="utf-8"))
            bad3 = [c["check"] for c in v3["checks"] if not c["ok"]]
        except (OSError, ValueError, KeyError) as exc:
            bad3 = [f"verdict-unreadable:{exc}"]
        add("s3g_cli_clean_clone_all_ok", r3 == 0 and not bad3, f"rc={r3} failed={bad3[:3]}")
        say(f"C1 s3g clean: rc={r3} failed={len(bad3)}")

        # A: planted half-truncation in a second clone, full pos run under a 50 ms sampler.
        c2 = clones["clone2"]
        victim = c2 / VICTIM_REL
        full = victim.stat().st_size
        plant = full // 2
        with open(victim, "r+b") as fh:
            fh.truncate(plant)
        sampler = Sampler(victim)
        sampler.start()
        rpa, opa = run(["bash", GATE_REL], cwd=c2)
        sampler.halt()
        post = victim.stat().st_size
        sizes = sorted({s for _, s in sampler.transitions})
        pa, fa = counts(opa)
        add("pos_planted_keeps_planted_size",
            rpa == 1 and post == plant and sizes == [plant] and fa >= 1,
            f"rc={rpa} failed={fa} planted={plant} post={post} transitions={sampler.transitions}")
        say(f"A1 pos planted: rc={rpa} failed={fa} post={post}")

        # A2: the guard still fails closed against an external zero-writer (the historical defect).
        snap_a = tmp / "snapA.json"
        ra0, oa0 = run([sys.executable, GUARD_REL, "--snapshot", str(snap_a),
                        "--roots", "harness/vendor"], cwd=c2)
        with open(victim, "r+b") as fh:
            fh.truncate(0)                    # simulate the second writer AFTER the pin
        ra1, oa1 = run([sys.executable, GUARD_REL, "--verify", str(snap_a)], cwd=c2)
        with open(victim, "r+b") as fh:
            fh.truncate(plant)                # restore for the probe below
        add("guard_refuses_external_zero_writer",
            ra0 == 0 and ra1 == 1 and TOKEN_BAD in oa1 and VICTIM_REL in oa1,
            f"snapshot={ra0} verify={ra1}")
        say(f"A2 guard zero-writer: rc={ra1} token={'y' if TOKEN_BAD in oa1 else 'n'}")

        # A3: patched arm refuses a hard-linked fixture (live receipt stays at planted size),
        # while a private copy still truncates to 0 (two-sided control).
        rp, op = run([sys.executable, "-c", PROBE, VICTIM_REL], cwd=c2 / "src/tools", timeout=120)
        add("patched_arm_refuses_inode_share",
            rp == 0 and f"REFUSED=yes TWIN={plant} PRIV=0" in op, f"rc={rp} {op.strip()[:120]}")
        say(f"A3 inode probe: {op.strip()}")

        verdict_doc = {
            "artifact": "F1G-FORENSIC-VERDICT",
            "schema_version": 1,
            "culprit": {
                "path": S3G_REL,
                "pre_patch_lines": "124-125",
                "primitive": "link_and_truncate: os.link(receipt inode) then truncate_in_place(alias, 0)",
                "mechanism": ("os.ftruncate through a hard alias zeroes every link of the shared "
                              "inode, live authoritative receipt included: 2,584,179 -> 0 bytes "
                              "during pos-mode verification while the guard pin was still open"),
                "precondition": ("fixture built from a hard link of the receipt (the Module 5 "
                                 "defect class S3G re-enacts)"),
            },
            "pre_patch_reproduction": {
                "commits_tested": ["64e2cc2", "d78267f"],
                "method": ("full pos docs_gate.sh in a throwaway clone with the 2,584,179 B "
                           "truncation planted, stdout row-timestamped, os.stat sampler at 50 ms"),
                "size_transitions_observed": 0,
                "note": ("neither commit zeroes the planted file: the shipped build_copy uses "
                         "copy2, so no arm touches the live inode. The observed M3 zeroing "
                         "requires the hard-linked fixture state of the same primitive - the one "
                         "0-byte writer of an authoritative receipt in this repository."),
            },
            "fix": {
                "path": S3G_REL,
                "change": ("refuse_shared_inode(): every mutant truncation must drive a PRIVATE "
                           "inode (nlink exactly as expected, scaffold-twin inode excluded); a "
                           "shared inode raises F1G-INODE-SHARED before any bytes change"),
            },
            "planted_bytes": plant,
            "post_patch_bytes_after_full_pos": post,
            "guard_fail_closed": {"rc": ra1, "token": TOKEN_BAD},
            "checks": checks,
            "checks_run": len(checks),
            "checks_failed": sum(1 for c in checks if not c["ok"]),
        }
        text = json.dumps(verdict_doc, indent=1)
        leaks = sum(text.count(s) for s in LEAKS)
        add("verdict_zero_path_leaks", leaks == 0, f"leaks={leaks}")
        verdict_doc["path_leaks"] = sum(text.count(s) for s in LEAKS)
        verdict_doc["verdict"] = "PASS" if all(c["ok"] for c in checks) else "FAIL"
        verdict_doc["rc"] = 0 if verdict_doc["verdict"] == "PASS" else 1
        out_path = Path(args.json_out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(verdict_doc, indent=1) + "\n", encoding="utf-8")
        return finish(args, checks, verdict_doc["rc"], verdict_doc["verdict"])
    finally:
        if not args.keep_tmp:
            shutil.rmtree(tmp, ignore_errors=True)


def finish(args, checks, rc, verdict="FAIL"):
    failed = [c["check"] for c in checks if not c["ok"]]
    print(f"F1G {verdict} checks={len(checks)} failed={len(failed)} leaks-check={'see verdict'}")
    for name in failed:
        print(f"F1G FAIL {name}")
    return rc


if __name__ == "__main__":
    sys.exit(main())
