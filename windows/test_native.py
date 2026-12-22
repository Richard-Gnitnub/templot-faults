"""Replay reduced E16 measurements independently of an online desktop."""

import csv
import io
from pathlib import Path
import tempfile
import unittest

from inputs import fetch, unpack, verify
from measurements import check_trace


def sample(case="joined", build="new"):
    with Path(__file__).with_name("crossover.csv").open(newline="") as stream:
        reader = csv.DictReader(stream)
        rows = [r for r in reader if r["case"] == case and r["build"] == build]
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=reader.fieldnames[2:], delimiter="|",
                            extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()


class NativeChecks(unittest.TestCase):
    def test_both_builds_on_shortened_crossover(self):
        for build in ("old", "new"):
            result = check_trace(sample(build=build), "joined", build)
            self.assertEqual((result["length"], result["rail_crossings"]), (44, 2))

    def test_forced_branch_has_no_physical_seating(self):
        for build in ("old", "new"):
            result = check_trace(sample("stub", build), "stub", build)
            self.assertEqual((result["length"], result["rail_crossings"]), (5.84375, 0))

    def test_missing_trace_or_incomplete_redraw(self):
        for data in ("", sample().rsplit("\n", 2)[0]):
            with self.assertRaises(ValueError):
                check_trace(data, "joined", "new")

    def test_reject_wrong_size_or_unfixed_build(self):
        for data in (sample("stub"), sample(build="old"), sample().replace("33.3250", "36.0750")):
            with self.assertRaises(ValueError):
                check_trace(data, "joined", "new")

    def test_reject_one_bad_chair(self):
        with self.assertRaisesRegex(ValueError, "Unexpected position"):
            check_trace(sample().replace("920.493830", "920.509108"), "joined", "new")

    def test_reject_untrusted_input(self):
        for url in ("", "https://example.invalid/asset", "http://release-assets.githubusercontent.com/"):
            with self.assertRaises(ValueError):
                fetch(url)
        with self.assertRaises(ValueError):
            verify("new.exe", b"damaged")
        with tempfile.TemporaryDirectory() as root:
            out = Path(root) / "inputs"
            with self.assertRaises(ValueError):
                unpack(b"damaged", out)
            self.assertFalse(out.exists())
