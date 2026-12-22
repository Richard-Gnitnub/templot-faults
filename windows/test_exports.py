"""Independent format, damage and comparison tests for the Windows export run."""

from collections import Counter
from io import BytesIO
from pathlib import Path
import tempfile
import unittest

from export_checks import check_exports, compare_exports, facets, records, socket_center


def facet(points, normal="0 0 0"):
    lines = [f"facet normal {normal}", "outer loop"]
    lines.extend(f"vertex {x:.3f} {y:.3f} {z:.3f}" for x, y, z in points)
    return "\n".join([*lines, "endloop", "endfacet", ""]).encode()


def sample(build, seats):
    """Synthetic paired receipt with explicit unchanged parts."""
    points = [(920.4938, 33), (920.9525, 58.4)][:seats]
    return {
        "case": "stub", "build": build,
        "drawing": {"e16_sockets": points, "web_xy": [(x, 1) for x in range(32)], "retained": "a"},
        "assembly": {"e16_seats": points, "e16_inserts": 11 * seats, "retained": "b"},
        "mesh": {"e16_seats": points, "retained": "c"},
    }


class ExportChecks(unittest.TestCase):
    def test_exact_degenerate_classes_and_normals(self):
        a, b, c = (0, 0, 0), (.001, .001, 0), (.002, .002, 0)
        data = (b"solid Templot test\n" + facet([a, a, a]) + facet([a, a, b])
                + facet([a, b, c]) + facet([a, b, (.002, .003, 0)], "0 0 1")
                + b"endsolid Templot test")
        counts = Counter()
        self.assertEqual(len(list(facets(BytesIO(data), counts))), 4)
        self.assertEqual(counts, dict(facets=4, zero_normals=3, zero_area=3,
                                      unique_1=1, unique_2=1, unique_3=1))

    def test_empty_and_truncated_mesh(self):
        header = b"solid Templot test\n"
        face = facet([(0, 0, 0), (1, 1, 1), (0, 0, 1)])
        for data in (b"", header + b"endsolid Templot test", header + face, header + face[:-20]):
            with self.subTest(size=len(data)), self.assertRaises(ValueError):
                list(facets(BytesIO(data), Counter()))

    def test_missing_exports_and_incomplete_dxf(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.dxf"
            with self.assertRaises(ValueError):
                check_exports(path, path, path, "stub", "new")
            data = b"0\nSECTION\n2\nENTITIES\n0\nLINE\n8\nCHSOCKET\n0\nENDSEC\n0\nEOF\n"
            path.write_bytes(data)
            self.assertEqual(list(records(path)), [{0: "LINE", 8: "CHSOCKET"}])
            path.write_bytes(data[:-5])
            with self.assertRaises(ValueError):
                list(records(path))

    def test_open_socket_rejected(self):
        corners = [(0, 0), (4, 0), (4, 6), (0, 6), (0, 0)]
        lines = [{10: x, 20: y, 11: u, 21: v} for (x, y), (u, v) in zip(corners, corners[1:])]
        self.assertEqual(socket_center(lines), (2, 3))
        lines[-1][11] = .01
        with self.assertRaisesRegex(ValueError, "Open socket"):
            socket_center(lines)

    def test_stub_requires_positive_baseline_and_clean_candidate(self):
        compare_exports(sample("old", 2), sample("new", 0), "stub")
        for before, after in ((0, 0), (2, 1), (2, 2)):
            with self.subTest(before=before, after=after), self.assertRaises(ValueError):
                compare_exports(sample("old", before), sample("new", after), "stub")

    def test_changed_retained_geometry_and_missing_receipt(self):
        for section in ("drawing", "assembly", "mesh"):
            after = sample("new", 0)
            after[section]["retained"] = "damaged"
            with self.subTest(section=section), self.assertRaisesRegex(ValueError, "Retained"):
                compare_exports(sample("old", 2), after, "stub")
            del after[section]
            with self.assertRaises(ValueError):
                compare_exports(sample("old", 2), after, "stub")

    def test_moved_stl_seat_rejected(self):
        before = sample("old", 2)
        before["mesh"]["e16_seats"] = [(920.509, 33), (920.9525, 58.4)]
        with self.assertRaisesRegex(ValueError, "STL seat"):
            compare_exports(before, sample("new", 0), "stub")
