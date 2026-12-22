"""Check actual 564G press-fit 2D DXF and COT 3D DXF / ASCII STL exports."""

from collections import Counter
from hashlib import file_digest, sha256
import json
import math
from pathlib import Path
import re

from inputs import require

# Frozen 564G BOX controls, model millimetres. "original" predates the pivot
# correction, "old" includes it, "new" also includes the reduced sleeper guard.
STRAIGHT = [(920.4938, 33.), (920.9525, 58.4)]
CURVE = [(907.9324, 174.1977), (913.8621, 149.4953)]
UNCORRECTED = {"straight": [(919.8761, 33.), (920.3347, 58.4)],
               "curve": [(908.5304, 174.3527), (914.4601, 149.6504)]}
OTHER_INSERTS = Counter(CHBOLTBO=648, CHBOLTHD=648, CHSEAT=225, CHINJAW=216,
                        CHOUTJAW=244, CHKEYS=216, CHGRIP=220)
PARTS = Counter(CHBOLTBO=6, CHBOLTHD=6, CHSEAT=2, CHINJAW=2, CHOUTJAW=2, CHKEYS=2, CHGRIP=2)


def digest(data):
    return sha256(json.dumps(data, sort_keys=True, allow_nan=False).encode()).hexdigest()


def local(case, x, y):
    # Project onto the local track tangent. The window excludes adjacent sleepers.
    if case == "curve":
        return abs(.968 * (x - 910.897) + .251 * (y - 161.846)) < 5.5
    return 915 < x < 926


def records(path):
    """Keep DXF block definitions separate from placed entities."""
    with path.open("rb") as source:
        row = {}
        entities = False
        for key, value in zip(source, source, strict=True):
            group = int(key)
            if group == 0 and row:
                if row[0] == "SECTION" and row[2] == "ENTITIES":
                    entities = True
                elif entities and row[0] == "ENDSEC":
                    require(value.strip() == b"EOF" and not source.read().strip(), "DXF trailer")
                    return
                elif entities or row[0] in ("BLOCK", "ENDBLK", "3DFACE"):
                    yield row
                row = {}
            row[group] = value.strip().decode("latin1")
    raise ValueError("Missing DXF entities or trailer")


def xy(row, offset=0):
    return float(row[10 + offset]), float(row[20 + offset])


def socket_center(lines):
    start = [xy(r) for r in lines]
    end = [xy(r, 1) for r in lines]
    require(len(start) == len(set(start)) == 4 and end == start[1:] + start[:1], "Open socket")
    return tuple(round(sum(coords) / 4, 4) for coords in zip(*start))


def drawing(path, case, present, original):
    entries = list(records(path))
    # In 564G each timber number follows its own marks. Some webs extend
    # beyond the local tangent window into the gap to the next timber.
    labels = {r[1]: i for i, r in enumerate(entries) if r[8] == "TIMBNUMB"}
    start, stop = labels["1.E15"] + 1, labels["1.E16"]
    selected = entries[start:stop+1]
    counts = Counter(r[8] for r in selected)
    require([r[1] for r in selected if r[8] == "TIMBNUMB"] == ["1.E16"], "Wrong label")
    require(counts["TIMBOUTL"] == (3 if case == "stub" else 4) and counts["TIMBWEBS"] == 16,
            "Missing E16 outline or webs")
    require(counts["CHBASE"] == 2 * present and counts["CHSOCKET"] == 8 * present, "E16 bases")
    sockets = [r for r in entries if r[8] == "CHSOCKET"]
    require(len(sockets) == 4 * (200 + 2 * present), "Socket count")
    centers = [socket_center(sockets[i:i+4]) for i in range(0, len(sockets), 4)]
    nearby = sorted(p for p in centers if local(case, *p))
    expected = ([(907.705, 175.085), (914.095, 148.605)] if case == "curve"
                else [(920.495, 32.085), (920.955, 59.315)])
    if original:
        expected = ([(908.3025, 175.24), (914.69, 148.765)] if case == "curve"
                    else [(919.875, 32.085), (920.335, 59.315)])
    require(nearby == expected * present, "E16 socket placement")
    retained = [r for i, r in enumerate(entries)
                if not (start <= i < stop and r[8] in ("CHBASE", "CHSOCKET", "TIMBWEBS"))]
    require(len(retained) == (5648 if case == "stub" else 5658), "2D entity count")
    webs = [r for r in selected if r[8] == "TIMBWEBS"]
    return dict(entities=len(entries), sockets=len(centers), e16_sockets=nearby,
                edges=counts["TIMBOUTL"], webs=counts["TIMBWEBS"], retained=digest(retained),
                web_xy=[xy(r, k) for r in webs for k in (0, 1)])


def triangles(quad):
    # Native STL winding, skipping the implicit fourth vertex on triangular DXF faces.
    a, b, c, d = quad
    yield (a, c, b)
    if c != d:
        yield (a, d, c)


