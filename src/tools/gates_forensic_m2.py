#!/usr/bin/env python3
# spine-gate: --json-out PATH --quiet
"""F2G: the extracted omp_core package must do exactly what the Sprint M1 fix already proved.

Sprint M1 defused the 0-byte receipt writer inside one gate and one guard. Sprint M2 lifts the
primitives that fix relied on - streamed digests, the shared-inode refusal, atomic landing,
authoritative pinning, verdict I/O - into `src/omp_core/`, so the next audit imports them instead
of re-deriving them and the guard CLI becomes a thin delegation. This gate grades the package at
its own boundary, in throwaway trees only:

  A immutability   a clean snapshot/verify round trip is rc 0; every drift class (TRUNCATED,
                   GROWN, MODIFIED, MISSING, ADDED) is rc 1 naming the offending path; a pin list
                   that is empty, foreign or escaping the tree fails closed instead of grading
                   "nothing moved" as green.
  B atomic_mutant  os.replace keeps a live hard-linked twin intact where an in-place write
                   destroys it; refuse_shared_inode refuses the twin's inode and permits a private
                   one; a landing never strands a temp file.
  C pinning        streamed SHA-256 equals sha256sum on a >40 MiB file at every chunk size;
                   inputs_immutable catches truncation, vanishing, same-size edits and inode
                   swaps; the leak scanner fires on each machine-local marker and stays quiet on
                   a clean rendered verdict.
  D gate_io        one serialization, byte-identical --check (semantic AND formatting drift),
                   --json-out refused inside the graded subtree, an external verdict leaving the
                   authoritative tree byte-identical.
  E shim           src/tools/receipt_immutability_guard.py keeps the CLI contract of the library
                   it now delegates to: same tokens, same exit codes, same refusals; and S3G's
                   mutant guard raises the package's own error type.

Nothing here writes inside harness/vendor: the whole subtree is pinned at entry and diffed at
exit, and the verdict reports the machine-local path leaks found in its own rendered JSON.
"""
import argparse
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SCAFFOLD = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SCAFFOLD / "src"))
from omp_core import atomic_mutant, gate_io, immutability, pinning  # noqa: E402

MODULES = ("__init__.py", "atomic_mutant.py", "gate_io.py", "immutability.py", "pinning.py")
VENDOR = "harness/vendor"
GUARD_REL = "src/tools/receipt_immutability_guard.py"
VERDICT_REL = VENDOR + "/transfer_synthesis/f2g_omp_core_verdict.json"
ARTIFACT = "transfer_synthesis/f2g_omp_core_verdict.json"
RECEIPT_REL = VENDOR + "/askap_racs_low2/run/module5/pm_receipt.json"
BIG_MIB = 41

CHECKS = []
FAILURES = []
SINK = io.StringIO()          # library chatter is graded, never printed
QUIET = False
TMP = None


def scrub(text):
    """No fixture path survives into a check detail."""
    if TMP is not None:
        # Longest form first: replacing "/tmp" before the run's own directory would leave the
        # random suffix in the text, and a verdict that cannot be byte-reproduced cannot be checked.
        for form in sorted({str(TMP), str(TMP.resolve()), tempfile.gettempdir()}, key=len, reverse=True):
            text = text.replace(form, "<TMP>")
    return text


ARM = ["omp_core"]


def arm(name):
    """Attribute every check the running arm adds to the module it grades."""
    ARM[0] = name


def add(name, ok, detail=""):
    CHECKS.append({"check": name, "module": ARM[0], "ok": bool(ok),
                   "detail": scrub(str(detail))[:200]})
    if not ok:
        FAILURES.append(name)
    if not QUIET:
        print(f"F2G {'ok  ' if ok else 'FAIL'} {name} {scrub(str(detail))[:110]}", file=sys.stderr)


def write_at(directory, rel, data):
    p = Path(directory) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))
    return p


