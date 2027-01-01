import unittest
from agent.bridge import Bridge


class PadTests(unittest.TestCase):
    def setUp(self):
        self.pad = Bridge()
        self.key = self.pad.prepare()

    def call(self, op):
        return self.pad.handle(self.key, "tab", op)

    def test_single_delivery(self):
        self.assertIn("Rejected", self.pad.send("before consent"))
        self.assertIsNone(self.pad.handle("wrong", "tab", "poll"))
        self.assertEqual(self.call("poll"), {"state": "armed"})
        self.assertIsNone(self.pad.handle(self.key, "other", "poll"))
        self.assertIsNone(self.call("ack"))
        for invalid in (" ", "a" * 2001, "\x00"):
            self.assertIn("Rejected", self.pad.send(invalid))
        self.assertEqual(self.pad.send("hello\r\nworld"), "queued")
        self.assertIn("Rejected", self.pad.send("overwrite"))
        self.assertEqual(self.call("poll"), {"text": "hello\nworld"})
        self.assertEqual(self.call("poll"), {"state": "dispatched"})
        self.assertEqual(self.call("ack"), {"state": "delivered"})
        self.assertIsNone(self.call("poll"))

    def test_cancel_expire_and_rotate(self):
        self.call("poll")
        self.pad.send("discard")
        self.call("stop")
        self.assertIsNone(self.call("poll"))
        self.assertEqual(self.pad.draft, "")
        self.key = self.pad.prepare()
        self.call("poll")
        self.pad.until = 0
        self.assertIsNone(self.call("poll"))
        self.assertEqual(self.pad.status(), "expired")
        self.key = self.pad.prepare()
        self.pad.prepare()
        self.assertIsNone(self.call("poll"))
