#!/usr/bin/env python3
"""S4G - synthesis Module 4 gate.

# spine-gate: --json-out PATH --quiet

Grades the deliverables of Module 4 against the vendored receipts, without ever writing
through an authoritative file:

  * both PNGs on disk match `fig_manifest.json` (digest, size, pixel dimensions);
  * `synthesis_plots_gen.py --check` re-renders both figures byte-identically;
  * `synthesis_docs_gen.py --check` rebuilds both tracks and both site regions byte-identically;
  * `check_docs_assets.py` resolves every asset/href on the two new pages (0 unresolved);
  * `bundle_docs.py --check` shows `llms-full.txt` carries both page bodies in order;
  * the Module 3 immutability guard still pins and verifies the whole receipt tree;
  * paired sabotage arms in throwaway copies - a figure digest, a page numeral, a site region
    and a receipt replaced through `os.replace()` - each refused, each twin still passing.
"""
from __future__ import annotations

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
VEND_REL = "harness/vendor/transfer_synthesis"
FIGMAN = VEND_REL + "/fig_manifest.json"
GUARD_REL = "src/tools/receipt_immutability_guard.py"
PKG_REL = "src/omp_core"
PLOTS_REL = "src/tools/synthesis_plots_gen.py"
DOCS_REL = "src/tools/synthesis_docs_gen.py"
ASSETS_REL = "src/tools/check_docs_assets.py"
BUNDLE_REL = "src/tools/bundle_docs.py"
GATE_REL = "harness/docs_gate.sh"
PLAIN_REL = "docs/plain-english/omp-radio-to-optical-transfer.md"
ENG_REL = "docs/engineering/omp-radio-to-optical-transfer.md"
VERDICT_REL = VEND_REL + "/s4g_verdict.json"
ROOTS = ["harness/vendor"]
EXT = (".csv", ".json")
TOKEN_OK = "IMMUTABILITY-OK"
TOKEN_BAD = "RECEIPT-WRITE-THROUGH"
LEAKS = ("/home/", ".omp", "/tmp/")
RC_OK, RC_BAD = 0, 1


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


