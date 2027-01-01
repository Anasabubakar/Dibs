import unittest
from unittest.mock import Mock

from agent.desktop import Draft


class DraftTests(unittest.TestCase):
    def setUp(self):
        self.api = Mock()
        self.api.find.return_value = (10, 11, 12)
        self.api.foreground.return_value = 20
        self.api.desktop.return_value = "other"
        self.now = 0
        self.session = Draft(self.api, lambda: self.now)
        self.marker = self.session.prepare()

    def test_marker_then_append(self):
        self.session.append("one\r\n")
        self.api.write.assert_called_once_with((10, 11, 12), self.marker, "one\n", True)
        self.session.append("two")
        self.api.write.assert_called_with((10, 11, 12), "one\n", "two", False)
        self.api.find.assert_called_once()
        self.assertNotIn("one", self.session.status())

    def test_user_return_revokes_selection(self):
        self.api.foreground.return_value = 10
        self.assertIn("Rejected", self.session.append("blocked"))
        self.api.foreground.return_value = 20
        self.session.append("allowed")
        self.api.foreground.return_value = 10
        self.assertIn("reclaimed", self.session.status())
        self.api.foreground.return_value = 20
        self.session.append("blocked")
        self.api.write.assert_called_once()

    def test_workspace_return(self):
        self.session.append("a")
        self.api.desktop.return_value = "current"
        self.assertIn("workspace changed", self.session.append("b"))
        self.api.write.assert_called_once()

    def test_expiration_and_cancel(self):
        self.now = 180
        self.assertIn("expired", self.session.append("late"))
        self.session.prepare()
        self.session.cancel()
        self.session.append("late")
        self.api.write.assert_not_called()

    def test_failed_edit_is_never_retried(self):
        self.api.write.side_effect = RuntimeError("target changed")
        self.session.append("text")
        self.session.append("text")
        self.api.write.assert_called_once()
        self.assertIn("0 confirmed", self.session.status())

    def test_limits(self):
        for bad in ("", "x" * 1001, "a\x00b"):
            self.assertIn("Rejected", self.session.append(bad))
        for _ in range(11):
            self.session.append("text")
        self.assertEqual(self.api.write.call_count, 10)
        self.assertIn("complete", self.session.status())
