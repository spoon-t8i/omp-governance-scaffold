#!/usr/bin/env python3
"""--prove-gate negative-control harness: the exit code of the control IS the verdict.

CFS-G7-03 recorded a gate as PROVEN against a negative that exited 2 - an unimplemented
--arm-only flag, read as a stage path - and the campaign then froze on a receipt that control had
itself rewritten. Each case here is the consumer-visible rule that would have caught it: which
exit codes count as a falsification, what the DAG says when the control never ran, and what
happens to a control that overwrites the receipt its own campaign cites.

Portable by construction: every fixture is built under tempfile.mkdtemp(), the gate under
test is this repo's own src/gates/plan_check.py resolved from __file__, there is no personal
home path and no live campaign repo, and the gate archive is redirected into the fixture via
OMP_GATE_ARCHIVE so nothing is written outside the temp dir.
"""
import datetime, hashlib, json, os, pathlib, subprocess, sys, tempfile

PLAN_CHECK = (pathlib.Path(__file__).resolve().parent.parent
                / "src" / "gates" / "plan_check.py")
ARCHIVE = None
TODAY = datetime.date.today().isoformat()
FAILS = []
TOTAL = 0


def check(name, cond, detail=""):
    global TOTAL
    TOTAL += 1
    print("  " + ("ok  " if cond else "FAIL") + name + ("" if cond or not detail else ": " + detail))
    if not cond:
        FAILS.append(name)


def run(*args, env=None):
    env = dict(os.environ, **(env or {}))
    if ARCHIVE is not None:
        env["OMP_GATE_ARCHIVE"] = str(ARCHIVE)
    proc = subprocess.run([sys.executable, str(PLAN_CHECK), *args], env=env,
                          capture_output=True, text=True, timeout=300)
    return proc.returncode, proc.stdout + proc.stderr


def node(nid, status="open", **kw):
    d = {"id": nid, "name": "node " + nid, "status": status}
    d.update(kw)
    return d


def plan(home, nodes, **extra):
    home.mkdir(parents=True, exist_ok=True)
    body = {"project": home.name, "nodes": nodes}
    body.update(extra)
    path = home / "DAG.json"
    path.write_text(json.dumps(body, indent=1) + "\n")
    return path


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def exit_cmd(code):
    return f"python3 -c 'import sys; sys.exit({code})'"


def proof_of(path, nid="A"):
    for n in json.loads(path.read_text())["nodes"]:
        if n["id"] == nid:
            return n.get("gate_proof") or {}, n.get("status")
    raise AssertionError(f"no node {nid}")


# CFS-G8 F-4: a closure gate that reads the canonical receipt its own previous run wrote.
TODAY_VOLATILE = ["ran", "rss_mib"]          # what the current build treats as telemetry


def closure_receipt(volatile, rss):
    """A receipt as a build with `volatile` excluded from its digest would have written it."""
    body = {"checks_pass": 26, "checks_total": 26, "verdict": "PASS",
            "volatile_fields": list(volatile), "ran": "2026-11-29T21:14:00-0600",
            "rss_mib": rss}
    keep = {k: v for k, v in body.items() if k not in volatile}
    body["content_sha256"] = hashlib.sha256(
        json.dumps(keep, sort_keys=True).encode("utf-8")).hexdigest()
    return json.dumps(body, indent=1, sort_keys=True) + "\n"


