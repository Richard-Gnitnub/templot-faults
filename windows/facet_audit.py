"""Attribute every raw 564G T-55 STL facet to its companion COT DXF layer."""

from collections import Counter
from math import atan2, cos, degrees, radians, sin
from pathlib import Path

from inputs import require

# DXF units of 0.0001 mm. This T-55 control uses the medium COT setting.
THIN_FACTOR = .508
TIMBER_TOP = round(10.8 * 5.5 / 12 * THIN_FACTOR * 10_000)
# STL rounding (5 units), plus DXF rounding of block, origin and rotation.
LIMIT = 8


def dim(text):
    whole, dot, fraction = text.partition(".")
    require(dot and len(fraction) == 4 and fraction.isdigit(), "Expected 4-place DXF")
    return int(whole + fraction)


def block_z(z):
    # DXF contracts the insertion point. STL contracts the transformed point.
    if z < TIMBER_TOP:
        return TIMBER_TOP + (z - TIMBER_TOP) * THIN_FACTOR
    return z


def faces(records, peek, totals):
    blocks = {}
    active = None
    for row in records:
        if row[0] == "BLOCK":
            active = row[2]
            # The STL writer appends both definitions to the first matching name.
            totals["duplicate_names"] += active in blocks
            blocks.setdefault(active, [])
        elif row[0] == "ENDBLK":
            active = None
        elif row[0] == "3DFACE":
            quad = tuple(tuple(dim(row[k+i]) for k in (10, 20, 30)) for i in range(4))
            if active is None:
                yield row[8], quad, quad
            else:
                blocks[active].append(quad)
        elif row[0] == "INSERT":
            require(active is None and all(float(row[k]) == 1 for k in (41, 42, 43)),
                    "Unsupported nested or scaled INSERT")
            name = row[2]
            if name not in blocks:
                totals["undefined_inserts"] += 1
                continue
            ox, oy, oz = (dim(row[k]) for k in (10, 20, 30))
            angle = float(row[50])
            if name == "BOLTHEAD":
                # 564G picks separate random whole-degree rotations for each file.
                # Infer the STL choice, then verify every vertex at that angle.
                require(peek() and blocks[name], "Missing bolt head")
                x, y, _ = blocks[name][0][0]
                u, v, _ = peek()[0]
                angle = round(degrees(atan2(v*10 - oy, u*10 - ox) - atan2(y, x))) % 360
                require(angle < 90, "Invalid bolt rotation")
            c, s = cos(radians(angle)), sin(radians(angle))
            for quad in blocks[name]:
                world = tuple((ox + c*x - s*y, oy + s*x + c*y, block_z(oz + z))
                              for x, y, z in quad)
                yield row[8], quad, world


def zero_area(a, b, c):
    x, y, z = (q-p for p, q in zip(a, b))
    u, v, w = (q-p for p, q in zip(a, c))
    return x*v == y*u and y*w == z*v and z*u == x*w


def audit(dxf3: Path, stl: Path):
    """Match each facet in file order. Defect counts describe the two output grids."""
    from export_checks import facets, records

    totals = Counter(duplicate_names=0, undefined_inserts=0)
    by_layer = Counter()
    with stl.open("rb") as source:
        stream = facets(source, totals)
        tri = next(stream, None)
        for layer, quad, world in faces(records(dxf3), lambda: tri, totals):
            for order in ((0, 2, 1), (0, 3, 2)):
                # Two distinct Pascal corners can round to one DXF point. Only
                # consume a second triangle in that case if it actually matches.
                matches = tri and all(abs(a - 10*b) <= LIMIT
                                      for i, pt in zip(order, tri)
                                      for a, b in zip(world[i], pt))
                if order[1] == 3 and quad[2] == quad[3] and not matches:
                    continue
                require(matches, f"DXF/STL mismatch at facet {totals['facets']}")
                if zero_area(*tri):
                    by_layer[layer] += 1
                    local = tuple(quad[i] for i in order)
                    if len(set(local)) < 3:
                        totals["dxf_repeated"] += 1
                    elif zero_area(*local):
                        totals["dxf_collinear"] += 1
                    else:
                        totals["stl_only"] += 1
                tri = next(stream, None)
        require(tri is None and totals["facets"], "Unmatched or empty STL")
    require(sum(by_layer.values()) == totals["zero_area"], "Unclassified zero-area facets")
    return {"totals": dict(totals), "by_layer": dict(by_layer)}
