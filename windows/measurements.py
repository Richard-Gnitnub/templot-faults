"""Validate complete 564G E16 redraws in model mm against the frozen controls."""

import csv
import io
import json
import math
from pathlib import Path

from inputs import require

ROOT = Path(__file__).resolve().parents[1]
CASES = ("straight", "curve", "manual", "cross", "joined", "stub")
STAGES = "outline before after seat near far seat near far".split()


def near(a, b, message):
    require(math.isclose(float(a), b, abs_tol=1e-8, rel_tol=0), message)


def reference(case, build):
    if case == "curve":
        # Measured pad coordinates separately verified against the circle in test_fix.
        data = json.loads((ROOT / "outputs.json").read_text())["curved_right"][build]
        return [data[key]["reopened_xy"] for key in ("main", "turnout")]
    step = "E0" if case == "cross" else ("E1" if build == "old" else "S1")
    with (ROOT / "trace.csv").open(newline="") as stream:
        rows = {r["side"]: float(r["seat_x_mm"]) for r in csv.DictReader(stream)
                if r["case"] == step}
    return [[rows["main"], 33.0], [rows["turnout"], 58.4]]


def check_trace(text, case, build):
    require(case in CASES and build in ("old", "new"), "Unknown case or build")
    data = list(csv.DictReader(io.StringIO(text), delimiter="|"))
    require(data and len(data) % 9 == 0, "Empty or partial trace")
    target = reference(case, build)
    hand = -1 if case == "curve" else 1
    angle = 0.0 if case == "cross" else -hand * math.pi / 180
    length = {"stub": 46.75 / 8, "manual": 44, "joined": 44}.get(case, 46.75)
    pivot = 12.7 if build == "new" else 48.0925827789
    observations = []
    for i in range(0, len(data), 9):
        rows = data[i:i + 9]
        require([r["stage"] for r in rows] == STAGES, "Unexpected redraw")
        if rows[0]["label"] != "E16":
            require(all(r["label"] == "E1" and r["full_length"] == "1" for r in rows),
                    "Unexpected neighbouring sleeper")
            continue
        for j, r in enumerate(rows):
            require(r["label"] == "E16" and r["tbn"] == "16" and r["prefix"] == "E"
                    and r["plain"] == "0" and int(r["hand"]) == hand, "Wrong sleeper")
            require(r["full_length"] == ("0" if case == "stub" else "1"), "Wrong size path")
            near(r["xtimbcl"], 920.7307874525, "Wrong station")
            near(r["g"], 25.4, "Wrong gauge")
            near(r["standard"], 46.75, "Wrong standard length")
            near(r["near_y"], -10.675, "Near end moved")
            near(r["far_y"], length - 10.675, "Wrong far end")
            near(r["sv_k"], angle, "Wrong stored twist")
            near(r["keq"], angle, "Wrong applied twist")
            near(r["k_curtimb"], -.253644845028 if case == "curve" else 0, "Wrong curvature")
            near(r["yeq"], 12.7 if j < 2 else pivot, "Wrong pivot")
        points = []
        for index, rail, xy in zip((3, 6), ("1", "3"), target, strict=True):
            seat, a, b = rows[index:index+3]
            require(all(r["rail"] == rail and r["chair_code"] == "1" for r in (seat, a, b)),
                    "Wrong rail or chair")
            for key, expected in zip(("pad_x", "pad_y"), xy, strict=True):
                near(seat[key], expected, "Unexpected position")
                near((float(a[key]) + float(b[key])) / 2, expected, "Chair marks disagree")
                points.append(float(seat[key]))
        observations.append(points)
    require(observations and all(p == observations[0] for p in observations), "No stable E16")
    # A stub can have correct extended-axis coordinates while missing both rails.
    # Use E16 explicitly even when the final redraw belongs to E1.
    record = next(r for r in data if r["label"] == "E16")
    lo, hi = float(record["near_y"]), float(record["far_y"])
    hits = sum(lo <= 12.7 + d / math.cos(angle) <= hi for d in (-12.7, 12.7))
    require(hits == (0 if case == "stub" else 2), "Unexpected rail coverage")
    return {"xy": observations[0], "length": round(hi - lo, 8), "rail_crossings": hits,
            "pivot": float(next(r["yeq"] for r in data
                                if r["label"] == "E16" and r["stage"] == "after"))}