CLOSURE_GATE = '''#!/usr/bin/env python3
"""A closure gate that reads the canonical receipt its own previous run wrote.

This gate's predecessor re-hashed that stored receipt under the volatile-key set of the build
running it. A receipt written when the set was smaller carries a digest no current run can
reproduce, so the gate refused every invocation - including the one that would have written a
receipt the current set agrees with. Nothing could clear it (CFS-G8 finding F-4).

  --check declare  the repair: stored bytes are graded on what they DECLARE, and a digest is
                   verified only against the receipt THIS run just wrote.
  --check rehash   the deadlock: recompute the stored digest under today's volatile set.
"""
import hashlib, json, os, sys

REL = os.path.join("run", "receipts", "g.json")
TODAY = ["ran", "rss_mib"]


def digest(body, volatile):
    keep = {k: v for k, v in body.items() if k not in volatile and k != "content_sha256"}
    return hashlib.sha256(json.dumps(keep, sort_keys=True).encode("utf-8")).hexdigest()


def main():
    mode = sys.argv[sys.argv.index("--check") + 1]
    stored = {}
    if os.path.exists(REL):
        with open(REL, encoding="utf-8") as fh:
            stored = json.load(fh)
        if mode == "rehash":
            if stored.get("content_sha256") != digest(stored, TODAY):
                print("FAIL VOLATILE_SET_DRIFT: the stored receipt matches no digest under "
                      "the current volatile set")
                return 1
        elif not isinstance(stored.get("volatile_fields"), list):
            print("FAIL the stored receipt declares no volatile_fields")
            return 1
    body = {"checks_pass": 26, "checks_total": 26, "verdict": "PASS",
            "volatile_fields": list(TODAY), "ran": "2026-11-30T03:00:00-0600",
            "rss_mib": str(int(stored.get("rss_mib", "411")) + 1)}
    body["content_sha256"] = digest(body, TODAY)
    with open(REL, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(body, indent=1, sort_keys=True) + "\\n")
    with open(REL, encoding="utf-8") as fh:
        fresh = json.load(fh)
    if fresh["content_sha256"] != digest(fresh, TODAY):
        print("FAIL this run's receipt does not carry its own content digest")
        return 1
    print(f"CLOSURE-GATE PASS mode={mode} re-run={bool(stored)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
'''