def arm_immutability(tmp):
    arm("immutability.py")
    """A: pinning a tree that no mutant touched is green; every way it can move is red."""
    root = tmp / "impl"
    vendor = root / VENDOR
    write_at(vendor, "a.json", '{"a":1}\n')
    write_at(vendor, "deep/b.csv", "x,y\n1,2\n")
    write_at(vendor, "notes.md", "not a receipt\n")
    rels = immutability.authoritative(root, [VENDOR])
    add("auth_lists_only_json_csv_sorted",
        rels == ["harness/vendor/a.json", "harness/vendor/deep/b.csv"], ";".join(rels))

    snap = tmp / "snap-clean.json"
    rc_s = immutability.snapshot(root, [VENDOR], snap, out=SINK, err=SINK)
    rc_v = immutability.verify(root, snap, out=SINK, err=SINK)
    add("snapshot_and_verify_clean_control", (rc_s, rc_v) == (0, 0), f"rc={rc_s}/{rc_v}")

    doc = json.loads(snap.read_text(encoding="utf-8"))
    add("snapshot_document_pins_path_size_digest",
        doc["artifact"] == immutability.ARTIFACT and doc["schema_version"] == immutability.SCHEMA
        and doc["count"] == 2 and doc["total_bytes"] == sum(f["bytes"] for f in doc["files"])
        and [f["path"] for f in doc["files"]] == sorted(f["path"] for f in doc["files"])
        and all(len(f["sha256"]) == 64 for f in doc["files"]),
        f"count={doc['count']} bytes={doc['total_bytes']}")

    keep = (vendor / "a.json").read_bytes()
    for label, word, mutate in (
            ("truncated", "TRUNCATED", lambda: (vendor / "a.json").write_bytes(b"{")),
            ("grown", "GROWN", lambda: (vendor / "a.json").write_bytes(b'{"a":1}\npadded\n')),
            ("modified_same_size", "MODIFIED", lambda: (vendor / "a.json").write_bytes(b'{"b":2}\n')),
            ("vanished", "MISSING", lambda: (vendor / "a.json").unlink()),
            ("added", "ADDED", lambda: (vendor / "c.json").write_bytes(b"{}\n"))):
        snap_x = tmp / f"snap-{label}.json"
        if immutability.snapshot(root, [VENDOR], snap_x, out=SINK, err=SINK) != 0:
            add(f"verify_refuses_{label}", False, "control snapshot refused")
            continue
        mutate()
        sink = io.StringIO()
        rc = immutability.verify(root, snap_x, out=sink, err=SINK)
        text = sink.getvalue()
        offender = "harness/vendor/c.json" if label == "added" else "harness/vendor/a.json"
        add(f"verify_refuses_{label}",
            rc == immutability.RC_WRITE_THROUGH and immutability.FAIL_TOKEN in text
            and word in text and offender in text,
            text.strip().splitlines()[-1][:100] if text.strip() else f"rc={rc}")
        (vendor / "a.json").write_bytes(keep)
        (vendor / "c.json").unlink(missing_ok=True)

    def forge(name, **over):
        p = tmp / name
        body = {"artifact": immutability.ARTIFACT, "schema_version": immutability.SCHEMA,
                "roots": [VENDOR], "ext": sorted(immutability.EXT), "count": 1, "total_bytes": 7,
                "files": [{"bytes": 7, "path": "harness/vendor/a.json", "sha256": "0" * 64}]}
        body.update(over)
        p.write_text(json.dumps(body), encoding="utf-8")
        return p

    bad_sink = io.StringIO()
    empty_tree = tmp / "impl-empty"
    (empty_tree / VENDOR).mkdir(parents=True)
    rc = immutability.snapshot(empty_tree, [VENDOR], tmp / "snap-empty.json", out=SINK, err=bad_sink)
    add("snapshot_refuses_empty_pin_list",
        rc == immutability.RC_USAGE and immutability.EMPTY_TOKEN in bad_sink.getvalue(),
        bad_sink.getvalue().strip()[:100])
    for name, want, over in (
            ("verify_refuses_empty_pin_list", "files", {"files": [], "count": 0, "total_bytes": 0}),
            ("verify_refuses_traversal_pinned_path", "path", {"files": [{"bytes": 7, "path": "../escape.json", "sha256": "0" * 64}]}),
            ("verify_refuses_absolute_pinned_path", "path", {"files": [{"bytes": 7, "path": "/etc/passwd", "sha256": "0" * 64}]}),
            ("verify_refuses_foreign_artifact", "artifact", {"artifact": "SOME-OTHER-SNAPSHOT"}),
            ("verify_refuses_wrong_schema", "schema", {"schema_version": "9.9"})):
        rc = immutability.verify(root, forge(name + ".json", **over), out=SINK, err=bad_sink)
        add(name, rc == immutability.RC_USAGE and immutability.UNSAFE_TOKEN in bad_sink.getvalue()
            if want != "files" else
            rc == immutability.RC_USAGE and immutability.EMPTY_TOKEN in bad_sink.getvalue(),
            f"rc={rc}")
    unreadable = tmp / "snap-unreadable.json"
    unreadable.write_text("{not json", encoding="utf-8")
    rc = immutability.verify(root, unreadable, out=SINK, err=bad_sink)
    add("verify_refuses_unreadable_snapshot",
        rc == immutability.RC_USAGE and immutability.UNSAFE_TOKEN in bad_sink.getvalue(), f"rc={rc}")
    err_sink = io.StringIO()
    rc = immutability.snapshot(root, ["harness/nope"], tmp / "snap-root.json", out=SINK, err=err_sink)
    add("snapshot_refuses_absent_root",
        rc == immutability.RC_USAGE and "ROOT-ABSENT" in err_sink.getvalue(), f"rc={rc}")