def placed_seat(row, faces):
    require(faces and all(float(row[k]) == 1 for k in (41, 42, 43)), "Invalid seat block")
    angle = math.radians(float(row[50]))
    cosine, sine = math.cos(angle), math.sin(angle)
    x, y = xy(row)
    z = float(row[30])
    return [tuple((1000 * (x + u*cosine - v*sine), 1000 * (y + u*sine + v*cosine),
                   1000 * (z + w)) for u, v, w in tri)
            for face in faces for tri in triangles(face)]


def assembly(path, case, present, original):
    blocks, walls, seats, inserts = {}, [], [], []
    block = None
    for row in records(path):
        if row[0] == "BLOCK":
            block = row[2]
            if "SEAT" in block:
                blocks[block] = []
        elif row[0] == "ENDBLK":
            block = None
        elif row[0] == "3DFACE" and (block in blocks or (block is None and row[8] == "TIMBER3D")):
            quad = [(*xy(row, i), float(row[30+i])) for i in range(4)]
            if block:
                blocks[block].append(quad)
            elif {p[2] for p in quad} == {0., 2.4546}:
                walls.append(quad)
        elif row[0] == "INSERT" and block is None:
            inserts.append(row)
            if row[8] == "CHSEAT":
                seats.append((xy(row), placed_seat(row, blocks[row[2]])))
    require(len(walls) == 332 and sum(local(case, *q[0][:2]) for q in walls) == 4, "Timber walls")
    layers = Counter(r[8] for r in inserts)
    require(layers == (OTHER_INSERTS + PARTS if present else OTHER_INSERTS), "3D inventory")
    selected = [r for r in inserts if local(case, *xy(r))]
    require(Counter(r[8] for r in selected) == (PARTS if present else Counter()), "E16 components")
    targets = sorted(xy(r) for r in selected if r[8] == "CHSEAT" and r[2] == "S1SEAT")
    expected = UNCORRECTED[case] if original else (CURVE if case == "curve" else STRAIGHT)
    require(targets == expected * present, "E16 seat location")
    retained = [r for r in inserts if r[8] == "CHSEAT" and xy(r) not in targets]
    jaws = Counter(r[2] for r in inserts if r[8] == "CHOUTJAW")
    summary = dict(seats=len(seats), e16_seats=targets, e16_inserts=len(selected),
                   layers=layers, outer_jaws=jaws,
                   retained=digest([retained, walls]))
    return summary, seats, walls


# Strict fixed-point coordinates give exact integer cross products in micrometres.
VERTEX = re.compile(rb"vertex (-?\d{1,5}\.\d{3}) (-?\d{1,5}\.\d{3}) (-?\d{1,5}\.\d{3})")


def facets(stream, counts):
    read = stream.readline
    header = read().strip()
    require(header.startswith(b"solid Templot "), "Expected 564G ASCII STL")
    while True:
        line = read().strip()
        if line == b"end" + header:
            require(counts["facets"] and not stream.read().strip(), "Empty STL or trailing data")
            return
        require(line.startswith(b"facet normal ") and read().strip() == b"outer loop", "STL facet")
        normal = tuple(map(float, line.split()[2:]))
        require(len(normal) == 3 and all(map(math.isfinite, normal)), "Invalid normal")
        counts["zero_normals"] += normal == (0, 0, 0)
        points = []
        for _ in range(3):
            match = VERTEX.fullmatch(read().strip())
            require(match, "Invalid STL vertex")
            points.append(tuple(int(v.replace(b".", b"")) for v in match.groups()))
        require(read().strip() == b"endloop" and read().strip() == b"endfacet", "Incomplete STL")
        counts["facets"] += 1
        a, b, c = points
        ux, uy, uz = (q-p for p, q in zip(a, b))
        vx, vy, vz = (q-p for p, q in zip(a, c))
        if uy*vz == uz*vy and uz*vx == ux*vz and ux*vy == uy*vx:
            counts["zero_area"] += 1
            counts[f"unique_{len(set(points))}"] += 1
        yield tuple(points)


def max_error(actual, expected, axes):
    return max(abs(a[i] - b[i]) for a, b in zip(actual, expected, strict=True) for i in axes)


