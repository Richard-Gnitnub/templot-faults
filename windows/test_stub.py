"""Replay the first matching 564G MCP redraws, including negative controls."""

from pathlib import Path
import unittest

from stub_checks import check_redraws, compare


BEFORE = Path(__file__).with_name("stub_before.psv").read_text()
AFTER = Path(__file__).with_name("stub_after.psv").read_text()


class ReducedChecks(unittest.TestCase):
    def test_unsupported_pair_removed(self):
        before = check_redraws(BEFORE, "stub", "old")
        after = check_redraws(AFTER, "stub", "new")
        compare(before, after)
        self.assertEqual(before["E16"]["rails"], [1, 3])
        self.assertEqual(after["E16"]["rails"], [])
        self.assertEqual(after["E1"]["rails"], [1, 3])

    def test_unchanged_build_rejected(self):
        with self.assertRaisesRegex(ValueError, "Wrong chair count"):
            check_redraws(BEFORE, "stub", "new")

    def test_require_both_renders_and_completion(self):
        for data in ("", AFTER.split("11|outline")[0], AFTER.split("14|complete")[0],
                     AFTER.replace("12|before", "13|before")):
            with self.subTest(size=len(data)), self.assertRaises(ValueError):
                check_redraws(data, "stub", "new")

    def test_orphan_socket_or_missing_web_rejected(self):
        for key, message in [("sockets", "sockets"), ("web_lines", "webs"), ("edges", "Timber")]:
            lines = AFTER.splitlines()
            end = lines[-1].split("|")
            end[lines[0].split("|").index(key)] = "1"
            lines[-1] = "|".join(end)
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, message):
                check_redraws("\n".join(lines), "stub", "new")

    def test_moved_timber_rejected(self):
        before = check_redraws(BEFORE, "stub", "old")
        after = check_redraws(AFTER, "stub", "new")
        after["E16"]["segments"] = after["E16"]["segments"].replace("91597", "91598")
        with self.assertRaisesRegex(ValueError, "segments"):
            compare(before, after)

    def test_wrong_case_or_wrong_neighbour_rail_rejected(self):
        with self.assertRaisesRegex(ValueError, "Wrong size path"):
            check_redraws(BEFORE, "straight", "old")
        lines = AFTER.splitlines()
        seat = lines[4].split("|")
        seat[lines[0].split("|").index("rail")] = "3"
        lines[4] = "|".join(seat)
        with self.assertRaisesRegex(ValueError, "Wrong rail"):
            check_redraws("\n".join(lines), "stub", "new")
