"""Create a separate 564G unit with the exit pivot and reduced sleeper corrections."""

import argparse
import hashlib
from pathlib import Path

import apply_564g

CANDIDATE = "826cc0cb0ae061420c477ba21d745b97205fb18d90e7bf467b33dda43f977242"
SUPPORT = """  function exit_rail_supported(rail_y:extended):boolean;
  var
    near_y,far_y,cos_k:extended;
  begin
    // Project the shoved sleeper ends onto the local gauge axis about the timber pivot.
    cos_k:=Cos(keq);
    near_y:=yeq+(yns-yeq)*cos_k;
    far_y:=yeq+(yfs-yeq)*cos_k;
    Result:=(rail_y>=Min(near_y,far_y)) and (rail_y<=Max(near_y,far_y));
  end;

"""
FILTER = """                  // Reduced exit sleepers may end before either stock rail.
                  if (timb_str='E') and (not full_length) then begin
                    if not exit_rail_supported(0) then chairing_dims1:=null_chair;
                    if not exit_rail_supported(g) then chairing_dims3:=null_chair;
                  end;

"""


def patched(source: bytes) -> bytes:
    pivot = apply_564g.patched(source)
    lines = pivot.splitlines(keepends=True)
    # One line added by the pivot change before the second insertion.
    lines.insert(32366, FILTER.replace("\n", "\r\n").encode("ascii"))
    lines.insert(24948, SUPPORT.replace("\n", "\r\n").encode("ascii"))
    result = b"".join(lines)
    if hashlib.sha256(result).hexdigest() != CANDIDATE:
        raise ValueError("Output differs from the tested 564G reduced sleeper candidate")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    data = patched(args.source.read_bytes())
    with args.output.open("xb") as stream:
        stream.write(data)
    print(CANDIDATE, args.output)
