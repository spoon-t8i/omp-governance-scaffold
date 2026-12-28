"""omp_core - the proven, domain-invariant governance primitives, importable.

Every scientific audit gate in this repository re-implemented the same four things, slightly
differently and slightly wrongly each time: how to hash a large file without slurping it, how to
pin authoritative bytes so a mutant cannot quietly rewrite them, how to keep a mutant's writes on
a private inode, and how to emit a verdict a later run can prove byte-identical. This package is
those four, extracted from the tools that closed the Module 5 write-through defect.

Standard library only, no configuration, no ambient state: every function takes the tree it
operates on as an argument, so a gate running in a throwaway directory is graded exactly like one
running in the repository.

Modules
    immutability    pin authoritative receipts, then refuse any drift
                    (IMMUTABILITY-OK / RECEIPT-WRITE-THROUGH / SNAPSHOT-UNSAFE)
    atomic_mutant   atomic temp-file + os.replace() writer, private-copy, and the
                    shared-inode refusal (F1G-INODE-SHARED)
    pinning         streamed chunked SHA-256, pre/post input-immutability context, and the
                    machine-local path-leak scanner
    gate_io         deterministic JSON verdicts: external --json-out resolution and a
                    byte-identical --check
"""
from .atomic_mutant import (INODE_SHARED_TOKEN, TMP_SUFFIX, InodeSharedError, atomic_write,
                            private_copy, refuse_shared_inode)
from .gate_io import (CHECK_DRIFT_TOKEN, CHECK_OK_TOKEN, PROTECTED_SUBTREES, SELF_MUTATION_TOKEN,
                      SelfMutationError, add_json_out, check_verdict, relative_to_root,
                      render_verdict, resolve_json_out, verdict_document, write_verdict)
from .immutability import (ARTIFACT, EMPTY_TOKEN, EXT, FAIL_TOKEN, OK_TOKEN, RC_OK,
                           RC_USAGE, RC_WRITE_THROUGH, SCHEMA, UNSAFE_TOKEN, authoritative,
                           build_document, classify, rel_of, safe_rel, snapshot, verify)
from .pinning import (CHUNK, DRIFT_TOKEN, LEAK_TOKENS, PinDriftError, count_path_leaks,
                      find_path_leaks, inputs_immutable, pin_diff, pin_inputs, sha256_file)

VERSION = "1.0.0"

__all__ = [
    "ARTIFACT", "CHUNK", "CHECK_DRIFT_TOKEN", "CHECK_OK_TOKEN", "DRIFT_TOKEN",
    "EMPTY_TOKEN", "EXT", "FAIL_TOKEN", "INODE_SHARED_TOKEN", "LEAK_TOKENS", "OK_TOKEN", "PROTECTED_SUBTREES",
    "RC_OK", "RC_USAGE", "RC_WRITE_THROUGH", "SCHEMA", "SELF_MUTATION_TOKEN", "TMP_SUFFIX",
    "UNSAFE_TOKEN", "VERSION", "InodeSharedError", "PinDriftError", "SelfMutationError",
    "add_json_out", "atomic_write", "authoritative", "build_document", "check_verdict",
    "classify", "count_path_leaks", "find_path_leaks", "inputs_immutable", "pin_diff",
    "pin_inputs", "private_copy", "refuse_shared_inode", "rel_of", "relative_to_root",
    "render_verdict", "resolve_json_out", "safe_rel", "sha256_file", "snapshot",
    "verdict_document", "verify", "write_verdict",
]
