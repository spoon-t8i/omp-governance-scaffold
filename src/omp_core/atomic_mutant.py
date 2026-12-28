"""atomic_mutant.py - sandbox primitives for gate arms that must damage only themselves.

Two rules, both learned the expensive way:

1. Land bytes through a temp file plus `os.replace()`. An in-place `open(p, "wb")` on a file
   that happens to be hard-linked (or memory-mapped, or being read) damages every OTHER name
   for that inode; a replace gives the target a fresh inode and leaves the old one exactly as
   its remaining links left it.
2. Refuse to drive bytes through an inode an authoritative file still points at.
   `refuse_shared_inode` is the Sprint M1 guard: a mutant arm may damage only a PRIVATE inode,
   so a planted truncation stays at its planted size and a live receipt can never reach 0.

Nothing here knows about repositories or receipts - the caller names the live file it is
protecting - so the same guard works in a throwaway fixture directory.
"""
import os
import shutil
from pathlib import Path

INODE_SHARED_TOKEN = "F1G-INODE-SHARED"
TMP_SUFFIX = ".omp-core-tmp"


class InodeSharedError(RuntimeError):
    """The target shares an inode with a live file: writing it would write that file too."""


def atomic_write(path, data, fsync=True):
    """Write `data` (bytes or str) to `path` via a temp file in the SAME directory + replace().

    Same directory is not cosmetic: `os.replace()` is atomic only within one filesystem, and
    the temp file's inode is new, so no pre-existing link can be written through. Returns the
    number of bytes landed.
    """
    p = Path(path)
    if isinstance(data, str):
        payload = data.encode("utf-8")
    elif isinstance(data, (bytes, bytearray, memoryview)):
        payload = bytes(data)
    else:
        raise TypeError(f"atomic_write takes bytes or str, got {type(data).__name__}")
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + TMP_SUFFIX)
    with open(tmp, "wb") as fh:
        fh.write(payload)
        fh.flush()
        if fsync:
            os.fsync(fh.fileno())
    try:
        os.replace(tmp, p)
    except OSError:
        tmp.unlink(missing_ok=True)
        raise
    return len(payload)


def private_copy(src, dst):
    """Copy `src` to `dst` on a provably private inode (bytes + metadata, never a link)."""
    dst = Path(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return dst


def refuse_shared_inode(path, twin=None, want_nlink=1, label=None):
    """Raise InodeSharedError unless `path` holds exactly `want_nlink` links and is not `twin`.

    `want_nlink` is 1 for a lone private copy and 2 for an alias the arm just linked to its own
    copy; `twin` is the live file the mutant must never write through. Returns the stat result,
    so the caller keeps the information it already paid a syscall for. Messages carry only the
    label the caller supplied, never an absolute path.
    """
    p = Path(path)
    st = os.stat(p)
    name = label if label is not None else p.name
    if st.st_nlink != want_nlink:
        raise InodeSharedError(
            f"{INODE_SHARED_TOKEN} {name}: refusing to write a shared inode "
            f"nlink={st.st_nlink} want={want_nlink}")
    if twin is not None:
        t = os.stat(Path(twin))
        if (st.st_dev, st.st_ino) == (t.st_dev, t.st_ino):
            raise InodeSharedError(
                f"{INODE_SHARED_TOKEN} {name}: refusing to write the live twin's inode")
    return st
