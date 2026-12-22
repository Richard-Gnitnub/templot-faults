"""Permanent defect and control cases. Expected shifts come from the gauge faces."""

import unittest
from dataclasses import replace

import chairs


class TrackpadTests(unittest.TestCase):
    def setUp(self):
        self.rows = chairs.load_trackpad()

    def move(self, case, side, dx):
        row = self.rows[case, side]
        self.rows[case, side] = replace(row, left=row.left + dx, right=row.right + dx)

    def test_independent_intersections(self):
        self.assertAlmostEqual(chairs.crossing("main", -1), -0.221679325, places=8)
        self.assertAlmostEqual(chairs.crossing("turnout", -1), 0.221679325, places=8)
        self.assertAlmostEqual(chairs.crossing("turnout", 1), -0.221679325, places=8)
        self.assertEqual(chairs.crossing("main", 0), 0)

    def test_retained_fault_and_controls(self):
        chairs.check_trackpad(self.rows)
        for side in ("main", "turnout"):
            self.assertEqual(self.rows["E1", side].chair - self.rows["S1", side].chair, -9)
            self.assertEqual(self.rows["E1", side].error, -self.rows["E2", side].error)

    def test_every_reading_required(self):
        for omitted in self.rows:
            with self.subTest(omitted=omitted), self.assertRaisesRegex(ValueError, "inventory"):
                chairs.check_trackpad({k: v for k, v in self.rows.items() if k != omitted})

    def test_split_chair_damaged(self):
        self.move("S1", "turnout", -4)
        with self.assertRaisesRegex(ValueError, "Control"):
            chairs.check_trackpad(self.rows)

    def test_wrong_physical_sleeper(self):
        self.move("S0", "main", 1)
        with self.assertRaisesRegex(ValueError, "Baseline"):
            chairs.check_trackpad(self.rows)

    def test_replacing_failure_with_workaround_is_rejected(self):
        self.rows["E1", "turnout"] = self.rows["S1", "turnout"]
        with self.assertRaisesRegex(ValueError, "reversal"):
            chairs.check_trackpad(self.rows)

    def test_wrong_twist_rejected_even_if_chair_follows(self):
        self.rows["P1", "turnout"] = self.rows["P0", "turnout"]
        with self.assertRaisesRegex(ValueError, "timber movement"):
            chairs.check_trackpad(self.rows)

    def test_turnout_inner_chair_damaged(self):
        self.move("T1", "inner-diverging", 4)
        with self.assertRaisesRegex(ValueError, "Control"):
            chairs.check_trackpad(self.rows)


class TraceTests(unittest.TestCase):
    def setUp(self):
        self.rows = chairs.load_trackpad()
        self.trace = chairs.load_trace()

    def test_same_pivot_displacement_on_both_rails(self):
        chairs.check_trace(self.trace, self.rows)
        for side in ("main", "turnout"):
            difference = self.trace["E1", side].seat - self.trace["S1", side].seat
            self.assertAlmostEqual(difference, -0.61777983, places=8)

    def test_missing_trace(self):
        del self.trace["S0", "main"]
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            chairs.check_trace(self.trace, self.rows)

    def test_moved_chair_with_unchanged_marks(self):
        key = "E1", "main"
        self.trace[key] = replace(self.trace[key], seat=self.trace[key].seat + 0.01)
        with self.assertRaisesRegex(ValueError, "Mark mismatch"):
            chairs.check_trace(self.trace, self.rows)

    def test_stretched_marks_with_unchanged_midpoint(self):
        key = "E1", "turnout"
        t = self.trace[key]
        self.trace[key] = replace(t, first=t.first - 0.01, opposite=t.opposite + 0.01)
        with self.assertRaisesRegex(ValueError, "Mark span"):
            chairs.check_trace(self.trace, self.rows)

    def test_main_skew_cannot_be_ignored(self):
        key = "S1", "main"
        t = self.trace[key]
        dx = 0.0152777778
        self.trace[key] = replace(t, seat=t.seat + dx, first=t.first + dx, opposite=t.opposite + dx)
        with self.assertRaisesRegex(ValueError, "Unexplained shift"):
            chairs.check_trace(self.trace, self.rows)

    def test_corrupted_screen_reading(self):
        key = "E1", "main"
        r = self.rows[key]
        self.rows[key] = replace(r, left=r.left - 3, right=r.right - 3)
        with self.assertRaisesRegex(ValueError, "Trackpad disagrees"):
            chairs.check_trace(self.trace, self.rows)

    def test_incorrect_split_pivot(self):
        key = "S1", "turnout"
        self.trace[key] = replace(self.trace[key], after=48.09)
        with self.assertRaisesRegex(ValueError, "Split pivot"):
            chairs.check_trace(self.trace, self.rows)
