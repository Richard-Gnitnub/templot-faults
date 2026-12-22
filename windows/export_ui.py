"""Fixed, application-owned 564G export actions on a disposable native desktop."""

import hashlib
from pathlib import Path
import time

from desktop import (activate, caption, enabled, foreground, get_id, key_event,
                     kind, message, post, size, wait_for, window_title)
from inputs import require

EXPORT_FORM = "export DXF / STL file ..."
CREATED = "DXF / STL file(s) created"


def export_paths(folder: Path):
    """Accept only two fresh DXFs and the STL with the matching 3D stem."""
    drawings = list(folder.glob("*.dxf"))
    meshes = list(folder.glob("*.stl"))
    require(len(drawings) == 2 and len(meshes) == 1, "Unexpected file count")
    stl, = meshes
    dxf3 = stl.with_suffix(".dxf")
    require(dxf3 in drawings, "Missing paired DXF")
    drawings.remove(dxf3)
    return {"dxf2": drawings[0], "dxf3": dxf3, "stl": stl}


def inventory(folder):
    result = {}
    for name, path in export_paths(folder).items():
        require(path.is_file() and not path.is_symlink() and path.parent == folder, "Invalid output")
        with path.open("rb") as stream:
            result[name] = hashlib.file_digest(stream, "sha256").hexdigest()
    return result


def mouse(hwnd, x, y):
    point = (y << 16) | x
    require(post(hwnd, 0x201, 1, point) and post(hwnd, 0x202, 0, point), "Control unavailable")


class Export:
    def __init__(self, desktop):
        self.app = desktop
        self.form = None
        self.stage = "start"

    def window(self, title, seconds=10):
        self.stage = title
        def find():
            require(self.app.proc.poll() is None, "Early exit")
            return next((h for h in self.app.handles() if window_title(h) == title), None)
        handle = wait_for(find, title, seconds)
        time.sleep(.3)
        return handle

    def control(self, parent, name, button=False):
        self.stage = name
        def find():
            matches = [h for h, k, text in self.app.controls(parent)
                       if text.replace("&", "").strip() == name and (not button or k == "Button")]
            require(len(matches) <= 1, "Ambiguous control " + name)
            return matches[0] if matches else None
        return wait_for(find, name)

    def alert(self, title, choice):
        dialog = self.window(title)
        self.app.click(self.control(dialog, choice))
        wait_for(lambda: dialog not in self.app.handles(), "close " + title)

    def shortcut(self, vk, scan, ctrl=False):
        self.stage = "trackpad shortcut"
        pad = self.app.pad
        require(self.app.owns(pad) and enabled(pad), "Disabled trackpad")
        activate(pad)
        wait_for(lambda: foreground() == pad, "active trackpad")
        if ctrl:
            key_event(0x11, 0x1D, 0, 0)
        try:
            key_event(vk, scan, 1, 0)
            key_event(vk, scan, 3, 0)
        finally:
            if ctrl:
                key_event(0x11, 0x1D, 2, 0)

    def radio(self, name):
        # The quick presets and dimension switch run in OnMouseUp.
        h = self.control(self.form, name, True)
        mouse(h, 7, size(h)[1] // 2)
        time.sleep(.25)

    def configure(self):
        # 564G separately requires a mouse-up on the quick intent, even
        # when Other is already checked. Hide the two other settings groups
        # so the intent radio has a unique name. Each choice opens settings.
        self.radio("other exports")
        self.acknowledge()
        self.app.click(self.control(self.form, "hide settings", True))
        self.control(self.form, "show settings", True)
        self.radio("other")
        self.acknowledge()
        self.control(self.form, "hide settings", True)

    def acknowledge(self):
        self.stage = "manual settings notice"
        def notice():
            for h in self.app.handles():
                if h in (self.form, self.app.pad):
                    continue
                buttons = [(w, text) for w, k, text in self.app.controls(h) if k == "Button"]
                if len(buttons) == 1 and buttons[0][1].replace("&", "") == "OK":
                    return buttons[0][0]
            return None
        self.app.click(wait_for(notice, self.stage))
        wait_for(lambda: enabled(self.form), "manual settings accepted")
        time.sleep(.25)

    def tab(self, index):
        self.stage = "mode tab" if index else "export tab"
        tabs = [h for h in self.app.handles(self.form) if kind(h) == "SysTabControl32"]
        require(len(tabs) == 1, "Missing export tabs")
        h = tabs[0]
        # Fixed 564G layout. Read back the selected tab and verify its controls.
        if message(h, 0x130B) != index:  # TCM_GETCURSEL
            mouse(h, round(size(h)[0] * (0.18 if index else 0.045)), 10)
            wait_for(lambda: message(h, 0x130B) == index, self.stage)
            time.sleep(.2)

    def write(self, dim):
        self.shortcut(0x22, 0x51, ctrl=True)  # Ctrl+Page Down
        self.form = self.window(EXPORT_FORM)
        if dim == 3:
            self.configure()
            self.radio("3D")
            self.radio("both")
        else:
            self.tab(2)
            self.radio("PRESS - fit PLUG-IN")
            self.tab(0)
            self.radio("2D")
        self.app.click(self.control(self.form, "export DXF / STL file"))
        self.alert("other exports", f"create other {dim}D file")
        prefix = "DXF / STL" if dim == 3 else "DXF"
        save = self.window(f"export {prefix} file ( in mm ) as ...", 20)
        button = self.control(save, "Save", True)
        require(get_id(button) == 1, "Unexpected save dialog")
        self.app.click(button)
        self.window(CREATED, 120)
        if dim == 3:
            self.alert(CREATED, "no mesh fixing here - will be fixed in slicer")
            wait_for(lambda: enabled(self.app.pad), "trackpad after 3D", 10)
            time.sleep(.6)

    def run(self):
        folder = self.app.root / self.app.exe.removesuffix(".exe") / "DXF-FILES"
        require(not any(folder.iterdir()), "Stale export")
        self.shortcut(0x2D, 0x52)  # Insert, store the control as background
        self.alert("store & background", "continue")
        self.write(3)
        require(len(list(folder.glob("*.dxf"))) == len(list(folder.glob("*.stl"))) == 1,
                "Missing 3D export")
        self.write(2)
        return inventory(folder)


def export_files(app):
    require(app.case in ("straight", "curve", "stub") and app.probe == (app.case == "stub"),
            "Unexpected export mode")
    task = Export(app)
    try:
        return task.run()
    except ValueError as error:
        # Keep telemetry to dialog titles, control classes and fixed UI labels.
        windows = [(kind(h), window_title(h)[:52]) for h in app.handles()]
        h = foreground()
        buttons = []
        if app.owns(h):
            buttons = [(k, caption(w)[:40]) for w in app.handles(h)
                       if (k := kind(w)) in ("Button", "SysTabControl32")][:32]
        raise ValueError(f"{task.stage} - {error}, windows {windows}, controls {buttons}") from None