def arm_atomic(tmp):
    arm("atomic_mutant.py")
    """B: landing bytes must never travel through an inode somebody else still holds."""
    base = tmp / "atomic"
    live = write_at(base / VENDOR, "pm_receipt.json", json.dumps({"rows": 8}, indent=1) + "\n")
    payload = live.read_bytes()
    alias = base / "fixture_alias.json"
    os.link(live, alias)
    twin_bytes = payload
    new_body = json.dumps({"rows": 0}, indent=1).encode() + b"\n"
    landed = atomic_mutant.atomic_write(live, new_body)
    add("atomic_replace_preserves_hardlinked_twin",
        landed == len(new_body) and live.read_bytes() == new_body and alias.read_bytes() == twin_bytes,
        f"twin={len(alias.read_bytes())} want={len(twin_bytes)}")

    ctl_live = write_at(base / VENDOR, "ctl_receipt.json", twin_bytes)
    ctl_alias = base / "ctl_alias.json"
    os.link(ctl_live, ctl_alias)
    with open(ctl_live, "r+b") as fh:
        fh.truncate(0)
    add("inplace_truncate_reaches_twin_control",
        ctl_alias.stat().st_size == 0 and ctl_live.stat().st_size == 0,
        f"twin={ctl_alias.stat().st_size}")
    atomic_mutant.atomic_write(live, payload)

    deep = base / "deep" / "nested" / "x.json"
    atomic_mutant.atomic_write(deep, "made by parents\n")
    add("atomic_write_creates_missing_parents",
        deep.read_text(encoding="utf-8") == "made by parents\n", deep.name)

    refused = None
    try:
        atomic_mutant.atomic_write(base / "nope.json", 7)
    except TypeError as exc:
        refused = type(exc).__name__
    add("atomic_write_refuses_non_bytes",
        refused == "TypeError" and not (base / "nope.json").exists(), str(refused))

    strays = [p.name for p in [base, base / VENDOR, base / "deep" / "nested"]
              for p in p.iterdir() if p.name.endswith(atomic_mutant.TMP_SUFFIX)]
    add("atomic_write_leaves_no_temp", not strays, f"strays={len(strays)}")

    priv = atomic_mutant.private_copy(live, base / "arm" / "priv.json")
    st_priv = os.stat(priv)
    add("private_copy_is_not_a_link",
        (st_priv.st_ino, st_priv.st_dev) != (live.stat().st_ino, live.stat().st_dev)
        and priv.read_bytes() == live.read_bytes() and st_priv.st_nlink == 1,
        f"nlink={st_priv.st_nlink}")

    def refusal(path, want, twin_of=None, label="arm"):
        try:
            return atomic_mutant.refuse_shared_inode(path, twin=twin_of, want_nlink=want, label=label)
        except Exception as exc:                                    # noqa: BLE001
            return exc

    got = refusal(priv, 1)
    add("refuse_permits_private_inode", isinstance(got, os.stat_result), type(got).__name__)
    os.link(priv, base / "priv_dup.json")           # a second name on the mutant's own inode
    add("refuse_refuses_extra_link",
        isinstance(refusal(priv, 1), atomic_mutant.InodeSharedError)
        and atomic_mutant.INODE_SHARED_TOKEN in str(refusal(priv, 1)), "nlink=2 want=1")
    add("refuse_refuses_live_twin_inode",
        atomic_mutant.INODE_SHARED_TOKEN in str(refusal(priv, 2, twin_of=priv)),
        "same inode as the twin")
    add("refuse_never_permits_an_unstatable_path",
        isinstance(refusal(base / "vanished-alias.json", 1), OSError),
        type(refusal(base / "vanished-alias.json", 1)).__name__)


