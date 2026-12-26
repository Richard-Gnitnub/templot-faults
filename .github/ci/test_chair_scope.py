"""Exercise the actual scope command against disposable Git histories."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


COMMAND = Path(__file__).resolve().with_name("chair_scope.py")
REGISTER = "enhancements/sketchboard/file-register.csv"


class ChairScope(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.git("init", "-q")
        self.git("config", "user.name", "Scope test")
        self.git("config", "user.email", "scope@example.invalid")
        self.write("README.md", "before")
        self.write("chairs.py", "code")
        self.base = self.commit()

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, text=True).strip()

    def write(self, name, data="changed"):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(data)

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "fixture", "--no-gpg-sign", "--allow-empty")
        return self.git("rev-parse", "HEAD")

    def check_route(self, expected, base=None):
        result = subprocess.run(
            [sys.executable, "-I", COMMAND, self.base if base is None else base],
            cwd=self.root, capture_output=True, text=True, check=True,
        )
        self.assertEqual(result.stdout, f"docs_only={expected}\n")

    def test_documentation_and_provenance_register(self):
        for path in ("README.md", "FIX.md", "REDUCED.md", "docs/track/guide.md",
                     "enhancements/companion-doc-pdf-to-rvf.md",
                     "enhancements/sketchboard/requirements.md", REGISTER):
            self.write(path)
        self.commit()
        self.check_route("true")
        (self.root / "README.md").unlink()
        self.commit()
        self.check_route("true")

    def test_full_change_including_earlier_commits(self):
        self.write("chairs.py")
        previous = self.commit()
        self.write("README.md")
        self.commit()
        self.check_route("true", previous)
        self.check_route("false")

    def test_mixed_and_unknown_changes(self):
        for path in ("test_guard.py", "windows/inputs.py", "windows/pins.json",
                     "measurements.sha256", "positions.csv", "enhancements/data.csv",
                     "enhancements/sketchboard/file-register.csv.py", "docs/test.py",
                     ".github/workflows/e-timber.yml", ".github/ci/chair_scope.py",
                     "AGENTS.md", "windows/README.md", "docs/unusual\npath.md"):
            with self.subTest(path=path):
                self.git("reset", "--hard", self.base)
                self.write("README.md")
                self.write(path)
                self.commit()
                self.check_route("false")

    def test_renaming_code_to_documentation(self):
        (self.root / "chairs.py").replace(self.root / "FIX.md")
        self.commit()
        self.check_route("false")

    def test_fixture_after_many_documentation_paths(self):
        for number in range(301):
            self.write(f"docs/page-{number}.md")
        self.write("windows/crossover.csv")
        self.commit()
        self.check_route("false")

    def test_executable_and_symlink(self):
        path = self.root / "README.md"
        path.chmod(0o755)
        self.commit()
        self.check_route("false")
        path.unlink()
        path.symlink_to("chairs.py")
        self.commit()
        self.check_route("false")

    def test_empty_missing_or_diverged_base(self):
        self.commit()
        self.check_route("false")
        self.write("README.md")
        other = self.commit()
        self.git("reset", "--hard", self.base)
        self.write("FIX.md")
        self.commit()
        for base in ("", "0" * 40, "missing", other):
            with self.subTest(base=base):
                self.check_route("false", base)


if __name__ == "__main__":
    unittest.main()
