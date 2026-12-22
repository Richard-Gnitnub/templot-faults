"""Run private before/after exports on Windows. Retain numeric receipts only."""

import json
import os
from pathlib import Path
import platform
import sys

from export_checks import check_exports, compare_exports
from export_ui import export_paths
from facet_audit import audit
from inputs import PINS, hosted, require
from run import connect
from stub_checks import check_redraws, compare, source_case


def capture(root, case, build):
    probe = case == "stub"
    mode = "probe" if probe else "standard"
    exe = build + ("-probe" if probe else "")
    with connect(build, case, mode) as call:
        status = call("status")
        require(status == {"sha256": PINS[exe + ".exe"], "box": PINS[source_case(case) + ".box"],
                           "welcome_resource": "564g"}, "Wrong MCP input")
        print(case, build, mode, "templot_status", status, flush=True)
        start = call("start")
        print(case, build, mode, "templot_start", start, flush=True)
        state = call("inspect")
        require("welcome to TEMPLOT" in start["startup"] and state["pad"] and state["active"],
                "Expected 564G startup and active pad")
        redraw = check_redraws(call("seats")["trace"], case, build) if probe else None
        files = call("export")
        print(case, build, mode, "templot_export", files, flush=True)

    # Read only the files in this fresh session after Templot MCP closes the app.
    paths = export_paths(root / exe / "DXF-FILES")
    result = check_exports(**paths, case=case, build=build)
    require(result["files"] == files, "Exports changed after MCP stop")
    print("PLACEMENT", json.dumps(result, allow_nan=False), flush=True)
    return result, redraw, paths


def main(case):
    hosted()
    require(case in ("straight", "curve", "stub") and "TEMPLOT_URL" not in os.environ,
            "Invalid test environment")
    print("Native Windows", platform.platform(), sys.version, flush=True)
    root = Path("C:/TEMPLOT_DEV")
    results, frames = {}, {}
    builds = ("old", "new") if case == "stub" else ("original", "old", "new")
    for build in builds:
        root.mkdir()
        try:
            results[build], frames[build], paths = capture(root, case, build)
            mesh = results[build]["mesh"]
            report = audit(paths["dxf3"], paths["stl"])
            for key in ("facets", "zero_normals", "zero_area", "unique_1", "unique_2", "unique_3"):
                require(report["totals"].get(key, 0) == mesh[key], f"Inconsistent {key}")
            print("AUDIT", case, build, json.dumps(report), flush=True)
            print("RAW MESH", case, build, "FAIL" if mesh["zero_area"] or mesh["zero_normals"]
                  else "No zero areas or zero normals", mesh["zero_area"], mesh["zero_normals"],
                  flush=True)
        except (OSError, ValueError) as error:
            print("FAILED", case, build, error, flush=True)
            raise
        finally:
            root.rename(root.parent / f"export-{case}-{build}")
    for baseline in builds[:-1]:
        compare_exports(results[baseline], results["new"], case)
    if case == "stub":
        compare(frames["old"], frames["new"])
    print("EXPORT PLACEMENT PASS", case, *builds, flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
