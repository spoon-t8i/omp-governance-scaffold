#!/usr/bin/env python3
# spine-gate: --gate
"""sieve_scope_harness.py - the gate for spine_check.py's sieve-scope block.

Why: that block exists because of the 2026-11-05 /tmp incident - a session mid-project
resolved its sieve scope from cwd, found no repo there, and the compaction boundary shipped
a block with no dirty set and no project facts. The block itself had the same class of bug:
it looked for the sieve only beside spine_check.py, and this repo keeps its gates in
src/gates/ and documents its sieve as a before_compact hook in src/hooks/ (README,
docs/compaction-sieve.md), so the file it needed sat one directory over while the run
printed "no sieve at <gates dir>" - the boundary's source was missing from the spine for
the whole port, reported as one advisory line nobody's gate read. Fixing the lookup exposed
the second half: the ported sieve derived its spine home from its own file location
(`__file__.parent.parent` = <repo>/src), so active_projects() found no STATE.md there,
--active-project printed NO_ACTIVE_PROJECT, and the resolver chain could not answer at all.
Both are location guesses that were only true in the upstream one-directory tools/ layout.

Portable by construction: every fixture lives under tempfile.mkdtemp(), HOME and SPINE_DIR
are pointed at fixtures per call, the live ~/.omp/agent spine is never opened, and the
audit log is redirected through SIEVE_REPO_LOG.

Arms: --gate (rc=0) runs the fixture checks; each check has the shape that failed before
the fix, so deleting either fix turns this gate red.
Exit contract: the last line always carries "checks: N".
"""
import argparse
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parent.parent
GATE = REPO / "src" / "gates" / "spine_check.py"
SIEVE = REPO / "src" / "hooks" / "pre_compact_sieve.py"
RESULTS = []


def check(name, cond, detail):
    RESULTS.append((name, bool(cond), detail))


def fixture_tree(root, *, homes=("hooks",), state=True, git=True):
    """A deployed spine: gates/ holding spine_check.py, one or more tool homes holding a
    copy of the real sieve, and an agent dir holding STATE.md whose Active row names a
    project path. `git=True` makes the cwd a worktree so --resolve-repo answers."""
    (root / "src" / "gates").mkdir(parents=True, exist_ok=True)
    shutil.copy2(GATE, root / "src" / "gates" / "spine_check.py")
    for home in homes:
        d = root / "src" / home
        d.mkdir(parents=True, exist_ok=True)
        shutil.copy2(SIEVE, d / "pre_compact_sieve.py")
    agent = root / "home" / ".omp" / "agent"
    agent.mkdir(parents=True, exist_ok=True)
    proj = root / "home" / "Projects" / "demo"
    proj.mkdir(parents=True, exist_ok=True)
    body = ("# STATE\n## Active\n- [ ] demo Projects/demo/ @deadbee harness 1/1\n"
            if state else "# STATE\n## Active\n- [ ] demo @deadbee harness 1/1\n")
    (agent / "STATE.md").write_text(body, encoding="utf-8")
    if git:
        subprocess.run(["git", "init", "-q", "-b", "main", str(root)],
                       capture_output=True, check=True)
    return agent, proj


def fixture_env(root):
    env = dict(os.environ)
    env["HOME"] = str(root / "home")
    env["SIEVE_REPO_LOG"] = str(root / "sieve-repo.log")
    env.pop("SIEVE_REPO_PIN_PATH", None)
    env.pop("SPINE_DIR", None)
    return env


def run_cli(script, flag, env, cwd):
    return subprocess.run([sys.executable, str(script), flag], capture_output=True,
                          text=True, env=env, cwd=str(cwd), timeout=60)


