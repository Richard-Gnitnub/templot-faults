"""Exempt only ordinary documentation files in the complete base-to-head diff."""

import re
import subprocess
import sys


def git(*args):
    return subprocess.check_output(["git", *args])


def documentation(path):
    return path in {
        b"README.md", b"FIX.md", b"REDUCED.md",
        b"enhancements/sketchboard/file-register.csv",
    } or re.fullmatch(
        rb"(docs|enhancements)/([A-Za-z0-9_-]+/)*[A-Za-z0-9_-][A-Za-z0-9_.-]*\.md", path
    ) is not None


def docs_only(base):
    if not re.fullmatch(r"[0-9a-f]{40}", base):
        return False
    try:
        git("merge-base", "--is-ancestor", base, "HEAD")
        # Report renames as delete/add, so a move cannot hide the old path.
        raw = git("diff", "--raw", "-z", "--no-renames", "--no-ext-diff",
                  "--ignore-submodules=none", base, "HEAD", "--")
    except subprocess.CalledProcessError:
        return False

    if not raw or not raw.endswith(b"\0"):
        return False
    fields = raw[:-1].split(b"\0")
    if len(fields) % 2:
        return False
    for record, path in zip(fields[::2], fields[1::2]):
        meta = record.split()
        if len(meta) != 5 or (meta[0], meta[1], meta[4]) not in {
            (b":000000", b"100644", b"A"),
            (b":100644", b"100644", b"M"),
            (b":100644", b"000000", b"D"),
        } or not documentation(path):
            return False
    return True


if __name__ == "__main__":
    print("docs_only=" + str(docs_only(sys.argv[1])).lower())
