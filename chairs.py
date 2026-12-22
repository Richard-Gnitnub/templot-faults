"""Recheck recorded 564G rail crossings. A known failure must remain detectable."""

import csv
from dataclasses import dataclass
from math import isclose, radians, tan
from pathlib import Path

ROOT = Path(__file__).resolve().parent
GAUGE_MM = 25.4
GAUGE_PX = 574 - 206
PIXEL_LIMIT = 1.5  # Display sampling only. No engineering tolerance is implied.
CASES = {
    "E0": ("E16", 0),
    "E1": ("E16", -1),
    "E2": ("E16", 1),
    "Ezero": ("E16", 0),
    "S0": ("A16", 0),
    "S1": ("A16", -1),
    "P0": ("A14", 0),
    "P1": ("A14", -1),
    "T0": ("T7", 2.27),
    "T1": ("T7", 1.27),
}
STRAIGHT = {"main": 574, "turnout": 206}
TURNOUT = {"main": 605, "turnout": 227, "inner-straight": 357, "inner-diverging": 478}


@dataclass(frozen=True)
class Reading:
    timber: float
    left: int
    right: int

    @property
    def chair(self):
        return (self.left + self.right) / 2

    @property
    def error(self):
        return self.chair - self.timber


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load_trackpad(path=ROOT / "trackpad.csv"):
    rows = {}
    with path.open(newline="", encoding="utf-8") as source:
        for row in csv.DictReader(source):
            case, side = row["case"], row["side"]
            key = case, side
            require(key not in rows and case in CASES, f"Unexpected or duplicate {key}")
            require((row["label"], float(row["degrees"])) == CASES[case], f"Wrong setup {key}")
            faces = TURNOUT if case.startswith("T") else STRAIGHT
            require(faces.get(side) == int(row["y_px"]), f"Wrong face {key}")
            reading = Reading(
                float(row["timber_x_px"]), int(row["chair_left_px"]), int(row["chair_right_px"])
            )
            width = reading.right - reading.left
            require(
                0 <= reading.left < reading.right < 1280 and 0 <= reading.timber < 1280,
                f"Outside trackpad {key}",
            )
            require(
                width in ((29, 30) if case.startswith("T") else (42, 43)), f"Scale changed {key}"
            )
            rows[key] = reading
    return rows


def crossing(side, degrees):
    """Longitudinal shift in mm for a square sleeper on two straight rails."""
    y = {"main": 0, "turnout": GAUGE_MM}[side]
    return (GAUGE_MM / 2 - y) * tan(radians(degrees))


def check_trackpad(rows):
    expected = {
        (case, side) for case in CASES for side in (TURNOUT if case.startswith("T") else STRAIGHT)
    }
    require(rows.keys() == expected, f"Case inventory mismatch {expected ^ rows.keys()}")
    for side in STRAIGHT:
        zero = rows["E0", side]
        require(zero == rows["S0", side] == rows["Ezero", side], f"Baseline mismatch {side}")
        require(rows["E1", side].timber == rows["S1", side].timber, f"Split moved timber {side}")
    for (case, side), reading in rows.items():
        key = case, side
        if case.startswith("T"):
            require(abs(reading.error) <= PIXEL_LIMIT, f"Control failed {key}")
            continue
        base = rows[case[0] + "0", side]
        predicted = crossing(side, CASES[case][1]) * GAUGE_PX / GAUGE_MM
        require(
            abs(reading.timber - base.timber - predicted) <= PIXEL_LIMIT,
            f"Unexpected timber movement {key}",
        )
        if case in ("E1", "E2"):
            direction = CASES[case][1]
            require(
                direction * (reading.chair - base.chair) > PIXEL_LIMIT,
                f"Chair reversal or overshoot missing {key}",
            )
            require(direction * reading.error > PIXEL_LIMIT, f"Known failure missing {key}")
        else:
            require(abs(reading.error) <= PIXEL_LIMIT, f"Control failed {key}")


@dataclass(frozen=True)
class Trace:
    outline: float
    before: float
    after: float
    seat: float
    first: float
    opposite: float


def load_trace(path=ROOT / "trace.csv"):
    rows = {}
    with path.open(newline="", encoding="utf-8") as source:
        for row in csv.DictReader(source):
            key = row["case"], row["side"]
            require(key not in rows, f"Duplicate trace {key}")
            rows[key] = Trace(
                *(
                    float(row[name])
                    for name in (
                        "outline_mm",
                        "before_mm",
                        "after_mm",
                        "seat_x_mm",
                        "first_x_mm",
                        "opposite_x_mm",
                    )
                )
            )
    return rows


def close(a, b):
    # Decimal trace rounding only, unrelated to allowable chair placement error.
    return isclose(a, b, rel_tol=0, abs_tol=1e-8)


def check_trace(trace, rows):
    expected = {(case, side) for case in ("E0", "E1", "S0", "S1") for side in STRAIGHT}
    require(trace.keys() == expected, "Incomplete or unexpected trace")
    for key, t in trace.items():
        case, side = key
        require(
            close(t.outline, GAUGE_MM / 2) and close(t.before, t.outline), f"Pivot before {key}"
        )
        require(close((t.first + t.opposite) / 2, t.seat), f"Mark mismatch {key}")
        span = (8 * 5.5 / 12) * (-1 if case.startswith("S") else 1)
        require(close(t.opposite - t.first, span), f"Mark span {key}")
        if case.startswith("S"):
            require(close(t.after, t.before), f"Split pivot {key}")
        else:
            require(
                t.after > GAUGE_MM and close(t.after, trace["E0", "main"].after),
                f"Attached pivot {key}",
            )
        zero = trace[case[0] + "0", side]
        require(close(zero.seat, 920.7307874525), f"Different station {key}")
        angle = CASES[case][1]
        extra = (t.after - t.before) * tan(radians(angle))
        # 564G adds one full-size inch per 30 degrees on rail 1.
        skew = (5.5 / 12) * angle / 30 if side == "main" else 0
        shift = t.seat - zero.seat
        require(close(shift, crossing(side, angle) + skew + extra), f"Unexplained shift {key}")
        screen_shift = rows[key].chair - rows[case[0] + "0", side].chair
        require(
            abs(screen_shift - shift * GAUGE_PX / GAUGE_MM) <= PIXEL_LIMIT,
            f"Trackpad disagrees with trace {key}",
        )


def report(rows, trace):
    print("### 564G trackpad observations")
    print("Positive x points right. A FAIL here records an observed seating fault.\n")
    print("| Case | Side | Timber x (px) | Chair x (px) | Error (px) | Seating |")
    print("|---|---|---:|---:|---:|---|")
    for (case, side), r in rows.items():
        status = "PASS" if abs(r.error) <= PIXEL_LIMIT else "FAIL"
        print(f"| {case} | {side} | {r.timber:g} | {r.chair:g} | {r.error:+g} | {status} |")

    print("\n### One clockwise click, model millimetres")
    print("| Case | Side | Intersection shift | Chair shift | Chair minus intersection |")
    print("|---|---|---:|---:|---:|")
    for case in ("E1", "S1"):
        for side in STRAIGHT:
            target = crossing(side, -1)
            shift = trace[case, side].seat - trace[case[0] + "0", side].seat
            print(f"| {case} | {side} | {target:+.6f} | {shift:+.6f} | {shift - target:+.6f} |")


if __name__ == "__main__":
    observations = load_trackpad()
    check_trackpad(observations)
    measurements = load_trace()
    check_trace(measurements, observations)
    report(observations, measurements)