def arm_pinning(tmp):
    arm("pinning.py")
    """C: digests stream, inputs hold, and machine-local paths never reach an artifact."""
    root = tmp / "pin"
    vendor = root / VENDOR
    small = write_at(vendor, "small.json", '{"a":1}\n')
    block = b"omp-core-stream-" * 64
    medium = vendor / "medium.bin"
    with open(medium, "wb") as fh:
        for _ in range(3 * pinning.CHUNK // len(block) + 1):
            fh.write(block)
        fh.write(b"tail")
    big = vendor / "big.bin"
    with open(big, "wb") as fh:
        for _ in range(BIG_MIB):
            fh.write(block * (pinning.CHUNK // len(block)))
        fh.write(b"END")
    rels = [f"{VENDOR}/small.json", f"{VENDOR}/medium.bin", f"{VENDOR}/big.bin"]
    cli = subprocess.run(["sha256sum"] + rels, cwd=str(root), capture_output=True, text=True,
                         timeout=600)
    want = dict((ln.split(None, 1)[1].strip(), ln.split(None, 1)[0])
                for ln in cli.stdout.strip().splitlines())
    got = {r: pinning.sha256_file(root / r) for r in rels}
    big_bytes = big.stat().st_size
    add("sha256_matches_sha256sum_on_41mib",
        cli.returncode == 0 and want == got and big_bytes > 40 * 1024 * 1024,
        f"big={big_bytes} chunk={pinning.CHUNK}")

    whole = hashlib.sha256(medium.read_bytes()).hexdigest()
    sizes = [64, 4096, pinning.CHUNK, 1 << 26]
    add("sha256_is_chunk_invariant",
        all(pinning.sha256_file(medium, chunk=c) == whole for c in sizes),
        "sizes=" + ",".join(str(c) for c in sizes))

    abc = tmp / "abc.bin"
    abc.write_bytes(b"abc")
    none = tmp / "none.bin"
    none.write_bytes(b"")
    add("sha256_known_vectors",
        pinning.sha256_file(abc) == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
        and pinning.sha256_file(none) == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "abc + empty")

    paths = [small, medium]
    base_bytes = small.read_bytes()

    def ctx(mutate=None):
        try:
            with pinning.inputs_immutable(paths):
                if mutate is not None:
                    mutate()
            return None
        except pinning.PinDriftError as exc:
            return str(exc)

    add("pin_diff_empty_when_nothing_moves",
        pinning.pin_diff(pinning.pin_inputs(paths), pinning.pin_inputs(paths)) == [], "no rows")
    add("pin_context_passes_when_inputs_hold", ctx() is None, scrub(ctx() or "no drift"))
    for label, word, mutate in (
            ("in_block_truncation", "MODIFIED", lambda: small.write_bytes(b"{")),
            ("vanished_input", "MISSING", lambda: small.unlink()),
            ("same_size_new_bytes", "MODIFIED", lambda: small.write_bytes(b'{"b":2}\n')),
            ("identical_bytes_new_inode", "INODE-SWAPPED",
             lambda: atomic_mutant.atomic_write(small, base_bytes))):
        msg = ctx(mutate)
        add(f"pin_context_refuses_{label}",
            msg is not None and pinning.DRIFT_TOKEN in msg and word in msg, (msg or "no drift")[:100])
        small.write_bytes(base_bytes)

    marked = f"home=/home/operator omp=/home/operator/.omp/agent t=/tmp/a /tmp/b tree={tmp}"
    found = dict(pinning.find_path_leaks(marked))
    add("leak_scanner_finds_each_marker",
        all(t in found for t in pinning.LEAK_TOKENS),
        ",".join(sorted(t.strip("/.") for t in found)))
    add("leak_scanner_finds_leaks_in_temp_tree", pinning.count_path_leaks(scrub(str(tmp))) == 0
        and pinning.count_path_leaks(str(tmp)) >= 1, f"raw={pinning.count_path_leaks(str(tmp))}")
    add("leak_count_matches_pair_sum",
        pinning.count_path_leaks(marked) == sum(found.values()), f"total={sum(found.values())}")
    clean = gate_io.render_verdict(gate_io.verdict_document(
        [{"check": "a_row", "ok": True, "detail": "harness/vendor/a.json TRUNCATED 7 -> 1 bytes"}],
        ARTIFACT))
    add("leak_scanner_clean_rendered_verdict_zero", pinning.count_path_leaks(clean) == 0, "leaks=0")


def arm_gate_io(tmp):
    arm("gate_io.py")
    """D: one serialization, byte-identical checks, and a verdict that cannot write itself home."""
    doc = gate_io.verdict_document(
        [{"check": "zeta", "ok": True, "detail": "d"}, {"check": "alpha", "ok": True},
         {"check": "mid", "ok": True, "detail": "harness/vendor/a.json"}], ARTIFACT)
    rendered = gate_io.render_verdict(doc)
    add("render_verdict_sorted_indent_newline",
        rendered.endswith("}\n")
        and rendered == json.dumps(json.loads(rendered), indent=gate_io.INDENT, sort_keys=True) + "\n",
        f"indent={gate_io.INDENT} bytes={len(rendered)}")
    add("render_verdict_key_order_independent",
        gate_io.render_verdict({"b": 1, "a": [1, 2]}) == gate_io.render_verdict({"a": [1, 2], "b": 1}),
        "same bytes")
    rows = [r["check"] for r in doc["checks"]]
    add("verdict_document_rows_sorted_by_name", rows == sorted(rows) and rows == ["alpha", "mid", "zeta"],
        ",".join(rows))
    add("verdict_document_pass_shape",
        doc["verdict"] == "PASS" and doc["rc"] == 0 and doc["checks_run"] == 3
        and doc["checks_failed"] == [] and doc["artifact"] == ARTIFACT, f"rc={doc['rc']}")
    broken = gate_io.verdict_document([{"check": "a", "ok": True}, {"check": "b", "ok": False}], ARTIFACT)
    add("verdict_document_failure_forces_rc1",
        broken["verdict"] == "FAIL" and broken["rc"] == 1 and broken["checks_failed"] == ["b"],
        f"rc={broken['rc']}")
    leaky = gate_io.verdict_document([{"check": "a", "ok": True}], ARTIFACT, path_leaks=2)
    add("verdict_document_leaks_force_fail",
        leaky["verdict"] == "FAIL" and leaky["rc"] == 1 and leaky["path_leaks"] == 2,
        f"leaks={leaky['path_leaks']}")

    target = tmp / "out" / "nested" / "v.json"
    gate_io.write_verdict(target, doc)
    strays = [p.name for p in target.parent.iterdir() if p.name.endswith(atomic_mutant.TMP_SUFFIX)]
    add("write_verdict_creates_parents_no_temp",
        target.read_text(encoding="utf-8") == rendered and not strays, f"strays={len(strays)}")

    sink = io.StringIO()
    rc_ok = gate_io.check_verdict(target, doc, out=sink)
    add("check_verdict_passes_on_matching_bytes",
        rc_ok == 0 and gate_io.CHECK_OK_TOKEN in sink.getvalue(), sink.getvalue().strip()[:90])
    moved = dict(doc)
    moved["checks_run"] = 99
    drift_sink = io.StringIO()
    rc_sem = gate_io.check_verdict(target, moved, out=drift_sink)
    add("check_verdict_refuses_semantic_drift",
        rc_sem == 1 and gate_io.CHECK_DRIFT_TOKEN in drift_sink.getvalue(),
        drift_sink.getvalue().strip()[:90])
    add("check_verdict_refuses_formatting_drift",
        gate_io.check_verdict(target, doc, indent=4, out=io.StringIO()) == 1, "rc=1")
    add("check_verdict_refuses_absent_file",
        gate_io.check_verdict(tmp / "never-written.json", doc, out=io.StringIO()) == 1, "rc=1")

    fake_root = tmp / "vendorctl"
    (fake_root / VENDOR / "transfer_synthesis").mkdir(parents=True)

    def resolves(value, **kw):
        try:
            return gate_io.resolve_json_out(value, fake_root, VERDICT_REL, **kw)
        except gate_io.SelfMutationError as exc:
            return exc

    inside = resolves(str(fake_root / VENDOR / "transfer_synthesis" / "x.json"))
    add("resolve_refuses_in_tree_json_out",
        isinstance(inside, gate_io.SelfMutationError)
        and gate_io.SELF_MUTATION_TOKEN in str(inside), str(inside)[:110])
    dotted = resolves(str(fake_root / "harness" / ".." / VENDOR / "x.json"))
    add("resolve_refuses_dotted_path_into_vendor", isinstance(dotted, gate_io.SelfMutationError),
        str(dotted)[:110])
    sibling = resolves(str(fake_root / (VENDOR + "ling") / "x.json"))
    add("resolve_allows_sibling_named_vendor", not isinstance(sibling, gate_io.SelfMutationError),
        "not a protected prefix")
    elsewhere = resolves(str(tmp / "external_verdict.json"))
    add("resolve_passes_absolute_outside_tree", not isinstance(elsewhere, gate_io.SelfMutationError),
        Path(elsewhere).name)
    default = resolves(None, allow_authoritative=True)
    add("resolve_default_lands_at_shipped_artifact", str(default) == str(fake_root / VERDICT_REL),
        Path(str(default)).name)
    cwd = Path.cwd()
    try:
        os.chdir(tmp)
        rel = resolves("verdicts/v.json")
        add("resolve_relative_value_against_cwd", str(rel) == str(tmp / "verdicts" / "v.json"),
            str(rel).replace(str(tmp), "<TMP>"))
    finally:
        os.chdir(cwd)
    ap = argparse.ArgumentParser(prog="probe")
    gate_io.add_json_out(ap, VERDICT_REL)
    ns = ap.parse_args(["--json-out", "somewhere.json", "--check"])
    add("add_json_out_registers_both_flags",
        ns.json_out == "somewhere.json" and ns.check is True, "flags parse")

    vroot = tmp / "extjson"
    (vroot / VENDOR / "transfer_synthesis").mkdir(parents=True)
    write_at(vroot / VENDOR, "f1g_forensic_verdict.json", '{"verdict":"PASS"}\n')
    def tree():
        return [str(p) for p in sorted((vroot / VENDOR).rglob("*")) if p.is_file()]
    before = pinning.pin_inputs(tree())
    out_path = gate_io.resolve_json_out(str(tmp / "external" / "verdict.json"), vroot, VERDICT_REL)
    gate_io.write_verdict(out_path, doc)
    add("external_json_out_leaves_vendor_untouched",
        pinning.pin_diff(before, pinning.pin_inputs(tree())) == []
        and Path(os.path.realpath(out_path)) == Path(os.path.realpath(str(tmp / "external" / "verdict.json")))
        and not (vroot / VERDICT_REL).exists(),
        "vendor byte-identical, nothing written in tree")


def overlay_guard(root):
    """Land the shim and the package it delegates to at their real relative positions.

    The guard derives its authoritative ROOT from its own file, so a faithful CLI test has to run
    an overlay inside the fixture tree; that also proves the package relocates with the tool.
    """
    (root / GUARD_REL).parent.mkdir(parents=True, exist_ok=True)
    (root / "src" / "omp_core").mkdir(parents=True, exist_ok=True)
    shutil.copy2(SCAFFOLD / GUARD_REL, root / GUARD_REL)
    for m in MODULES:
        shutil.copy2(SCAFFOLD / "src" / "omp_core" / m, root / "src" / "omp_core" / m)


def run_guard(cwd, args):
    p = subprocess.run([sys.executable, GUARD_REL] + [str(a) for a in args],
                       cwd=str(cwd), capture_output=True, text=True, timeout=600)
    return p.returncode, p.stdout + p.stderr


def arm_shim(tmp):
    arm("receipt_immutability_guard.py")
    """E: the guard CLI still speaks the vocabulary its callers grade."""
    root = tmp / "shim"
    vendor = root / VENDOR
    write_at(vendor, "keep.json", '{"keep":1}\n')
    write_at(vendor, "victim.json", '{"victim":"0123456789"}\n')
    write_at(vendor, "notes.txt", "not pinned\n")
    write_at(vendor, "sub/notes.txt", "nothing extensible here\n")
    write_at(vendor, "sub/only.json", '{"only":1}\n')
    overlay_guard(root)
    snap = tmp / "shim-snap.json"

    rc, out = run_guard(root, ["--snapshot", snap, "--roots", VENDOR])
    add("shim_clean_snapshot_reports_pinned_count",
        rc == 0 and immutability.OK_TOKEN in out and "pinned=3" in out and "roots=harness/vendor" in out,
        out.strip()[:100])
    doc = json.loads(snap.read_text(encoding="utf-8"))
    add("shim_snapshot_paths_are_repo_relative",
        all(f["path"].startswith("harness/vendor/") and ".." not in Path(f["path"]).parts
            for f in doc["files"]), f"count={doc['count']}")
    rc, out = run_guard(root, ["--verify", snap])
    add("shim_clean_verify_ok",
        rc == 0 and immutability.OK_TOKEN in out and "checked=3" in out, out.strip()[:100])

    write_at(vendor, "victim.json", '{"victim":')
    rc, out = run_guard(root, ["--verify", snap])
    add("shim_refuses_truncation_with_write_through_token",
        rc == immutability.RC_WRITE_THROUGH and immutability.FAIL_TOKEN in out
        and "harness/vendor/victim.json" in out and "TRUNCATED" in out, out.strip().splitlines()[-1][:100])
    write_at(vendor, "victim.json", '{"victim":"0123456789"}\n')

    rc, out = run_guard(root, ["--roots", VENDOR + "/sub", "--snapshot", tmp / "sub.json"])
    add("shim_roots_flag_scans_only_those_roots", rc == 0 and "pinned=1" in out, out.strip()[:100])

    evil = tmp / "evil-snap.json"
    evil.write_text(json.dumps({"artifact": immutability.ARTIFACT,
                                "schema_version": immutability.SCHEMA, "roots": [VENDOR],
                                "files": [{"bytes": 1, "path": "../../etc/passwd", "sha256": "0" * 64}]}),
                    encoding="utf-8")
    rc, out = run_guard(root, ["--verify", evil])
    add("shim_refuses_traversal_snapshot",
        rc == immutability.RC_USAGE and immutability.UNSAFE_TOKEN in out, out.strip()[:100])

    rc, out = run_guard(root, [])
    add("shim_requires_a_mode", rc == immutability.RC_USAGE, f"rc={rc}")
    rc, out = run_guard(root, ["--snapshot", tmp / "x.json", "--verify", evil])
    add("shim_refuses_both_modes", rc == immutability.RC_USAGE, f"rc={rc}")
    rc, out = run_guard(root, ["--snapshot", tmp / "y.json", "--roots", "harness/nope"])
    add("shim_refuses_absent_root", rc == immutability.RC_USAGE and "ROOT-ABSENT" in out, f"rc={rc}")
    rc, out = run_guard(root, ["--help"])
    add("shim_help_lists_every_flag",
        rc == 0 and all(f in out for f in ("--snapshot", "--verify", "--roots")), f"rc={rc}")


def arm_delegation(tmp):
    arm("gates_synthesis_m3.py")
    """E2: S3G's mutant arm refuses through the package, not a private copy of the rule.

    No link and no write: handing S3G the live receipt as its own twin reproduces the Module 5
    condition exactly (the fixture's alias WAS the authoritative inode) and can only be refused
    by the twin branch of the guard. A refusal that never reaches the bytes is the contract.
    """
    twin = SCAFFOLD / RECEIPT_REL
    if not twin.is_file():
        add("s3g_guard_delegates_to_omp_core", False, "vendored receipt absent")
        return
    sys.path.insert(0, str(SCAFFOLD / "src/tools"))
    import gates_synthesis_m3 as m3  # noqa: WPS433
    before = twin.stat()
    err = None
    try:
        m3.refuse_shared_inode(twin, RECEIPT_REL, 1)
    except Exception as exc:                                         # noqa: BLE001
        err = exc
    priv = atomic_mutant.private_copy(twin, tmp / "delegation_priv.json")
    permitted = True
    try:
        m3.refuse_shared_inode(priv, RECEIPT_REL, 1)
    except Exception:                                                # noqa: BLE001
        permitted = False
    after = twin.stat()
    add("s3g_guard_delegates_to_omp_core",
        isinstance(err, atomic_mutant.InodeSharedError) and permitted
        and atomic_mutant.INODE_SHARED_TOKEN in str(err),
        f"{type(err).__module__}.{type(err).__name__} private_ok={permitted}")
    add("s3g_delegation_refusal_touches_no_bytes",
        (before.st_size, before.st_nlink, before.st_ino)
        == (after.st_size, after.st_nlink, after.st_ino),
        f"bytes={after.st_size} nlink={after.st_nlink}")


def vendor_files():
    return [str(p) for p in sorted((SCAFFOLD / VENDOR).rglob("*")) if p.is_file()]


def arm_self(vendor_pin, leaks):
    arm("f2g_verdict")
    """F: the graded tree is the artifact this gate must not touch, and its own doc must travel."""
    after = pinning.pin_inputs(vendor_files())
    drift = pinning.pin_diff(vendor_pin, after)
    add("self_vendor_tree_unchanged", drift == [], "; ".join(drift)[:200])
    multi = sorted(Path(k).name for k, v in after.items() if v.get("nlink", 1) > 1)
    add("self_vendor_files_have_one_link", not multi, f"shared={len(multi)}:{','.join(multi)[:120]}")
    add("verdict_zero_path_leaks", leaks == 0, f"leaks={leaks}")


def main(argv=None):
    global QUIET, TMP
    ap = argparse.ArgumentParser(prog="gates_forensic_m2", description="F2G: omp_core self-test gate")
    gate_io.add_json_out(ap, VERDICT_REL)
    ap.add_argument("--quiet", action="store_true", help="only the summary line")
    a = ap.parse_args(argv)
    QUIET = a.quiet

    tmp = Path(tempfile.mkdtemp(prefix="f2g-"))
    TMP = tmp
    vendor_pin = pinning.pin_inputs(vendor_files())
    try:
        arm_immutability(tmp)
        arm_atomic(tmp)
        arm_pinning(tmp)
        arm_gate_io(tmp)
        arm_shim(tmp)
        arm_delegation(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    extra = {"gate": "F2G", "modules": {m: len((SCAFFOLD / "src" / "omp_core" / m).read_text(
        encoding="utf-8").splitlines()) for m in MODULES},
        "gate_loc": len(Path(__file__).read_text(encoding="utf-8").splitlines())}

    def doc_with(leak_count):
        # The per-module tally is counted from the rows the document carries, so a verdict can
        # never claim a distribution its own checks do not add up to.
        by_module = {}
        for row in CHECKS:
            by_module[row["module"]] = by_module.get(row["module"], 0) + 1
        return gate_io.verdict_document(CHECKS, ARTIFACT, path_leaks=leak_count,
                                        extra=dict(extra, checks_by_module=dict(sorted(by_module.items()))))

    leaks = pinning.count_path_leaks(gate_io.render_verdict(doc_with(0)))
    arm_self(vendor_pin, leaks)

    doc = doc_with(leaks)
    if pinning.count_path_leaks(gate_io.render_verdict(doc)) != leaks:
        doc = doc_with(pinning.count_path_leaks(gate_io.render_verdict(doc)))

    extern = a.json_out is not None
    try:
        out_path = gate_io.resolve_json_out(a.json_out, SCAFFOLD, VERDICT_REL,
                                            allow_authoritative=not extern)
    except gate_io.SelfMutationError as exc:
        print(str(exc), file=sys.stderr)
        return immutability.RC_USAGE
    if a.check:
        check_rc = gate_io.check_verdict(out_path, doc, out=sys.stdout)
        rc = 0 if doc["rc"] == 0 and check_rc == 0 else 1
    else:
        gate_io.write_verdict(out_path, doc)
        rc = doc["rc"]
    if not QUIET or rc:
        print(f"F2G {doc['verdict']} checks={doc['checks_run']} failed={len(doc['checks_failed'])} "
              f"leaks={doc['path_leaks']} json={Path(str(out_path)).name} rc={rc}", file=sys.stderr)
        for name in doc["checks_failed"]:
            print(f"F2G FAILED {name}", file=sys.stderr)
    return rc


if __name__ == "__main__":
    sys.exit(main())
