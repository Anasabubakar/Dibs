import hashlib
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from build import build, FILES, VERSION
from experiment import Trial


class Distribution(unittest.TestCase):
    def test_archive(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            first = build(root / "a")
            second = build(root / "b")
            self.assertEqual(first.read_bytes(), second.read_bytes())
            with ZipFile(first) as archive:
                self.assertIsNone(archive.testzip())
                self.assertCountEqual(archive.namelist(), ["Dibs/" + f for f in FILES])
                for script in ("dibs.py", "native.py", "experiment.py"):
                    compile(archive.read("Dibs/" + script), script, "exec")
                self.assertIn(b"py -3.12 dibs.py", archive.read("Dibs/Run Dibs.cmd"))
            expected = hashlib.sha256(first.read_bytes()).hexdigest()
            self.assertEqual((first.parent / "SHA256SUMS").read_text().split(), [expected, first.name])

    def test_version(self):
        self.assertRegex(VERSION, r"^\d+\.\d+\.\d+(-[a-z]+\.\d+)?$")
        self.assertIn(f"## v{VERSION}", Path("CHANGELOG.md").read_text(encoding="utf8"))


class ReportContract(unittest.TestCase):
    def test_minimal_fields(self):
        trial = Trial("Covered", start=0)
        trial.record("edit", 1)
        report = trial.report(False)
        self.assertEqual(set(report), {"verdict", "layout", "verified", "edits",
                                       "recent_edits", "focus_losses", "exact", "events"})
        self.assertEqual(report["events"], [{"ms": 1000, "event": "edit"}])
        with self.assertRaises(ValueError):
            trial.record("arbitrary text", 2)

    def test_edit_boundary(self):
        trial = Trial("Visible", start=0)
        trial.record("edit", 0)
        trial.record("verified", 1)
        self.assertEqual(trial.overlaps, 1)
        trial.record("verified", 1.001)
        self.assertEqual(trial.overlaps, 1)