def mesh(path, seats, walls, case, present):
    expected_walls = Counter(tuple(tuple(round(v*1000) for v in p) for p in triangle)
                             for quad in walls for triangle in triangles(quad))
    # Locate each block by its first triangle. Match all projected vertices and
    # retain full XYZ for direct STL-to-STL comparison, including NC/NX seats
    # whose DXF support heights differ from the native STL heights.
    lookup = {}
    for i, (_, block) in enumerate(seats):
        x, y, _ = block[0][0]
        for u in range(round(x)-1, round(x)+2):
            for v in range(round(y)-1, round(y)+2):
                lookup.setdefault((u, v), []).append(i)
    active = None
    found = {}
    counts = Counter(facets=0, zero_normals=0, zero_area=0, unique_1=0, unique_2=0, unique_3=0,
                     wall_facets=0, e16_high_vertices=0)
    maximum = 0
    with path.open("rb") as stream:
        for tri in facets(stream, counts):
            if tri in expected_walls:
                expected_walls[tri] -= 1
                counts["wall_facets"] += 1
            for x, y, z in tri:
                if z > 2600 and local(case, x/1000, y/1000):
                    counts["e16_high_vertices"] += 1
            if active is None:
                for i in lookup.get(tri[0][:2], ()):
                    if max_error(tri, seats[i][1][0], range(3)) < 1:
                        require(i not in found, "Duplicate seat")
                        active = i
                        found[i] = []
                        break
            if active is not None:
                block = seats[active][1]
                actual = found[active]
                maximum = max(maximum, max_error(tri, block[len(actual)], range(2)))
                actual.append(tri)
                if len(actual) == len(block):
                    active = None
    require(counts["wall_facets"] == 664 and not any(expected_walls.values()), "Missing STL walls")
    require(len(found) == len(seats) and active is None and maximum <= .7, "Missing or moved STL seat")
    require(bool(counts["e16_high_vertices"]) == present, "Missing or orphan STL geometry")
    centers, retained, selected = [], [], []
    for i, (position, _) in enumerate(seats):
        if local(case, *position):
            a, _, c = found[i][0]
            require(len(found[i]) == 24 and a[2] == c[2] == 2686, "E16 seat mesh")
            center = tuple((a[k] + c[k])/2000 for k in range(2))
            require(math.dist(center, position) <= .00071, "Wrong E16 seat midpoint")
            selected.append(found[i])
            centers.append(center)
            continue
        retained.append(found[i])
    heights = [p[2] for block in selected for tri in block for p in tri]
    return dict(counts, seats=len(found), e16_seats=sorted(centers),
                e16_z=digest(heights), e16_xyz=digest(selected),
                max_xy_mm=round(maximum/1000, 8), retained=digest(retained))


def check_exports(dxf2: Path, dxf3: Path, stl: Path, case: str, build: str):
    original = build == "original"
    require(case in ("straight", "curve", "stub") and
            (build in ("old", "new") or (original and case != "stub")), "Unknown case")
    present = case != "stub" or build == "old"
    files = {}
    try:
        for name, path in (("dxf2", dxf2), ("dxf3", dxf3), ("stl", stl)):
            with path.open("rb") as source:
                files[name] = file_digest(source, "sha256").hexdigest()
        planar = drawing(dxf2, case, present, original)
        spatial, seats, walls = assembly(dxf3, case, present, original)
        solid = mesh(stl, seats, walls, case, present)
    except (KeyError, OSError, IndexError, OverflowError) as exc:
        raise ValueError("Missing or malformed export") from exc
    return dict(case=case, build=build, files=files, drawing=planar, assembly=spatial, mesh=solid)


def compare_exports(before, after, case):
    """Check paired measurement summaries, including JSON-roundtripped receipts."""
    try:
        _compare(before, after, case)
    except (KeyError, TypeError, AttributeError) as exc:
        raise ValueError("Incomplete export summary") from exc


def _compare(before, after, case):
    require(case in ("stub", "straight", "curve"), "Unknown case")
    original = before.get("build") == "original"
    require(not original or case != "stub", "Unexpected original stub")
    for data, build in ((before, "original" if original else "old"), (after, "new")):
        require(data.get("case") == case and data.get("build") == build, "Mismatched pair")
        n = 0 if case == "stub" and build == "new" else 2
        planar, spatial, solid = data["drawing"], data["assembly"], data["mesh"]
        require(len(planar["e16_sockets"]) == n and spatial["e16_inserts"] == 11*n
                and len(solid["e16_seats"]) == n, "E16 inventory")
        target = (UNCORRECTED[case] if build == "original" else
                  (CURVE if case == "curve" else STRAIGHT)) if n else []
        require([tuple(p) for p in spatial["e16_seats"]] == target, "Wrong 3D seat location")
        for p, q in zip(solid["e16_seats"], target, strict=True):
            require(math.dist(p, q) <= .00071, "Wrong STL seat location")
    for key in ("drawing", "assembly", "mesh"):
        require(before[key]["retained"] == after[key]["retained"], f"Retained {key} changed")
    if case != "stub":
        key = "e16_z" if original else "e16_xyz"
        require(before["mesh"][key] == after["mesh"][key], "E16 mesh changed unexpectedly")
    # Measured web endpoints have 0.01 mm resolution. The corrected pivot
    # moves the webs with E16, while the reduced support guard leaves them fixed.
    a, b = before["drawing"]["web_xy"], after["drawing"]["web_xy"]
    require(len(a) == len(b) == 32, "Incomplete webs")
    if original:
        dx, dy = (-.598, -.155) if case == "curve" else (.61778, 0.)
        for (x, y), (u, v) in zip(a, b):
            require(abs(u-x-dx) < .011 and abs(v-y-dy) < .021, "Incorrect web shift")
    else:
        require(a == b, "Web moved")
