"""Native desktop adapter for the pinned Templot MCP server on Windows Actions."""

import ctypes as ct
import re
import subprocess
import sys
import time
from ctypes import wintypes as w
from pathlib import Path

from inputs import PINS, hosted, require, verify
from stub_checks import FORCED, source_case


USER = ct.WinDLL("user32", use_last_error=True)
VISIT = ct.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)


def api(name, result, *args):
    func = getattr(USER, name)
    func.argtypes = args
    func.restype = result
    return func


windows = api("EnumWindows", w.BOOL, VISIT, w.LPARAM)
children = api("EnumChildWindows", w.BOOL, w.HWND, VISIT, w.LPARAM)
pid_of = api("GetWindowThreadProcessId", w.DWORD, w.HWND, ct.POINTER(w.DWORD))
visible = api("IsWindowVisible", w.BOOL, w.HWND)
enabled = api("IsWindowEnabled", w.BOOL, w.HWND)
foreground = api("GetForegroundWindow", w.HWND)
activate = api("SetForegroundWindow", w.BOOL, w.HWND)
get_rect = api("GetWindowRect", w.BOOL, w.HWND, ct.POINTER(w.RECT))
get_title = api("GetWindowTextW", ct.c_int, w.HWND, w.LPWSTR, ct.c_int)
get_class = api("GetClassNameW", ct.c_int, w.HWND, w.LPWSTR, ct.c_int)
get_menu = api("GetMenu", w.HMENU, w.HWND)
get_submenu = api("GetSubMenu", w.HMENU, w.HMENU, ct.c_int)
menu_count = api("GetMenuItemCount", ct.c_int, w.HMENU)
menu_text = api("GetMenuStringW", ct.c_int, w.HMENU, w.UINT, w.LPWSTR, ct.c_int, w.UINT)
menu_id = api("GetMenuItemID", w.UINT, w.HMENU, ct.c_int)
key_event = api("keybd_event", None, w.BYTE, w.BYTE, w.DWORD, w.WPARAM)
get_id = api("GetDlgCtrlID", ct.c_int, w.HWND)
post = api("PostMessageW", w.BOOL, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
send = api("SendMessageTimeoutW", w.LPARAM, w.HWND, w.UINT, w.WPARAM, w.LPARAM,
           w.UINT, w.UINT, ct.POINTER(w.LPARAM))


def message(hwnd, code, arg=0, param=0):
    value = w.LPARAM()
    require(send(hwnd, code, arg, param, 3, 500, ct.byref(value)), "Window unresponsive")
    return value.value


def window_title(hwnd):
    # Read top-level titles without waiting on the app's startup message loop.
    buf = ct.create_unicode_buffer(512)
    get_title(hwnd, buf, len(buf))
    return " ".join(buf.value.split())


def caption(hwnd):
    buf = ct.create_unicode_buffer(512)
    message(hwnd, 0xD, len(buf), ct.addressof(buf))  # WM_GETTEXT
    return " ".join(buf.value.split())


def kind(hwnd):
    buf = ct.create_unicode_buffer(128)
    get_class(hwnd, buf, len(buf))
    return buf.value


def size(hwnd):
    rect = w.RECT()
    get_rect(hwnd, ct.byref(rect))
    return rect.right - rect.left, rect.bottom - rect.top


def wait_for(fn, stage, seconds=6):
    until = time.monotonic() + seconds
    while time.monotonic() < until:
        value = fn()
        if value:
            return value
        time.sleep(.15)
    raise ValueError("Timeout at " + stage)


class Native:
    def __init__(self, build, case, probe):
        self.proc = None
        self.stage = "initial"
        self.pad = self.shove = None
        self.trail = []
        self.case, self.build, self.probe = case, build, probe
        self.exe = build + ("-probe.exe" if probe else ".exe")
        self.box = source_case(case) + ".box"
        self.root = Path("C:/TEMPLOT_DEV")

    def owns(self, hwnd):
        pid = w.DWORD()
        pid_of(hwnd, ct.byref(pid))
        return self.proc is not None and pid.value == self.proc.pid

    def handles(self, parent=None):
        result = []

        @VISIT
        def visit(hwnd, _):
            if self.owns(hwnd) and visible(hwnd) and enabled(hwnd) and min(size(hwnd)) > 0:
                result.append(hwnd)
            return True

        if parent:
            require(self.owns(parent), "Foreign parent")
            children(parent, visit, 0)
        else:
            windows(visit, 0)
        return result

    def controls(self, parent):
        return [(hwnd, kind(hwnd), caption(hwnd)) for hwnd in self.handles(parent)]

    def click(self, hwnd):
        require(self.owns(hwnd) and visible(hwnd) and enabled(hwnd), "Invalid control")
        if kind(hwnd) == "Button":
            require(post(hwnd, 0xF5, 0, 0), "Button unavailable")  # BM_CLICK
        else:
            x, y = size(hwnd)
            point = (y // 2 << 16) | (x // 2)
            require(post(hwnd, 0x201, 1, point) and post(hwnd, 0x202, 0, point), "Panel unavailable")

    def startup(self):
        # Follow the single-choice startup rules of the 564G idle experiment.
        choices = {"welcome to TEMPLOT": "GO", "Templot5": "OK",
                   "no printer": "O K", "TEMPLOT5 program panel": "&trackpad"}
        last = None
        until = time.monotonic() + 45
        while time.monotonic() < until:
            time.sleep(.2)
            require(self.proc.poll() is None, "Early exit")
            views = [(h, window_title(h)) for h in self.handles()]
            pad = next((h for h, s in views if "trackpad :" in s and
                        "no mouse actions active" in s), None)
            if pad and foreground() == pad and "welcome to TEMPLOT" in self.trail:
                time.sleep(1.2)
                if foreground() == pad and enabled(pad):
                    self.pad = pad
                    self.stage = "trackpad"
                    return {"stage": self.stage, "startup": self.trail}
            for dialog, title in views:
                if title not in choices or (title == "TEMPLOT5 program panel" and not pad):
                    continue
                self.stage = title
                if last == (dialog, title):
                    break
                items = self.controls(dialog)
                buttons = [(h, s) for h, k, s in items if k == "Button"]
                if title == "Templot5":
                    hits = [h for h, s in buttons if s in ("OK", "&OK") and get_id(h) in (0, 1)]
                    if len(buttons) != 1:
                        break
                else:
                    hits = [h for h, k, s in items if s == choices[title]
                            and (k == "Button" or (title == "no printer" and k == "Window"))]
                if len(hits) == 1:
                    activate(dialog)
                    self.click(hits[0])
                    self.trail.append(title)
                    last = dialog, title
                break
        raise ValueError("Startup timeout at " + self.stage)

    @staticmethod
    def menu_items(menu):
        for i in range(menu_count(menu)):
            buf = ct.create_unicode_buffer(256)
            menu_text(menu, i, buf, len(buf), 0x400)  # MF_BYPOSITION
            label = buf.value.split("\t")[0].replace("&", "").lower()
            yield i, " ".join(label.split())

    def open_shove(self):
        menu = get_menu(self.pad)
        for i, title in self.menu_items(menu):
            if title != "real":
                continue
            sub = get_submenu(menu, i)
            for j, label in self.menu_items(sub):
                if label.rstrip(" .") == "shove timbers":
                    item = menu_id(sub, j)
                    require(0 < item < 65536, "Invalid menu command")
                    require(post(self.pad, 0x111, item, 0), "Menu dispatch failed")
                    return "Real menu"
        # Owner-drawn menus may have no native text. Send the documented
        # Shift+F10 shortcut to the focused control on this disposable desktop.
        require(self.owns(foreground()) and foreground() == self.pad, "Inactive pad")
        key_event(0x10, 0x2a, 0, 0)
        try:
            key_event(0x79, 0x44, 0, 0)
            key_event(0x79, 0x44, 2, 0)
        finally:
            key_event(0x10, 0x2a, 2, 0)
        return "Shift+F10"

    def select(self):
        require(self.pad and foreground() == self.pad, "Inactive pad")
        method = self.open_shove()
        # Lazarus embeds this tool window inside the pad. Only the
        # subsequent timber selector is a top-level modal dialog.
        def find_shove():
            return next((h for h in self.handles(self.pad)
                         if caption(h).startswith("shove timber / sleeper")), None)

        self.shove = wait_for(find_shove, "shove via " + method)
        time.sleep(.35)
        items = self.controls(self.shove)
        drops = [h for h, k, s in items if k == "Button" and not s and size(h)[1] > size(h)[0]]
        require(len(drops) == 1, f"Unexpected drop controls {len(drops)}")
        self.click(drops[0])
        dialog = wait_for(lambda: next((h for h in self.handles()
                         if caption(h).startswith("select timber")), None), "selector")
        time.sleep(.3)
        items = self.controls(dialog)
        combos = [h for h, k, _ in items if k in ("ComboBox", "LCLComboBox")]
        oks = [h for h, k, s in items if k == "Button" and s.replace(" ", "").replace("&", "") == "OK"]
        require(len(combos) == len(oks) == 1, f"Selector controls {len(combos)}/{len(oks)}")
        combo = combos[0]
        require(message(combo, 0x146) == 1 and message(combo, 0x149) == 3, "Wrong shove inventory")
        buf = ct.create_unicode_buffer(512)
        message(combo, 0x148, 0, ct.addressof(buf))
        require(buf.value == "E16" and message(combo, 0x14E) == 0, "Unexpected timber")
        require(caption(combo) == "E16", "Selection mismatch")
        self.click(oks[0])
        wait_for(lambda: enabled(self.shove) and "E16" in caption(self.shove), "select E16")
        time.sleep(.4)
        values = {}
        for _, _, label in self.controls(self.shove):
            match = re.match(r"(length|centre|twist)\s*:\s*\[?\s*(-?[0-9.]+)", label, re.I)
            if match:
                values[match[1].lower()] = float(match[2])
        return {"label": "E16", "values": values}

    def stop(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            self.proc.wait(timeout=10)
        self.proc = None

    def start(self):
        require(not self.proc, "Already started")
        folder = hosted()
        app = self.root / self.exe.removesuffix(".exe")
        app.mkdir()
        for name in ("BOX-FILES", "DXF-FILES", "SHAPE-FILES", "CUSTOM-3D-FILES",
                     "STL-FILES-RAW", "STL-FILES-FIXED", "IMAGE-FILES", "EMF-FILES",
                     "PDF-FILES", "SKETCHBOARD-FILES", "internal/dpi", "internal/dxf",
                     "internal/pre", "internal/hlp", "internal/fview", "internal/tile"):
            (app / name).mkdir(parents=True)
        exe = app / "templot_5.exe"
        for name, path in [(self.exe, exe), (self.box, app / "BOX-FILES/start.box")]:
            data = (folder / name).read_bytes()
            verify(name, data)
            path.write_bytes(data)
        if self.case in FORCED:
            require(self.probe, "Diagnostic-only case")
            (self.root / "reduced.flag").touch(exist_ok=False)
            if self.case in ("main", "far", "both"):
                (self.root / (self.case + ".flag")).touch(exist_ok=False)
        require(not (self.root / "seats.log").exists(), "Stale trace")
        self.proc = subprocess.Popen([str(exe)], cwd=app, stdin=subprocess.DEVNULL,
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                     creationflags=subprocess.CREATE_NEW_CONSOLE)
        return self.startup()

    def call(self, name, args):
        if name == "status":
            for item in (self.box, self.exe):
                verify(item, (hosted() / item).read_bytes())
            return {"sha256": PINS[self.exe], "box": PINS[self.box], "welcome_resource": "564g"}
        if name == "start":
            return self.start()
        if name == "stop":
            self.stop()
            return {"running": False}
        require(self.proc is not None and self.proc.poll() is None, "Templot is not running")
        if name == "inspect":
            return {"pad": self.owns(self.pad) and "trackpad :" in caption(self.pad),
                    "active": self.pad == foreground(), "stage": self.stage}
        if name == "export":
            from export_ui import export_files
            return export_files(self)
        if name == "shove":
            return self.select()
        if name == "seats":
            require(self.probe, "Standard build has no trace")
            path = self.root / "seats.log"
            wait_for(lambda: path.exists() and path.stat().st_size > 0, "trace")
            require(path.stat().st_size < 1024 * 1024, "Oversized trace")
            return {"trace": path.read_text(encoding="ascii")}
        raise ValueError("Unexpected tool")


if __name__ == "__main__":
    hosted()
    sys.path.insert(0, str(Path("mcp-source/tools").resolve()))
    import templot_mcp as mcp

    build, case, mode = sys.argv[1:]
    backend = Native(build, case, mode == "probe")
    mcp.Desktop = lambda: backend
    # Use the upstream MCP transport, protocol state, validation and tool dispatch.
    # Limit the native adapter to the fixed actions needed on this disposable runner.
    mcp.OPERATIONS = {key: (doc, {}, []) for key, doc in {
        "status": "Verify the pinned 564G executable and BOX file.",
        "start": "Open the selected BOX file on the hosted Windows desktop.",
        "inspect": "Check the application-owned trackpad.",
        "shove": "Select the sole E16 shove and read its dimensions.",
        "export": "Save COT DXF and raw STL, then press-fit 2D DXF on the test desktop.",
        "seats": "Read the isolated diagnostic trace.",
        "stop": "Stop this Templot process.",
    }.items()}
    mcp.main()
