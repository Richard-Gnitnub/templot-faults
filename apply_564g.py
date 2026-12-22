"""Create the tested 564G math unit in a separate directory."""

import argparse
import hashlib
from pathlib import Path

ORIGINAL = "a54088723328532265913e1b07c02cdd5b1121e2d0cb2db1843a6432ef73deae"
CANDIDATE = "88528132b75d6eabd504e9e1f4c37476ce2471af4012805ab76456b20809bad4"
GUARD = (
    b"// Exit sleepers use the same gauge-centred pivot for chairs and timber.\r\n"
    b"                  if timb_str<>'E' then "
)


def patched(source: bytes) -> bytes:
    if hashlib.sha256(source).hexdigest() != ORIGINAL:
        raise ValueError("Expected the original 11 August 2026 564G math_unit.pas")
    # Insert before the pivot assignment, preserving existing encoding and CRLF.
    lines = source.splitlines(keepends=True)
    offset = sum(map(len, lines[:31687])) + 18
    result = source[:offset] + GUARD + source[offset:]
    if hashlib.sha256(result).hexdigest() != CANDIDATE:
        raise ValueError("Output differs from the tested 564G candidate")
    return result


def write_candidate(source: Path, output: Path) -> None:
    data = patched(source.read_bytes())
    with output.open("xb") as stream:
        stream.write(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    write_candidate(args.source, args.output)
    print(CANDIDATE, args.output)
