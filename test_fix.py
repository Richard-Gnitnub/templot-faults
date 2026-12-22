"""Check both 564G builds against track geometry and the saved split control."""

import csv
import itertools
import json
import math
import unittest
from pathlib import Path


ROOT = Path(__file__).parent
HALF_GAUGE = 12.7
RADIUS = 3630.0
E16_STATION = 920.7307874525
E16_OLD_PIVOT = 48.0925827789
# Label, hand, curved. Positive hand is left. All lengths are model mm.
CASES = {
    "SL": ("E16", 1, False),
    "SR": ("E16", -1, False),
    "CL": ("E16", 1, True),
    "CR": ("E16", -1, True),
    "Far": ("E22", 1, False),
}
PHASES = {"zero": 0, "cw": -1, "back": 0, "acw": 1, "reset": 0}
SIDES = {"main": -HALF_GAUGE, "turnout": HALF_GAUGE}


def read_rows(name):
    with (ROOT / name).open(newline="", encoding="ascii") as stream:
        return list(csv.DictReader(stream))


def crossing(d, k, radius):
    """Timber intersection in the local tangent/normal frame, before skew."""
    c = math.cos(k)
    if radius:
        # Solve |lambda*u - (0,R)| = |R-d|. Take the near root.
        term = 2 * radius * d - d * d
        b = radius * c
        distance = term / (b + math.copysign(math.sqrt(b * b - term), b))
    else:
        distance = d / c
    return -distance * math.sin(k), distance * c


class PositionTests(unittest.TestCase):
    def setUp(self):
        self.rows = read_rows("positions.csv")

    def check_positions(self, rows):
        keys = [(r["build"], r["case"], r["phase"]) for r in rows]
        self.assertCountEqual(keys, itertools.product(("old", "new"), CASES, PHASES))
        for row, key in zip(rows, keys, strict=True):
            build, case, phase = key
            label, hand, curved = CASES[case]
            station = E16_STATION if label == "E16" else 1001.8557874525
            old_pivot = E16_OLD_PIVOT if label == "E16" else 54.8529994456
            pivot = old_pivot if build == "old" else HALF_GAUGE
            k = hand * math.radians(PHASES[phase])
            heading = station / RADIUS if curved else 0
            self.assertEqual(row["label"], label)
            self.assertEqual(int(row["hand"]), hand)
            self.assertEqual(int(row["deg"]), PHASES[phase])
            self.assertAlmostEqual(float(row["heading_rad"]), hand * heading, delta=1e-11)
            self.assertAlmostEqual(float(row["station_mm"]), station, delta=1e-8)
            self.assertAlmostEqual(float(row["pivot_mm"]), pivot, delta=1e-8)

            # Project pad coordinates onto the rail tangent at the zero-twist station.
            c, s = math.cos(heading), math.sin(heading)
            x0 = RADIUS * s if curved else station
            y0 = 45.7 + RADIUS * (1 - c)
            for side, d in SIDES.items():
                x = float(row[side + "_x"]) - x0
                y = float(row[side + "_y"]) - y0
                along = x * c + y * s
                normal = hand * (y * c - x * s)
                skew = (5.5 / 12) * k * 6 / math.pi if side == "main" else 0
                tangent = (pivot - HALF_GAUGE - d) * math.tan(k)
                self.assertAlmostEqual(along, tangent + skew, delta=1e-8, msg=(key, side))
                self.assertAlmostEqual(normal, d, delta=1e-8, msg=(key, side))
                if build == "new":
                    tx, ty = crossing(d, k, hand * RADIUS if curved else 0)
                    self.assertAlmostEqual(along - skew, tx, delta=1.3e-7, msg=(key, side))
                    self.assertAlmostEqual(normal, ty, delta=8e-6, msg=(key, side))

    def test_both_hands_curves_far_sleeper_and_reset(self):
        self.check_positions(self.rows)

    def test_matches_existing_split_control(self):
        split = {r["side"]: float(r["seat_x_mm"]) for r in read_rows("trace.csv")
                 if r["case"] == "S1"}
        self.assertEqual(set(split), set(SIDES))
        row = next(r for r in self.rows if (r["build"], r["case"], r["phase"])
                   == ("new", "SL", "cw"))
        for side in SIDES:
            self.assertAlmostEqual(float(row[side + "_x"]), split[side], delta=1e-8)

    def test_missing_or_duplicated_step_rejected(self):
        for rows in (self.rows[:-1], self.rows + self.rows[:1]):
            with self.assertRaises(AssertionError):
                self.check_positions(rows)

    def test_unfixed_hand_rejected(self):
        for r in self.rows:
            if r["build"] == "new" and r["case"] == "CR":
                old = next(o for o in self.rows if o["build"] == "old"
                           and o["case"] == "CR" and o["phase"] == r["phase"])
                r["main_x"] = old["main_x"]
        with self.assertRaises(AssertionError):
            self.check_positions(self.rows)

    def test_lost_skew_rejected(self):
        row = next(r for r in self.rows if (r["build"], r["case"], r["phase"])
                   == ("new", "SL", "cw"))
        row["main_x"] = str(E16_STATION - HALF_GAUGE * math.tan(math.radians(1)))
        with self.assertRaises(AssertionError):
            self.check_positions(self.rows)


class OutputTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "outputs.json").read_text(encoding="ascii"))
        self.reference = {(r["case"], r["side"]): float(r["seat_x_mm"])
                          for r in read_rows("trace.csv")}

    def test_trackpad_direct_builds(self):
        shots = self.data["trackpad"]
        controls = self.data["controls"]
        self.assertEqual(set(controls), {"E0", "E1", "F0", "DR0", "Ezero", "S0", "S1",
                                         "P0", "P1", "T0hide", "T1-clear"})
        for label in ("F0", "DR0"):
            self.assertEqual(controls[label], controls["E0"])
        for digest in controls.values():
            self.assertRegex(digest, r"^[0-9a-f]{64}$")
        self.assertEqual(set(shots), {"F0", "F1", "DR2", "DRzero"})
        readings = read_rows("trackpad.csv")
        for label, original in (("F0", "E0"), ("F1", "S1"), ("DRzero", "Ezero")):
            expected = [[int(r[k]) for k in ("chair_left_px", "timber_x_px", "chair_right_px")]
                        for r in readings if r["case"] == original]
            self.assertEqual(len(expected), 2)
            self.assertEqual(shots[label], expected)
        for shot in shots.values():
            for left, centre, right in shot:
                self.assertLess(left, centre)
                self.assertLess(centre, right)
                self.assertAlmostEqual((left + right) / 2, centre, delta=1.5)
        self.assertEqual(shots["DR2"], shots["F1"][::-1])

    def test_saved_and_legacy_box(self):
        for version, control in (("old", "E1"), ("new", "S1")):
            expected = [self.reference[control, "main"], 33.0,
                        self.reference[control, "turnout"], 58.4]
            actual = self.data["output"][version]["reopened_xy"]
            for a, b in zip(actual, expected, strict=True):
                self.assertAlmostEqual(a, b, delta=1e-8)
        self.assertEqual(self.data["legacy_xy"], self.data["output"]["new"]["reopened_xy"])

    def check_exports(self, data):
        for version, control in (("old", "E1"), ("new", "S1")):
            out = data["output"][version]
            self.assertEqual(out["socket_count"], 202)
            self.assertEqual(out["seats"], 227)
            for key, tolerance in (("socket_x", .005), ("dxf_x", .00005), ("stl_x", .0005)):
                for side, value in zip(SIDES, out[key], strict=True):
                    self.assertAlmostEqual(value, self.reference[control, side], delta=tolerance)
        self.assertEqual(data["unchanged_dxf"], 225)
        self.assertEqual(data["unchanged_stl"], 225)
        self.assertEqual(data["unchanged_walls"], 664)
        before = data["output"]["old"]["web_overlap"]
        after = data["output"]["new"]["web_overlap"]
        self.assertEqual(len(after), 4)
        self.assertEqual(sum(v < 0 for v in before), 2)
        shift = (E16_OLD_PIVOT - HALF_GAUGE) * math.sin(math.radians(1))
        for a, b, sign in zip(before, after, (1, 1, -1, -1), strict=True):
            self.assertGreater(b, 0)
            self.assertAlmostEqual(b - a, sign * shift, delta=.011)

    def test_native_exports(self):
        self.check_exports(self.data)

    def test_stale_socket_rejected(self):
        out = self.data["output"]
        out["new"]["socket_x"][1] = out["old"]["socket_x"][1]
        with self.assertRaises(AssertionError):
            self.check_exports(self.data)

    def test_curved_right_box_and_exports(self):
        angle = E16_STATION / RADIUS
        tangent = complex(math.cos(angle), math.sin(angle))
        for build in ("old", "new"):
            out = self.data["curved_right"][build]
            row = next(r for r in read_rows("positions.csv") if
                       (r["build"], r["case"], r["phase"]) == (build, "CR", "cw"))
            for side in SIDES:
                seat = complex(float(row[side + "_x"]), float(row[side + "_y"]))
                for field, resolution in (("reopened_xy", 1e-8), ("dxf_xy", .00005),
                                          ("stl_xy", .0005)):
                    x, y = out[side][field]
                    self.assertAlmostEqual(x, seat.real, delta=resolution)
                    self.assertAlmostEqual(y, seat.imag, delta=resolution)
                # Sockets are asymmetric about the gauge face. Compare along
                # the rail and account for the two-inch transverse offset.
                x, y = out[side]["socket_xy"]
                offset = (complex(x, y) - seat) / tangent
                self.assertAlmostEqual(offset.real, 0, delta=.0071)
                nominal = (1 if side == "main" else -1) * 2 * 5.5 / 12
                self.assertAlmostEqual(offset.imag, nominal, delta=.0071)
