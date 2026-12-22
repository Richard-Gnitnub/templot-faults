"""Compile the actual inserted Pascal condition in a small, independent fixture."""

import hashlib
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import apply_564g

# Stand-ins for the private unit's prefix and assignment. The two distinct
# sentinel values make it possible to see whether the assignment ran.
PREFIX = b"""program CheckPivot;
var timb_str: char;
    pivot: integer;
begin
  for timb_str := 'A' to 'Z' do begin
    pivot := 17;
"""
SUFFIX = b"""pivot := 43;
    if timb_str = 'E' then begin
      if pivot <> 17 then halt(1);
    end else if pivot <> 43 then halt(2);
  end;
end.
"""


def run_fixture(directory, data):
    (directory / "check.pas").write_bytes(data)
    subprocess.run(["fpc", "-Mdelphi", "check.pas"], cwd=directory,
                   stdout=subprocess.PIPE, check=True, timeout=30)
    return subprocess.run([directory / "check"], cwd=directory, timeout=5).returncode


class GuardTests(unittest.TestCase):
    def test_reject_unknown_source(self):
        with self.assertRaises(ValueError):
            apply_564g.patched(b"unknown")

    def test_guard_and_file_handling(self):
        # Substitute only the fixture digests. Use the production line, column,
        # insertion code, write path and the same compiler family as the lab.
        prefix = PREFIX.replace(b"\n", b"\r\n")
        prefix += b"\r\n" * (31687 - prefix.count(b"\n")) + b" " * 18
        original = prefix + SUFFIX
        expected = prefix + apply_564g.GUARD + SUFFIX
        with tempfile.TemporaryDirectory() as tmp, patch.multiple(
            apply_564g, ORIGINAL=hashlib.sha256(original).hexdigest(),
            CANDIDATE=hashlib.sha256(expected).hexdigest()
        ):
            root = Path(tmp)
            source, output = root / "original.pas", root / "candidate.pas"
            source.write_bytes(original)
            apply_564g.write_candidate(source, output)
            with self.assertRaises(FileExistsError):
                apply_564g.write_candidate(source, source)
            with self.assertRaises(FileExistsError):
                apply_564g.write_candidate(source, output)
            self.assertEqual(source.read_bytes(), original)
            self.assertEqual(output.read_bytes(), expected)
            self.assertEqual(run_fixture(root, original), 1)
            self.assertEqual(run_fixture(root, output.read_bytes()), 0)
            damaged = expected.replace(b"<>'E'", b"<>'R'")
            self.assertNotEqual(run_fixture(root, damaged), 0)
