"""Minimal face-to-facet controls, independent of 564G and the native runner."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from facet_audit import audit
from test_exports import facet


class FaceAudit(unittest.TestCase):
    def test_closed_fan(self):
        # Fourth DXF corner repeats the first. 564G emits a valid triangle
        # and one extra zero-area triangle in the reverse winding.
        a, b, c = (0, 0, 0), (1, 0, 0), (1, 1, 0)
        with TemporaryDirectory() as folder:
            drawing, mesh = Path(folder) / "fan.dxf", Path(folder) / "fan.stl"
            records = ["0\nSECTION\n2\nENTITIES\n0\n3DFACE\n8\nCHBASE\n"]
            for i, point in enumerate((a, b, c, a)):
                for k, value in zip((10, 20, 30), point, strict=True):
                    records.append(f"{k+i}\n{value:.4f}\n")
            drawing.write_text("".join(records) + "0\nENDSEC\n0\nEOF\n")
            header = b"solid Templot test\n" + facet((a, c, b))
            for last in (b"", facet((a, b, c)), facet((a, a, c))):
                mesh.write_bytes(header + last + b"endsolid Templot test\n")
                if last == facet((a, a, c)):
                    report = audit(drawing, mesh)
                    self.assertEqual(report["by_layer"], {"CHBASE": 1})
                    self.assertEqual(report["totals"]["dxf_repeated"], 1)
                else:
                    with self.assertRaises(ValueError):
                        audit(drawing, mesh)
