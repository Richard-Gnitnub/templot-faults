"""Check reduced E16 and neighbouring E1 in each completed 564G redraw."""

import csv
import io
import math

from inputs import require
from measurements import near, reference

# Only the diagnostic build can select size 2. Values are the final ends in
# unrotated model mm, including the stored shortening in the joined BOX.
FORCED = {
    "stub": ("straight", -10.675, -4.83125),
    "stub_curve": ("curve", -10.675, -4.83125),
    "stub_cross": ("cross", -10.675, -4.83125),
    "stub_joined": ("joined", -10.675, -7.58125),
    "main": ("straight", -10.675, 3.41875),
    "far": ("straight", 16.825, 30.91875),
    "both": ("straight", -10.675, 30.91875),
}
CASES = ("straight", "curve", "manual", "cross", "joined", *FORCED)
RAILS = (1, 3)
COUNTERS = ("chair_lines", "socket_lines", "chairs", "sockets", "seats",
            "jaws", "grips", "keys", "mods")


def source_case(case):
    require(case in CASES, "Unknown layout")
    return FORCED[case][0] if case in FORCED else case


def check_output(row, reduced, count):
    # Positive end-of-draw witness. No seat rows alone cannot prove suppression.
    edges = 3 if reduced else 4
    require(int(row["edges"]) == edges and int(row["web_lines"]) == 16, "Timber or webs missing")
    segments = row["segments"].removesuffix("/").split("/")
    require(len(set(segments)) == len(segments) == edges, "Wrong outline segment count")
    for segment in segments:
        x1, y1, x2, y2 = map(int, segment.split(":"))
        require((x1, y1) != (x2, y2), "Degenerate outline")
    actual = {key: int(row[key]) for key in COUNTERS}
    for key, factor in zip(COUNTERS, (1, 10, 1, 1, 1, 2, 1, 1, 0), strict=True):
        require(actual[key] == factor * count, f"Wrong {key} count")
    return actual


def check_frame(rows, label, case, build):
    layout = source_case(case)
    neighbour = label == "E1"
    reduced = not neighbour and case in FORCED
    hand = -1 if layout == "curve" else 1
    angle = 0.0 if neighbour or layout == "cross" else -hand * math.pi / 180
    if reduced:
        _, lo, hi = FORCED[case]
    else:
        short = not neighbour and layout in ("manual", "joined")
        lo, hi = -10.675, 33.325 if short else 36.075

    # Independent inverse geometry. The production code projects the two ends.
    along = {1: 12.7 - 12.7 / math.cos(angle), 3: 12.7 + 12.7 / math.cos(angle)}
    covered = [rail for rail in RAILS if lo <= along[rail] <= hi]
    rails = list(RAILS) if build == "old" else covered
    stages = ["outline", "before", "after"] + ["seat", "near", "far"] * len(rails) + ["complete"]
    require([r["stage"] for r in rows] == stages, "Wrong chair count or incomplete redraw")
    for row in rows:
        require(row["label"] == label and row["tbn"] == label[1:] and row["prefix"] == "E"
                and row["plain"] == "0" and int(row["hand"]) == hand, "Wrong sleeper or hand")
        require(row["full_length"] == ("0" if reduced else "1"), "Wrong size path")
        near(row["xtimbcl"], 720.6682874525 if neighbour else 920.7307874525, "Wrong station")
        near(row["g"], 25.4, "Wrong gauge")
        near(row["standard"], 46.75, "Wrong standard length")
        near(row["near_y"], lo, "Wrong near end")
        near(row["far_y"], hi, "Wrong far end")
        near(row["yeq"], 12.7, "Wrong pivot")
        near(row["sv_k"], angle, "Wrong stored twist")
        near(row["keq"], angle, "Wrong applied twist")
        curve = -0.198531208665 if neighbour else -0.253644845028
        near(row["k_curtimb"], curve if layout == "curve" else 0, "Wrong curvature")

    # E1 comes from the pre-change straight and curved controls. Both builds
    # already contain the pivot correction checked by the split-first cases.
    if neighbour:
        xy = ([[713.4386455204, 129.4534506075], [718.4482774548, 104.5523745689]]
              if layout == "curve" else [[720.6682874525, 33], [720.6682874525, 58.4]])
    else:
        xy = reference(layout, "new")
    points = []
    for i, rail in enumerate(rails):
        seat, a, b = rows[3 + 3*i:6 + 3*i]
        require(all(int(r["rail"]) == rail and r["chair_code"] == "1" for r in (seat, a, b)),
                "Wrong rail or chair")
        near(seat["chair_y"], along[rail], "Wrong local seat")
        for key, expected in zip(("pad_x", "pad_y"), xy[RAILS.index(rail)], strict=True):
            near(seat[key], expected, "Seat moved")
            near((float(a[key]) + float(b[key])) / 2, expected, "Chair marks moved")
            points.append(float(seat[key]))
    counts = check_output(rows[-1], reduced, len(rails))
    return dict(rails=rails, covered=covered, xy=points, length=round(hi-lo, 8),
                segments=rows[-1]["segments"], webs=int(rows[-1]["web_lines"]), counts=counts)


def check_redraws(text, case, build):
    require(build in ("old", "new"), "Unknown build")
    reader = csv.DictReader(io.StringIO(text), delimiter="|")
    pair = {}
    frame = []
    label = "E1"
    for index, row in enumerate(reader, 1):
        require(row["row"] == str(index) and None not in row, "Trace gap or extra fields")
        frame.append(row)
        if row["stage"] == "complete":
            result = check_frame(frame, label, case, build)
            require(pair.setdefault(label, result) == result, "Unstable redraw")
            label = "E16" if label == "E1" else "E1"
            frame = []
    require(not frame and label == "E1" and len(pair) == 2, "Missing or partial redraw")
    return pair


def compare(before, after):
    require(before and before["E1"] == after["E1"], "Neighbour changed")
    old, new = before["E16"], after["E16"]
    for key in ("covered", "length", "segments", "webs"):
        require(old[key] == new[key], f"E16 {key} changed")
    require(new["rails"] == old["covered"], "Support mismatch")
    for i, rail in enumerate(new["rails"]):
        j = old["rails"].index(rail)
        require(new["xy"][2*i:2*i+2] == old["xy"][2*j:2*j+2], "Retained seat moved")
