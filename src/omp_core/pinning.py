"""pinning.py - streamed digests, input pinning, machine-local path scanning.

A 2.5 MB vendored receipt is not the worst case: the Module 5 one reached 2,584,179 bytes and a
real audit snapshot runs to tens of megabytes, so nothing here reads a whole file into memory.
Every digest is streamed in 1 MiB blocks - the result is identical to `sha256sum`, because
hashlib's streaming API is the same primitive, only never handed the file at once.

`inputs_immutable` is the guard at the other end of a tool call: the files a tool was handed
must still be there, byte-identical on the same inode, when it returns. A gate that grades a
mutant by mutating its own inputs proves nothing about the code under test.

`find_path_leaks` exists because a verdict artifact travels: it gets committed, pasted into
reports, opened on a machine the operator never logged into. One home-directory path in it and
the artifact carries the operator's filesystem with it.
"""
import hashlib
from contextlib import contextmanager
from pathlib import Path

CHUNK = 1 << 20                      # 1 MiB: ~40 reads for a 40 MiB file, constant memory
LEAK_TOKENS = ("/home/", ".omp", "/tmp/")
DRIFT_TOKEN = "PIN-DRIFT"


class PinDriftError(RuntimeError):
    """An input changed, or vanished, while a tool was supposed to be reading it."""


def sha256_file(path, chunk=CHUNK):
    """Streamed SHA-256 of a file as hex; constant memory at any file size."""
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(chunk), b""):
            h.update(block)
    return h.hexdigest()


def pin_inputs(paths):
    """Fingerprint every input as {tree path: size, digest, dev/ino, nlink}, in argument order.

    Identity is pinned with the bytes because a same-size, same-digest swap onto a different
    inode is a different file for a mutant sandbox: it is the file another name no longer
    points at. An unreadable input pins as `absent` rather than raising, so the comparison at
    the end of the block is what fails, with the path in the message.
    """
    pinned = {}
    for p in (Path(x) for x in paths):
        try:
            st = p.stat()
        except OSError:
            pinned[p.as_posix()] = {"absent": True}
            continue
        pinned[p.as_posix()] = {"bytes": st.st_size, "sha256": sha256_file(p),
                                "dev": st.st_dev, "ino": st.st_ino, "nlink": st.st_nlink}
    return pinned


def pin_diff(before, after):
    """["<path> <what changed>"] for every pin that no longer holds; empty when nothing moved."""
    drift = []
    for name, was in before.items():
        now = after.get(name)
        if now is None or now.get("absent"):
            if not was.get("absent"):
                drift.append(f"{name} MISSING (was {was.get('bytes')} bytes)")
            continue
        if was.get("absent"):
            drift.append(f"{name} APPEARED ({now.get('bytes')} bytes)")
        elif (now["dev"], now["ino"]) != (was["dev"], was["ino"]):
            drift.append(f"{name} INODE-SWAPPED {was['bytes']} -> {now['bytes']} bytes")
        elif now["sha256"] != was["sha256"]:
            drift.append(f"{name} MODIFIED {was['bytes']} -> {now['bytes']} bytes")
    return drift


@contextmanager
def inputs_immutable(paths):
    """Hold `paths` fixed across the block; raise PinDriftError naming each offender on exit.

    An exception inside the block skips the comparison on purpose: the block already failed,
    and a second error would bury the first.
    """
    before = pin_inputs(paths)
    yield before
    drift = pin_diff(before, pin_inputs(paths))
    if drift:
        raise PinDriftError(f"{DRIFT_TOKEN} " + "; ".join(drift))


def find_path_leaks(text, tokens=LEAK_TOKENS):
    """[(marker, count)] for every machine-local marker present in `text`."""
    return [(t, text.count(t)) for t in tokens if t in text]


def count_path_leaks(text, tokens=LEAK_TOKENS):
    """Total machine-local marker occurrences; 0 is the only publishable number."""
    return sum(n for _, n in find_path_leaks(text, tokens))
