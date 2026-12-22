"""Compile the 564G reduced-exit guard against independent chair expectations."""

import tempfile
import unittest
from pathlib import Path

from apply_stub import FILTER, SUPPORT
from test_guard import run_fixture


def check(cases, support=SUPPORT, guard=FILTER):
    # Distinct chair codes detect replacement as well as accidental removal.
    program = f"""program CheckSupport;
uses Math;
const null_chair = 0;
var g: extended;
    hand: integer;
procedure expect(id: integer; timb_str: char; full_length: boolean;
                 yns, yfs, degrees: extended; chairing_dims1, chairing_dims3,
                 want1, want3: integer);
var yeq, keq: extended;
{support}
begin
  yeq := g/2;
  keq := hand * degrees * Pi/180;
{guard}
  if (chairing_dims1 <> want1) or (chairing_dims3 <> want3) then halt(id);
end;
begin
  g := 25.4;
  for hand := -1 to 1 do if hand <> 0 then begin
{cases}
  end;
end.
"""
    with tempfile.TemporaryDirectory() as tmp:
        return run_fixture(Path(tmp), program.replace("\n", "\r\n").encode("ascii"))


# T-55 E16 stub, two lengthening steps, the same shifted across, twelve steps.
EXTENSIONS = """
    expect(11, 'E', false, -10.675, -4.83125, 1, 7, 5, 0, 0);
    expect(12, 'E', false, -10.675,  0.66875, 1, 7, 5, 7, 0);
    expect(13, 'E', false,  16.825, 28.16875, 1, 7, 5, 0, 5);
    expect(14, 'E', false, -10.675, 28.16875, 1, 7, 5, 7, 5);
"""


class SupportTests(unittest.TestCase):
    def test_stub_and_extensions(self):
        self.assertEqual(check(EXTENSIONS), 0)

    def test_full_length_and_non_exit_unchanged(self):
        self.assertEqual(check("""
    expect(21, 'E', true,  -10.675, -4.83125, 1, 7, 5, 7, 5);
    expect(22, 'R', false, -10.675, -4.83125, 1, 7, 5, 7, 5);
"""), 0)

    def test_closed_boundary_and_twist_both_hands(self):
        # At 1 degree each gauge face lies 0.001935 mm past its square position.
        self.assertEqual(check("""
    expect(31, 'E', false,  0,     g,       0, 7, 5, 7, 5);
    expect(32, 'E', false, -0.001, g+0.001, 1, 7, 5, 0, 0);
    expect(33, 'E', false, -0.002, g+0.002, 1, 7, 5, 7, 5);
"""), 0)

    def test_omitted_chairs_stay_omitted(self):
        self.assertEqual(check("""
    expect(41, 'E', false, -10.675, 28.16875, 1, 0, 5, 0, 5);
    expect(42, 'E', false, -10.675, 28.16875, 1, 7, 0, 7, 0);
"""), 0)

    def test_missing_patch_rejected(self):
        self.assertEqual(check(EXTENSIONS, support="", guard=""), 11)

    def test_wrong_rail_rejected(self):
        damaged = FILTER.replace("exit_rail_supported(g)", "exit_rail_supported(0)")
        self.assertEqual(check(EXTENSIONS, guard=damaged), 12)
