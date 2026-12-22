"""Private 564G test inputs, limited to a GitHub-hosted Windows job."""

import hashlib
import http.client
import io
import json
import os
import sys
from pathlib import Path
from urllib.parse import urlsplit
from zipfile import ZipFile

PINS = json.loads(Path(__file__).with_name("stub_pins.json").read_text())
PINS["original.exe"] = json.loads(Path(__file__).with_name("pins.json").read_text())["old.exe"]
ARCHIVE = "10e65c7c1f7d8af9148b2761f8a8f5fb0dcfe9f9b4ebdd98c67a8f2527c638cd"
HOST = "release-assets.githubusercontent.com"
PREFIX = "/github-production-release-asset/1507658265/"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def hosted():
    require(sys.platform == "win32" and os.getenv("GITHUB_ACTIONS") == "true"
            and os.getenv("NATIVE_RUNNER") == "github-hosted"
            and os.getenv("GITHUB_REPOSITORY") == "Richard-Gnitnub/templot-faults",
            "Use the dedicated Windows Actions job")
    return Path(os.environ["RUNNER_TEMP"]) / "verified-564g"


def verify(name, data):
    require(hashlib.sha256(data).hexdigest() == PINS[name], "Unexpected input digest")
    if name.endswith(".exe"):
        require(b"version  564g               August  2026" in data, "Wrong welcome resource")


def fetch(url):
    # Never pass a signed link in a command argument, log or child environment.
    try:
        link = urlsplit(url)
        if not (link.scheme == "https" and link.netloc == HOST and link.query
                and link.path.startswith(PREFIX) and not link.fragment):
            raise ValueError
        connection = http.client.HTTPSConnection(HOST, timeout=45)
        try:
            connection.request("GET", link.path + "?" + link.query)
            response = connection.getresponse()
            if response.status != 200:
                raise ValueError
            data = response.read(24_908_390)
        finally:
            connection.close()
    except (ValueError, OSError, http.client.HTTPException):
        raise ValueError("Missing or expired temporary 564G input") from None
    require(hashlib.sha256(data).hexdigest() == ARCHIVE, "Wrong package")
    return data


def unpack(data, folder):
    require(hashlib.sha256(data).hexdigest() == ARCHIVE, "Wrong package")
    with ZipFile(io.BytesIO(data)) as archive:
        require(sorted(archive.namelist()) == sorted(PINS), "Wrong inventory")
        folder.mkdir()
        for name in PINS:
            content = archive.read(name)
            verify(name, content)
            (folder / name).write_bytes(content)


if __name__ == "__main__":
    target = hosted()
    unpack(fetch(os.environ.pop("TEMPLOT_URL", "")), target)
    print("Verified all 564G builds and test layouts", ARCHIVE)
