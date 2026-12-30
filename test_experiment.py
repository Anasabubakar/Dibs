import unittest
from experiment import Trial


class Scoring(unittest.TestCase):
    def complete(self, typing=True):
        t = Trial("Covered", start=0)
        for i in range(10):
            if typing:
                t.record("edit", i+.5)
            t.record("verified", i+1)
        return t

    def test_success(self):
        t = self.complete()
        self.assertEqual(t.report(True)["verdict"], "Passed")
        self.assertEqual(t.overlaps, 10)

    def test_no_typing(self):
        self.assertEqual(self.complete(False).report(True)["verdict"], "Inconclusive")

    def test_wrong_text(self):
        self.assertEqual(self.complete().report(False)["verdict"], "Inconclusive")

    def test_aborts_override_success(self):
        for kind in ("blur", "cancelled", "error"):
            t = self.complete()
            t.record(kind)
            self.assertEqual(t.report(True)["verdict"], "Interrupted")

    def test_partial(self):
        self.assertEqual(Trial("Visible").report(True)["verdict"], "Inconclusive")

    def test_old_edit_does_not_count(self):
        t = Trial("Visible", start=0)
        t.record("edit", 0)
        t.record("verified", 1.1)
        self.assertEqual(t.overlaps, 0)