def run(cmd, cwd=None):
    p = subprocess.run([str(c) for c in cmd], cwd=str(cwd or SCAFFOLD),
                       capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def authoritative(root):
    found = []
    for base in ROOTS:
        d = root / base
        if not d.is_dir():
            continue
        for dirpath, dirnames, names in os.walk(d):
            dirnames.sort()
            for n in sorted(names):
                if os.path.splitext(n)[1].lower() not in EXT:
                    continue
                rel = Path(dirpath, n).relative_to(root).as_posix()
                if rel == VERDICT_REL:
                    continue          # the gate's own output is not a pinned receipt
                found.append(rel)
    return sorted(found)


def digests(root, rels):
    return {r: sha256_file(root / r) for r in rels}


def replace_atomic(path, text):
    """Mutate a throwaway file through a temp file plus `os.replace()`."""
    tmp = path.with_name(path.name + ".s4g-tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


CLONE = [PLOTS_REL, DOCS_REL, GUARD_REL, "docs/index.html", "docs/llms.txt",
         PLAIN_REL, ENG_REL, VERDICT_REL]


def build_clone(dst, rels):
    dst.mkdir(parents=True, exist_ok=True)
    for rel in CLONE:
        if not (SCAFFOLD / rel).is_file():
            continue          # the gate's own verdict is absent on the very first run
        d = dst / rel
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(SCAFFOLD / rel, d)
    shutil.copytree(SCAFFOLD / PKG_REL, dst / PKG_REL, dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("__pycache__"))
    for rel in rels:
        d = dst / rel
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(SCAFFOLD / rel, d)
    for rel in json.loads(read(SCAFFOLD / FIGMAN))["figures"]:
        rel = "docs/" + rel
        d = dst / rel
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(SCAFFOLD / rel, d)
    return dst


def guard(root, args):
    return run([sys.executable, root / GUARD_REL] + list(args), cwd=root)


def flip_first_hex(text, needle):
    """Change one hex digit inside the first occurrence of `needle`, deterministically."""
    i = text.index(needle)
    j = i + text[i:].index(next(c for c in text[i:] if c in "0123456789abcdef"))
    digit = text[j]
    nxt = "1" if digit != "1" else "2"
    return text[:j] + nxt + text[j + 1:]


# ---------------------------------------------------------------- paired sabotage arms
def _arm_clone(tmp, rels, name):
    return build_clone(tmp / f"{name}-mutant", rels), build_clone(tmp / f"{name}-control", rels)


def arm_figure_digest(tmp, rels):
    """One hex digit off one served figure's pinned digest, replaced through os.replace()."""
    bad, good = _arm_clone(tmp, rels, "fig")
    man = bad / FIGMAN
    original = read(man)
    sha = json.loads(original)["figures"][sorted(json.loads(original)["figures"])[0]]
    replace_atomic(man, original.replace(sha, flip_first_hex(sha, sha)))
    applied = read(man) != original
    rc_mut, out_mut = run([sys.executable, bad / PLOTS_REL, "--check"], cwd=bad)
    rc_ctl, out_ctl = run([sys.executable, good / PLOTS_REL, "--check"], cwd=good)
    return {"arm": "figure_digest", "rc": rc_mut, "control_rc": rc_ctl,
            "token": "manifest pin" if "manifest pin" in out_mut else "NONE"}, applied, \
        [("figure_digest_names_the_figure", "manifest pin" in out_mut, f"rc={rc_mut}"),
         ("figure_digest_paired_control_still_ok", rc_ctl == RC_OK and "match the pin" in out_ctl,
          f"rc={rc_ctl}")]


def arm_doc_parity(tmp, rels):
    """One numeral in the served plain-English page edited in place, the twin untouched."""
    bad, good = _arm_clone(tmp, rels, "doc")
    page = bad / PLAIN_REL
    txt = read(page)
    j = next(i for i, c in enumerate(txt) if c.isdigit())
    digit = txt[j]
    replace_atomic(page, txt[:j] + ("7" if digit != "7" else "8") + txt[j + 1:])
    applied = read(page) != txt
    rc_mut, out_mut = run([sys.executable, bad / DOCS_REL, "--check"], cwd=bad)
    rc_ctl, out_ctl = run([sys.executable, good / DOCS_REL, "--check"], cwd=good)
    return {"arm": "doc_parity", "rc": rc_mut, "control_rc": rc_ctl,
            "token": "DRIFT:" if "DRIFT:" in out_mut else "NONE"}, applied, \
        [("doc_parity_names_the_drifted_track", "DRIFT:" in out_mut and PLAIN_REL in out_mut, f"rc={rc_mut}"),
         ("doc_parity_paired_control_still_ok", rc_ctl == RC_OK and "SYNTH-DOCS-OK" in out_ctl,
          f"rc={rc_ctl}")]


def arm_site_region(tmp, rels):
    """The served index card for both tracks is emptied; the twin keeps it."""
    bad, good = _arm_clone(tmp, rels, "site")
    ix = bad / "docs/index.html"
    txt = read(ix)
    b = "<!-- BEGIN GENERATED: synthesis-card -->"
    e = "<!-- END GENERATED: synthesis-card -->"
    head, _, rest = txt.partition(b)
    _, _, tail = rest.partition(e)
    replace_atomic(ix, head + b + "\n" + e + tail)
    applied = read(ix) != txt
    rc_mut, out_mut = run([sys.executable, bad / DOCS_REL, "--check"], cwd=bad)
    rc_ctl, out_ctl = run([sys.executable, good / DOCS_REL, "--check"], cwd=good)
    return {"arm": "site_region", "rc": rc_mut, "control_rc": rc_ctl,
            "token": "DRIFT:" if "DRIFT:" in out_mut else "NONE"}, applied, \
        [("site_region_refuses_an_emptied_card", rc_mut == RC_BAD, f"rc={rc_mut}"),
         ("site_region_paired_control_still_ok", rc_ctl == RC_OK and "SYNTH-DOCS-OK" in out_ctl,
          f"rc={rc_ctl}")]


def arm_receipt_write_through(tmp, rels):
    """The Module 4 figures pin a receipt; replacing that receipt's bytes in a copy must be
    refused by the Module 3 guard, exactly as an in-place truncation is."""
    bad, good = _arm_clone(tmp, rels, "guard")
    victim = max((SCAFFOLD / r for r in rels), key=lambda p: p.stat().st_size)
    victim = victim.relative_to(SCAFFOLD).as_posix()
    guard(bad, ["--snapshot", str(bad / "s4g_snapshot.json"), "--roots"] + ROOTS)
    guard(good, ["--snapshot", str(good / "s4g_snapshot.json"), "--roots"] + ROOTS)
    before = sha256_file(bad / victim)
    body = read(bad / victim)
    replace_atomic(bad / victim, body[:-1] + ("0" if body[-1:] != "0" else "1"))
    rc_mut, out_mut = guard(bad, ["--verify", str(bad / "s4g_snapshot.json")])
    rc_ctl, out_ctl = guard(good, ["--verify", str(good / "s4g_snapshot.json")])
    damaged = sha256_file(bad / victim) != before
    return {"arm": "receipt_write_through", "rc": rc_mut, "control_rc": rc_ctl,
            "token": TOKEN_BAD if rc_mut == RC_BAD else "NONE"}, damaged, \
        [("write_through_is_a_real_edit", damaged, victim),
         ("write_through_refused", rc_mut == RC_BAD and TOKEN_BAD in out_mut, f"rc={rc_mut}"),
         ("write_through_paired_control_still_ok", rc_ctl == RC_OK and TOKEN_OK in out_ctl,
          f"rc={rc_ctl}")]


ARMS = {"figure_digest": arm_figure_digest,
        "doc_parity": arm_doc_parity,
        "site_region": arm_site_region,
        "receipt_write_through": arm_receipt_write_through}


def run_arm(name, verbose=True):
    rels = authoritative(SCAFFOLD)
    tmp = Path(tempfile.mkdtemp(prefix="s4g-arm-"))
    try:
        rec, applied, subs = ARMS[name](tmp, rels)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    refused = rec["rc"] == RC_BAD and rec["token"] != "NONE"
    ok = applied and refused and rec["control_rc"] == RC_OK
    if verbose:
        print(f"{'MUTANT-REFUSED' if refused else 'MUTANT-ACCEPTED'} arm={name} rc={rec['rc']} "
              f"token={rec['token']}")
        print(f"{'CONTROL-OK' if rec['control_rc'] == RC_OK else 'CONTROL-FAIL'} "
              f"arm={name} rc={rec['control_rc']}")
        for sub, sub_ok, detail in subs:
            print(f"{'SUB-OK' if sub_ok else 'SUB-FAIL'} {sub} {detail}")
    return 0 if ok else RC_BAD


# ---------------------------------------------------------------- positive checks
def page_hygiene(text):
    """Backticks inside alt text and raw <img> tags both break the published page."""
    alt_backticks = sum(m.count("`") for m in re.findall(r"!\[[^\]]*\]", text))
    return alt_backticks, text.count("<img")


def full_gate(quiet):
    checks = []

    def add(name, ok, detail=""):
        checks.append({"check": name, "ok": bool(ok), "detail": str(detail)})

    def tool(name, cmd, token, cwd=None):
        rc, out = run(cmd, cwd=cwd)
        add(name, rc == RC_OK and token in out, f"rc={rc}")
        return rc, out

    rels = authoritative(SCAFFOLD)
    pre = digests(SCAFFOLD, rels)
    fm = json.loads(read(SCAFFOLD / FIGMAN))
    plain, eng = read(SCAFFOLD / PLAIN_REL), read(SCAFFOLD / ENG_REL)

    worst = ""
    for rel, sha in sorted(fm["figures"].items()):
        disk = SCAFFOLD / "docs" / rel
        det = fm["detail"][rel]
        ok = disk.is_file() and sha256_file(disk) == sha == det["sha256"] \
            and disk.stat().st_size == det["size_bytes"]
        worst = worst or ("" if ok else rel)
        add(f"figure_on_disk_matches_pin:{rel}", ok, det["size_bytes"])
    tool("plots_check_passes", [sys.executable, SCAFFOLD / PLOTS_REL, "--check"], "match the pin")
    tool("docs_check_passes", [sys.executable, SCAFFOLD / DOCS_REL, "--check"], "SYNTH-DOCS-OK")
    tool("assets_gate_passes", [sys.executable, SCAFFOLD / ASSETS_REL], "0 unresolved")
    tool("bundle_check_passes", [sys.executable, SCAFFOLD / BUNDLE_REL, "--check"], "current")

    add("dual_track_pages_present", len(plain) > 4000 and len(eng) > 4000)
    embeds = sum(1 for body in (plain, eng) for rel in fm["figures"] if rel in body)
    add("both_figures_embedded_in_both_tracks", embeds == 2 * len(fm["figures"]), f"embeds={embeds}")
    dirt = [page_hygiene(b) for b in (plain, eng)]
    add("alt_text_and_img_hygiene", all(a == 0 and i == 0 for a, i in dirt), str(dirt))
    hrefs = ("plain-english/omp-radio-to-optical-transfer.html",
             "engineering/omp-radio-to-optical-transfer.html")
    site = read(SCAFFOLD / "docs/index.html") + read(SCAFFOLD / "docs/llms.txt")
    add("index_and_llms_wire_both_tracks", all(h in site for h in hrefs),
        sum(h in site for h in hrefs))
    bundle = read(SCAFFOLD / "docs/llms-full.txt")
    add("llms_full_carries_both_bodies", plain in bundle and eng in bundle,
        f"{plain in bundle}/{eng in bundle}")
    gate = read(SCAFFOLD / GATE_REL)
    add("docs_gate_enrolls_module4",
        all(k in gate for k in ('SDOCGEN=src/tools/synthesis_docs_gen.py',
                                'SPLOTGEN=src/tools/synthesis_plots_gen.py',
                                'SGATE=src/tools/gates_synthesis_m4.py',
                                '"$SDOCGEN" --check', '"$SPLOTGEN" --check',
                                '"$SGATE" --quiet',
                                '--mutant-figure-digest-synth', '--mutant-doc-parity-synth')), "")

    snap_dir = Path(tempfile.mkdtemp(prefix="s4g-pin-"))
    snap = snap_dir / "snap.json"
    rc_pin, out_pin = guard(SCAFFOLD, ["--snapshot", str(snap), "--roots"] + ROOTS)
    add("real_tree_pinnable", rc_pin == RC_OK and TOKEN_OK in out_pin, f"rc={rc_pin}")

    arms_run, applied_all = [], True
    tmp = Path(tempfile.mkdtemp(prefix="s4g-"))
    try:
        for name in sorted(ARMS):
            rec, applied, subs = ARMS[name](tmp, rels)
            arms_run.append(rec)
            applied_all = applied_all and applied
            for sub, sub_ok, detail in subs:
                add(sub, sub_ok, detail)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    add("every_mutant_is_a_real_edit", applied_all, f"arms={len(arms_run)}")
    add("every_mutant_is_refused", all(a["rc"] == RC_BAD and a["token"] != "NONE" for a in arms_run),
        json.dumps([[a["arm"], a["rc"]] for a in arms_run]))
    add("every_paired_control_still_passes", all(a["control_rc"] == RC_OK for a in arms_run),
        json.dumps([[a["arm"], a["control_rc"]] for a in arms_run]))

    post = digests(SCAFFOLD, rels)
    rc_ver, out_ver = guard(SCAFFOLD, ["--verify", str(snap)])
    add("authoritative_receipts_untouched",
        pre == post and rc_ver == RC_OK and TOKEN_OK in out_ver,
        f"{len(pre)} digests, guard_rc={rc_ver}, drifted={[r for r in pre if pre[r] != post[r]]}")
    receipts_protected = len(rels)
    manifest = hashlib.sha256("\n".join(f"{r}:{pre[r]}" for r in sorted(pre))
                              .encode("utf-8")).hexdigest()

    failed = [c for c in checks if not c["ok"]]
    verdict = {
        "artifact": "SYNTH-M4-GATE-VERDICT",
        "schema_version": 1,
        "source_artifacts": sorted([FIGMAN, PLAIN_REL, ENG_REL] + list(fm["figures"])),
        "verdict": "SYNTH-M4-PASS" if not failed else "SYNTH-M4-FAIL",
        "rc": 0 if not failed else RC_BAD,
        "checks_run": len(checks),
        "checks_failed": len(failed),
        "failed_checks": [c["check"] for c in failed],
        "receipts_protected": receipts_protected,
        "receipts_digest_manifest": manifest[:12],
        "mutant_token": TOKEN_BAD,
        "mutant_arms": arms_run,
        "figures": {rel: {"sha256": fm["figures"][rel], "size_bytes": fm["detail"][rel]["size_bytes"],
                          "width_px": fm["detail"][rel]["width_px"],
                          "height_px": fm["detail"][rel]["height_px"]}
                    for rel in sorted(fm["figures"])},
        "checks": checks,
    }
    text = json.dumps(verdict, indent=2, sort_keys=True) + "\n"
    leaks = sum(text.count(k) for k in LEAKS)
    verdict["path_leaks"] = leaks
    if leaks:
        verdict["verdict"] = "SYNTH-M4-FAIL"
        verdict["rc"] = RC_BAD
        verdict["checks_failed"] += 1
        checks.append({"check": "no_local_path_leaks", "ok": False, "detail": str(leaks)})
        text = json.dumps(verdict, indent=2, sort_keys=True) + "\n"
    if not quiet:
        for c in checks:
            if not c["ok"]:
                print(f"FAIL {c['check']} {c['detail']}")
        print(f"{verdict['verdict']}: checks_run={verdict['checks_run']} "
              f"failed={verdict['checks_failed']} leaks={leaks} "
              f"receipts={receipts_protected} arms={len(arms_run)}")
    return verdict


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="S4G synthesis Module 4 gate")
    ap.add_argument("--json-out", default=str(SCAFFOLD / VERDICT_REL))
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--arm", choices=sorted(ARMS), help="run one paired sabotage arm and report")
    args = ap.parse_args(argv)
    if args.arm:
        return run_arm(args.arm, verbose=not args.quiet)
    verdict = full_gate(args.quiet)
    out = Path(args.json_out)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".s4g-tmp")
    tmp.write_text(json.dumps(verdict, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, out)
    return verdict["rc"]


if __name__ == "__main__":
    sys.exit(main())
