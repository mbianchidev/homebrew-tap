import contextlib
import io
from pathlib import Path
import subprocess
import tempfile
import unittest

from scripts.ci import changed_packages as CHANGED

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = ["Casks/killswitch.rb", "Casks/mock-app.rb", "Formula/mock-tool.rb", "Formula/sendbox.rb"]


class ChangedPackagesTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.git("init", "--quiet", "--initial-branch", "base")
        for path in PACKAGES + sorted(CHANGED.HARNESS) + sorted(CHANGED.PACKAGE_SCRIPTS):
            self.write(path, "original\n")
        self.write("audit_exceptions/mock.json", '{\n  "killswitch": "any",\n  "mock-app": "any"\n}\n')
        self.commit()

    def git(self, *arguments):
        subprocess.run(
            ("git", "-C", str(self.root), "-c", "user.name=mock", "-c", "user.email=mock@example.com",
             "-c", "commit.gpgsign=false", *arguments),
            check=True, stdout=subprocess.DEVNULL,
        )

    def write(self, path, text):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)

    def commit(self):
        self.git("add", "--all")
        self.git("commit", "--quiet", "--message", "mock")

    def changed(self):
        self.commit()
        return CHANGED.changed_packages(self.root, "HEAD^1")

    def test_only_changed_definitions_are_selected(self):
        self.write("Casks/mock-app.rb", "updated\n")
        self.write("Formula/new-tool.rb", "added\n")
        self.assertEqual(self.changed(), ["Casks/mock-app.rb", "Formula/new-tool.rb"])

    def test_removed_and_renamed_definitions(self):
        (self.root / "Formula/sendbox.rb").unlink()
        (self.root / "Formula/mock-tool.rb").rename(self.root / "Formula/renamed-tool.rb")
        self.assertEqual(self.changed(), ["Formula/renamed-tool.rb"])

    def test_unrelated_changes_select_nothing(self):
        self.write("tests/test_mock.py", "updated\n")
        self.write("scripts/ci/changed_packages.py", "updated\n")
        self.assertEqual(self.changed(), [])

    def test_package_script_selects_its_package(self):
        for script, package in CHANGED.PACKAGE_SCRIPTS.items():
            with self.subTest(script=script):
                self.write(script, "updated\n")
                self.assertEqual(self.changed(), [package])

    def test_audit_exception_selects_its_package(self):
        self.write("audit_exceptions/mock.json", '{\n  "killswitch": "any",\n  "mock-app": "all"\n}\n')
        self.assertEqual(self.changed(), ["Casks/mock-app.rb"])

    def test_shared_harness_selects_every_package(self):
        for path in sorted(CHANGED.HARNESS):
            with self.subTest(path=path):
                self.write(path, "updated\n")
                self.assertEqual(self.changed(), PACKAGES)

    def test_pull_request_merge_commit_ignores_base_changes(self):
        self.git("checkout", "--quiet", "-b", "feature")
        self.write("Casks/mock-app.rb", "updated\n")
        self.commit()
        self.git("checkout", "--quiet", "base")
        self.write("Formula/mock-tool.rb", "changed on base\n")
        self.commit()
        self.git("merge", "--quiet", "--no-ff", "--no-edit", "feature")
        self.assertEqual(CHANGED.changed_packages(self.root, "HEAD^1"), ["Casks/mock-app.rb"])

    def test_missing_base_fails(self):
        with contextlib.redirect_stderr(io.StringIO()) as errors, contextlib.chdir(self.root):
            self.assertEqual(CHANGED.main(["--base", "missing-revision"]), 1)
        self.assertIn("missing-revision", errors.getvalue())

    def test_mapped_files_exist(self):
        for path in CHANGED.HARNESS | CHANGED.PACKAGE_SCRIPTS.keys() | set(CHANGED.PACKAGE_SCRIPTS.values()):
            self.assertTrue((ROOT / path).is_file(), path)


if __name__ == "__main__":
    unittest.main()