def main():
    ap = argparse.ArgumentParser(description="sieve-scope gate (spine_check.py sieve block)")
    ap.add_argument("--gate", action="store_true", help="run the fixture checks (default)")
    ap.parse_args()

    sys.path.insert(0, str(GATE.parent))
    import spine_check  # noqa: E402  the module whose lookup is under test

    base = pathlib.Path(tempfile.mkdtemp(prefix="sieve-scope-"))
    try:
        # --- the lookup itself -------------------------------------------------------
        up = base / "upstream"
        fixture_tree(up, homes=("tools",))          # upstream: one tools/ dir, siblings
        spine_check.TOOL_HOME = up / "src" / "gates"
        got = spine_check._sieve_source()
        check("U1 sibling tools/ home resolves", got == up / "src" / "tools" / "pre_compact_sieve.py",
              f"got={got}")

        split = base / "split"
        fixture_tree(split, homes=("hooks",))       # this repo: gates/ and hooks/ split
        spine_check.TOOL_HOME = split / "src" / "gates"
        got = spine_check._sieve_source()
        check("U2 hooks/ home resolves (the port layout)",
              got == split / "src" / "hooks" / "pre_compact_sieve.py", f"got={got}")

        empty = base / "empty"
        fixture_tree(empty, homes=())               # genuinely missing source
        spine_check.TOOL_HOME = empty / "src" / "gates"
        check("U3 absent everywhere returns None", spine_check._sieve_source() is None,
              f"got={spine_check._sieve_source()}")
        notes, problems = spine_check.check_sieve_scope()
        check("U4 missing-source text names every home searched",
              len(problems) == 1 and all(str(empty / "src" / s) in problems[0]
                                         for s in ("gates", "tools", "hooks")),
              (problems or notes)[0][:170])

        spine_check.TOOL_HOME = REPO / "src" / "gates"
        got = spine_check._sieve_source()
        check("U5 this repo's documented sieve home is found", got == SIEVE, f"got={got}")

        # --- the ported sieve's spine home ------------------------------------------
        agent, proj = fixture_tree(base / "cli", homes=("hooks",))
        env = fixture_env(base / "cli")
        sieve = base / "cli" / "src" / "hooks" / "pre_compact_sieve.py"
        proc = run_cli(sieve, "--active-project", env, base / "cli")
        check("C1 Active row scopes through the ported sieve",
              proc.returncode == 0 and proc.stdout.strip() == f"demo\t{proj}",
              f"rc={proc.returncode} out={proc.stdout.strip()[:80]!r} err={proc.stderr.strip()[:60]!r}")

        nostate, _ = fixture_tree(base / "nostate", homes=("hooks",), state=False)
        env2 = fixture_env(base / "nostate")
        proc = run_cli(base / "nostate" / "src" / "hooks" / "pre_compact_sieve.py",
                       "--active-project", env2, base / "nostate")
        check("C2 a spine with no Active path still fails (no free PASS)",
              proc.returncode == 1 and "NO_ACTIVE_PROJECT" in proc.stderr,
              f"rc={proc.returncode} err={proc.stderr.strip()[:80]!r}")

        # SPINE_DIR supplies the rows (this tree's own STATE.md names no path, so C2's
        # rc=1 is the same call without it); HOME still resolves a relative Active token,
        # which is why the answer names the nostate tree and not `agent`'s project.
        env3 = fixture_env(base / "nostate")
        env3["SPINE_DIR"] = str(agent)
        proc = run_cli(base / "nostate" / "src" / "hooks" / "pre_compact_sieve.py",
                       "--active-project", env3, base / "nostate")
        check("C3 SPINE_DIR supplies the rows HOME's own STATE cannot",
              proc.returncode == 0
              and proc.stdout.strip() == f"demo\t{base / 'nostate' / 'home' / 'Projects' / 'demo'}",
              f"rc={proc.returncode} out={proc.stdout.strip()[:90]!r}")

        # --- the block, end to end, against fixture state ----------------------------
        e2e, _ = fixture_tree(base / "e2e", homes=("hooks",))
        spine_check.TOOL_HOME = base / "e2e" / "src" / "gates"
        saved = dict(os.environ)
        os.environ.update(fixture_env(base / "e2e"))
        cwd0 = pathlib.Path.cwd()
        try:
            os.chdir(base / "e2e")
            notes, problems = spine_check.check_sieve_scope()
            joined = "\n".join(notes)
            check("E1 fixture scope reports zero violations", not problems,
                  "; ".join(problems)[:170] or "clean")
            check("E2 the resolved sieve home is printed, not assumed",
                  str(base / "e2e" / "src" / "hooks" / "pre_compact_sieve.py") in joined,
                  joined.replace("\n", " | ")[:170])
            check("E3 the Active chain and the audit log both answer",
                  "STATE Active repos: 1 first=demo" in joined and "audit:" in joined,
                  joined.replace("\n", " | ")[:170])
        finally:
            os.chdir(cwd0)
            os.environ.clear()
            os.environ.update(saved)
    finally:
        shutil.rmtree(base, ignore_errors=True)

    bad = [r for r in RESULTS if not r[1]]
    for name, ok, detail in RESULTS:
        print(f"  {name:<48} {'PASS' if ok else 'FAIL':<5} {detail}")
    print(f"{'PASS' if not bad else 'FAIL'} {len(RESULTS) - len(bad)}/{len(RESULTS)} "
          f"sieve-scope checks (spine_check sieve block on fixture tool homes)")
    print(f"checks: {len(RESULTS)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