def main():
    global ARCHIVE
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="prove-gate-"))
    ARCHIVE = tmp / "gate-archives"
    try:
        # 1. rc=2 is a usage error: the gate was never exercised, so nothing is proven and the
        #    node does not advance. This is the exact CFS-G7-03 shape.
        p = plan(tmp / "rc2", [node("A", gate="true", gate_negative=exit_cmd(2))])
        rc, out = run(str(p), "--prove-gate", "A")
        proof, status = proof_of(p)
        check("a negative that exits 2 is refused, not recorded as PROVEN", rc == 2, f"{rc} {out[-200:]}")
        check("the rc=2 refusal names VACUOUS_NEGATIVE", "VACUOUS_NEGATIVE" in out, out[-260:])
        check("the rc=2 refusal says the gate was never exercised",
              "usage/CLI error" in out, out[-260:])
        check("the rc=2 refusal names the repair", "until the negative is fixed" in out, out[-260:])
        check("the rc=2 proof records the raw code", proof.get("negative_rc") == 2, str(proof)[:200])
        check("the rc=2 verdict is VACUOUS_NEGATIVE", proof.get("verdict") == "VACUOUS_NEGATIVE",
              str(proof)[:200])
        check("the rc=2 node is not advanced", status == "open" and "PROVEN" not in
              json.dumps([n for n in json.loads(p.read_text())["nodes"]])[
                  json.dumps([n for n in json.loads(p.read_text())["nodes"]]).find('"gate_proof"'):][:400],
              str(proof)[:200])
        d = json.loads(p.read_text())
        d["nodes"][0]["status"] = "closed"
        p.write_text(json.dumps(d, indent=1))
        rc, out = run(str(p))
        check("validate reports a closed node whose control never ran",
              rc == 1 and "VACUOUS_NEGATIVE" in out and "never shown able to fail" in out,
              out[:260])

        # 2. rc=0 stays the vacuous case it always was: proven false, exit 1.
        p = plan(tmp / "rc0", [node("A", gate="true", gate_negative="true")])
        rc, out = run(str(p), "--prove-gate", "A")
        proof, _ = proof_of(p)
        check("a negative that exits 0 is VACUOUS with exit 1", rc == 1, f"{rc} {out[-200:]}")
        check("the rc=0 verdict is VACUOUS", proof.get("verdict") == "VACUOUS", str(proof)[:200])
        check("the rc=0 reason is NEGATIVE_PASSED",
              "NEGATIVE_PASSED" in str(proof.get("negative_reason")), str(proof)[:240])

        # 3. rc=1 is the only falsification: PROVEN, and the reason says so.
        p = plan(tmp / "rc1", [node("A", gate="true", gate_negative=exit_cmd(1))])
        rc, out = run(str(p), "--prove-gate", "A")
        proof, _ = proof_of(p)
        check("a negative that exits 1 proves the gate", rc == 0 and "PROVEN A" in out, out[-200:])
        check("the rc=1 reason is NON_VACUOUS_DETECTION",
              str(proof.get("negative_reason", "")).startswith("NON_VACUOUS_DETECTION"),
              str(proof)[:240])

        # 4. command-not-found and a signal are both "the control never reached a verdict".
        for name, cmd, want in (("rc127", exit_cmd(127), "VACUOUS_NEGATIVE"),
                                ("signal", "python3 -c 'import os,signal;"
                                           "os.kill(os.getpid(), signal.SIGKILL)'",
                                 "CRASHED_NEGATIVE")):
            p = plan(tmp / name, [node("A", gate="true", gate_negative=cmd)])
            rc, out = run(str(p), "--prove-gate", "A")
            proof, _ = proof_of(p)
            check(f"a negative ending in {name} is refused as {want}",
                  rc == 2 and proof.get("verdict") == want, f"{rc} {str(proof)[:160]}")
            check(f"the {name} refusal says the control cannot show the gate can fail",
                  "cannot show this gate is able to fail" in out, out[-200:])

        # 5. a declared receipt is hashed on both sides of the control.
        rec_rel = "run/receipts/g.json"
        body = '{"verdict": "PROVEN", "pass": 1, "ran": "2026-11-29T02:40:00-0600",' \
               ' "vmhwm_MiB": 109}\n'

        def receipt_home(tag, negative):
            home = tmp / tag
            (home / "run" / "receipts").mkdir(parents=True, exist_ok=True)
            (home / "run" / "receipts" / "g.json").write_text(body)
            return plan(home, [node("A", gate=f"test -f {rec_rel}", gate_negative=negative,
                                    gate_receipt_path=rec_rel)])

        p = receipt_home("rec-clean", exit_cmd(1))
        rc, out = run(str(p), "--prove-gate", "A")
        proof, _ = proof_of(p)
        want = sha(tmp / "rec-clean" / rec_rel)
        check("a clean control leaves the receipt untouched and proves the gate",
              rc == 0 and "CANONICAL_RECEIPT_UNTOUCHED" in str(proof.get("negative_reason")),
              f"{rc} {str(proof)[:240]}")
        check("the proof stamps the receipt's raw digest",
              proof.get("receipt_file_sha256") == want, str(proof)[:240])
        check("the proof stamps the receipt's scientific digest",
              len(str(proof.get("receipt_scientific_sha256"))) == 64, str(proof)[:240])

        p = receipt_home("rec-clobber", f"printf '%s' '{{\"verdict\": \"FAIL\"}}' > {rec_rel};"
                                      " exit 1")
        rc, out = run(str(p), "--prove-gate", "A")
        proof, _ = proof_of(p)
        check("a control that rewrites its own canonical receipt is refused",
              rc == 1 and proof.get("verdict") == "RECEIPT_CLOBBERED", f"{rc} {str(proof)[:200]}")
        check("the clobber refusal names the receipt it destroyed",
              rec_rel in out and "RECEIPT_CLOBBERED" in out, out[-260:])
        check("a clobbered receipt gets no raw stamp",
              "receipt_file_sha256" not in proof, str(proof)[:240])
        check("a clobbered receipt gets no scientific stamp",
              "receipt_scientific_sha256" not in proof, str(proof)[:240])
        check("the clobber reason carries both receipt digests it saw",
              proof["negative_reason"].count("rewrote its own canonical receipt") == 1
              and "run/receipts/g.json" in proof["negative_reason"],
              proof["negative_reason"][:200])

        # 6. the scientific digest ignores telemetry and catches a changed result.
        p = receipt_home("rec-sci", exit_cmd(1))
        run(str(p), "--prove-gate", "A")
        first = proof_of(p)[0]
        (tmp / "rec-sci" / rec_rel).write_text(
            '{"pass": 1, "ran": "2026-11-29T05:00:00-0600", "verdict": "PROVEN",'
            ' "vmhwm_MiB": 108}\n', encoding="utf-8")
        run(str(p), "--prove-gate", "A")
        second = proof_of(p)[0]
        check("a re-measurement moves the raw digest",
              second["receipt_file_sha256"] != first["receipt_file_sha256"],
              f'{first["receipt_file_sha256"][:12]} {second["receipt_file_sha256"][:12]}')
        check("a re-measurement never moves the scientific digest",
              second["receipt_scientific_sha256"] == first["receipt_scientific_sha256"],
              f'{first["receipt_scientific_sha256"][:12]} {second["receipt_scientific_sha256"][:12]}')
        (tmp / "rec-sci" / rec_rel).write_text('{"pass": 0, "verdict": "FAIL"}\n', encoding="utf-8")
        run(str(p), "--prove-gate", "A")
        check("a changed result moves the scientific digest",
              proof_of(p)[0]["receipt_scientific_sha256"] != first["receipt_scientific_sha256"],
              str(proof_of(p)[0])[:240])

        # 7. --repin runs the same boundary: a control that exits 2 cannot authorize a freeze break.
        p = plan(tmp / "repin", [node("A", gate="printf 'v1\\n' > a.txt",
                                     gate_negative=exit_cmd(1))])
        rc, out = run(str(p), "--prove-gate", "A")
        check("--repin fixture proves A", rc == 0, out[-200:])
        rc, out = run(str(p), "--run-gate", "A")
        check("--repin fixture closes A", rc == 0, out[-200:])
        d = json.loads(p.read_text())
        d["nodes"][0]["artifact"] = {"path": "a.txt", "rerun_ok": True,
                                     "sha256": sha(tmp / "repin" / "a.txt")}
        p.write_text(json.dumps(d, indent=1))
        check("--repin fixture validates clean", run(str(p))[0] == 0, run(str(p))[1][:200])
        (tmp / "repin" / "a.txt").write_text("v2\n", encoding="utf-8")
        d = json.loads(p.read_text())
        d["nodes"][0]["gate_negative"] = exit_cmd(2)
        p.write_text(json.dumps(d, indent=1))
        rc, out = run(str(p), "--repin", "A", "--why", "authorized repair: a refactor shifted it")
        check("--repin refuses a control that exits 2", rc == 2 and "NOT REPINNED" in out,
              f"{rc} {out[-240:]}")
        check("the --repin refusal names VACUOUS_NEGATIVE", "VACUOUS_NEGATIVE" in out, out[-240:])
        check("the refused --repin leaves the pin where it was",
              json.loads(p.read_text())["nodes"][0]["artifact"]["sha256"]
              == hashlib.sha256(b"v1\n").hexdigest(), str(d["nodes"][0]["artifact"])[:120])
        d = json.loads(p.read_text())
        d["nodes"][0]["gate_negative"] = exit_cmd(1)
        p.write_text(json.dumps(d, indent=1))
        rc, out = run(str(p), "--repin", "A", "--why", "authorized repair: a refactor shifted it")
        check("the same --repin passes once the control fails as declared", rc == 0, out[-240:])
        check("the passing --repin moved the pin to the new bytes",
              json.loads(p.read_text())["nodes"][0]["artifact"]["sha256"]
              == sha(tmp / "repin" / "a.txt"), out[-200:])

        p = receipt_home("repin-clobber", f"printf '%s' 'clobbered' > {rec_rel}; exit 1")
        rc, out = run(str(p), "--prove-gate", "A")
        check("--repin boundary: a clobbering control is refused at prove-gate",
              rc == 1 and "RECEIPT_CLOBBERED" in out, f"{rc} {out[-200:]}")
        # 8. F-4 anti-deadlock: a gate that reads its own canonical receipt must be able to
        #    rewrite it. CFS-G8's closure gate re-hashed the stored file under the volatile-key
        #    set of the current build, so a receipt written when that set was smaller matched no
        #    digest the new code could compute and every run refused - the gate deadlocked on the
        #    output it existed to write. The rule this pins: grade stored bytes on what they
        #    DECLARE, and verify a digest only against what THIS run just wrote.
        def closure_home(tag, mode):
            home = tmp / tag
            (home / "run" / "receipts").mkdir(parents=True, exist_ok=True)
            (home / "run" / "receipts" / "g.json").write_text(
                closure_receipt(["ran"], "411"), encoding="utf-8")
            (home / "closure_gate.py").write_text(CLOSURE_GATE, encoding="utf-8")
            return plan(home, [node("A", gate=f"python3 closure_gate.py --check {mode}",
                                    gate_negative=exit_cmd(1), gate_receipt_path=rec_rel)])

        p = closure_home("f4-declare", "declare")
        seeded = (tmp / "f4-declare" / rec_rel).read_text()
        rc1, out1 = run(str(p), "--run-gate", "A")
        first = json.loads((tmp / "f4-declare" / rec_rel).read_text())
        rc2, out2 = run(str(p), "--run-gate", "A")
        second = json.loads((tmp / "f4-declare" / rec_rel).read_text())
        check("a gate that reads its own stored receipt passes on the first run",
              rc1 == 0, f"{rc1} {out1[-200:]}")
        check("the same gate passes again on the immediate re-run",
              rc2 == 0, f"{rc2} {out2[-200:]}")
        check("both runs rewrote the receipt they read",
              first["rss_mib"] == "412" and second["rss_mib"] == "413"
              and first["rss_mib"] != json.loads(seeded)["rss_mib"],
              f'{first["rss_mib"]} {second["rss_mib"]}')
        check("a re-run moves telemetry but never the content digest",
              first["content_sha256"] == second["content_sha256"],
              f'{first["content_sha256"][:12]} {second["content_sha256"][:12]}')
        rc, out = run(str(p), "--prove-gate", "A")
        proof, _ = proof_of(p)
        check("the declaration gate is provable against its rc=1 control",
              rc == 0 and "NON_VACUOUS_DETECTION" in str(proof.get("negative_reason")),
              f"{rc} {str(proof)[:200]}")
        check("and its control leaves the receipt it reads untouched",
              "CANONICAL_RECEIPT_UNTOUCHED" in str(proof.get("negative_reason")),
              str(proof)[:240])

        p = closure_home("f4-rehash", "rehash")
        seeded = (tmp / "f4-rehash" / rec_rel).read_text()
        rc1, out1 = run(str(p), "--run-gate", "A")
        rc2, out2 = run(str(p), "--run-gate", "A")
        check("re-hashing stored bytes under today's volatile set refuses the older receipt",
              rc1 == 1 and "VOLATILE_SET_DRIFT" in out1, f"{rc1} {out1[-200:]}")
        check("that refusal is a permanent deadlock, not a one-time repair",
              rc2 == 1 and "VOLATILE_SET_DRIFT" in out2, f"{rc2} {out2[-200:]}")
        check("no run of the deadlocked gate can write the receipt it demands",
              (tmp / "f4-rehash" / rec_rel).read_text() == seeded, out1[-160:])
        rc, out = run(str(p), "--prove-gate", "A")
        check("a deadlocked gate cannot be proven", rc == 2 and "NOT PROVEN" in out,
              f"{rc} {out[-200:]}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\nprove-gate harness: {TOTAL} checks, {len(FAILS)} failure(s)")
    return 1 if FAILS else 0


import shutil  # noqa: E402  (used only by the cleanup in main)
if __name__ == "__main__":
    sys.exit(main())
