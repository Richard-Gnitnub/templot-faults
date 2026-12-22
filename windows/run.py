"""Drive a fresh Templot MCP stdio connection per executable and case."""

from contextlib import contextmanager
import json
import os
from pathlib import Path
import platform
import subprocess
import sys

from inputs import PINS, hosted, require
from stub_checks import CASES, FORCED, check_redraws, compare


@contextmanager
def connect(build, case, mode):
    script = Path(__file__).with_name("desktop.py")
    process = subprocess.Popen([sys.executable, "-B", "-u", str(script), build, case, mode],
                               stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                               text=True, encoding="utf-8")
    count = 0

    def rpc(method, params, notify=False):
        nonlocal count
        count += 1
        request = dict(jsonrpc="2.0", method=method, params=params)
        if not notify:
            request["id"] = count
        print(json.dumps(request), file=process.stdin, flush=True)
        if not notify:
            reply = json.loads(process.stdout.readline())
            require(reply["id"] == count and "result" in reply, "MCP dispatch error")
            return reply["result"]

    def call(tool):
        result = rpc("tools/call", {"name": "templot_" + tool, "arguments": {}})
        data = result["content"][0]["text"]
        require(not result.get("isError"), data)
        return json.loads(data)

    try:
        hello = rpc("initialize", dict(protocolVersion="2025-06-18", capabilities={},
                    clientInfo=dict(name="e-timber-564g", version="1")))
        require(hello["serverInfo"]["name"] == "templot", "Wrong MCP server")
        rpc("notifications/initialized", {}, True)
        names = {t["name"] for t in rpc("tools/list", {})["tools"]}
        require(names == {"templot_" + n for n in
                          ("status", "start", "inspect", "shove", "seats", "export", "stop")}, "MCP tools")
        try:
            yield call
        finally:
            if process.poll() is None:
                require(not call("stop")["running"], "MCP could not stop Templot")
    finally:
        process.stdin.close()
        require(process.wait(timeout=15) == 0, "MCP exited abnormally")


def measure(build, case, mode):
    with connect(build, case, mode) as call:
        status = call("status")
        key = build + ("-probe.exe" if mode == "probe" else ".exe")
        require(status["sha256"] == PINS[key], "Wrong build")
        print(case, build, mode, "templot_status", status, flush=True)
        startup = call("start")
        print(case, build, mode, "templot_start", startup, flush=True)
        state = call("inspect")
        require(state["pad"] and state["active"], "Inactive trackpad")
        if mode == "probe":
            return check_redraws(call("seats")["trace"], case, build)
        if case in ("cross", "joined"):
            # E16 belongs to the stored background, not the other control template.
            return state
        selection = call("shove")
        print("templot_shove", selection, flush=True)
        expected = {"centre": 920.73, "twist": -1.0, "length": 44.0 if case == "manual" else 46.75}
        require(selection == {"label": "E16", "values": expected}, "Unexpected native E16 readout")
        return selection


def main():
    hosted()
    require("TEMPLOT_URL" not in os.environ, "Input URL leaked into measurement process")
    print("Native Windows", platform.platform(), sys.version, flush=True)
    root = Path("C:/TEMPLOT_DEV")
    errors = []
    for case in sys.argv[1:]:
        require(case in CASES, "Unknown scenario")
        modes = ("probe",) if case in FORCED else ("standard", "probe")
        baseline = None
        for mode in modes:
            for build in ("old", "new"):
                root.mkdir()
                try:
                    result = measure(build, case, mode)
                    if mode == "probe":
                        if build == "old":
                            baseline = result
                        else:
                            compare(baseline, result)
                    print("VERIFIED", case, mode, build, json.dumps(result), flush=True)
                except (ValueError, OSError, KeyError) as error:
                    print("FAILED", case, mode, build, str(error), flush=True)
                    errors.append((case, mode, build))
                finally:
                    root.rename(root.parent / f"{case}-{mode}-{build}")
    require(sys.argv[1:] and not errors, f"Unverified runs {errors}")


if __name__ == "__main__":
    main()
