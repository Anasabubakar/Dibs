"""Exercise the actual Tk callbacks without a display or a Windows worker."""
import sys
import unittest
from unittest.mock import Mock, patch

import dibs


class RestartTests(unittest.TestCase):
    def run_scenario(self, interrupt, reply="ready", expired=False):
        pipe = Mock()
        pipe.poll.side_effect = [True, False, False, True]
        pipe.recv.side_effect = [123, reply]
        native = Mock()
        buttons = {}
        queue = []

        def button(parent, *, text, command, state):
            widget = Mock()
            buttons[text] = (widget, command)
            return widget

        def run():
            start, begin = buttons["Start"]
            begin()
            queue.pop(0)()  # Send a challenge. The worker hasn't replied.
            if interrupt == "stop":
                buttons["Stop"][1]()
            else:
                tk.Entry.return_value.bind.call_args_list[0].args[1](None)
            start.config.assert_called_with(state="disabled")
            queue.pop(0)()  # The previous trial's scheduled tick must be inert.
            self.assertTrue(queue, "Missing cleanup for outstanding worker reply")
            if expired:
                clock.return_value = 3
            queue.pop(0)()
            start.config.assert_called_with(state="disabled")
            if not expired:
                queue.pop(0)()
            native.roundtrip.assert_not_called()
            if expired or reply != "ready":
                start.config.assert_called_with(state="disabled")
                self.assertFalse(queue)
                return
            start.config.assert_called_with(state="normal")
            self.assertEqual(pipe.recv.call_count, 2)
            begin()
            pipe.poll.side_effect = [True]
            pipe.recv.side_effect = ["ready"]
            queue.pop(0)()
            native.roundtrip.assert_called_once()
            self.assertEqual(pipe.send.call_count, 2)

        with patch.dict(sys.modules, {"native": native}), patch.object(
            dibs, "sys", platform="win32"
        ), patch.object(dibs, "Pipe", return_value=(pipe, Mock())), patch.object(
            dibs, "Process"
        ), patch.object(dibs, "tk") as tk, patch.object(
            dibs, "ttk"
        ) as ttk, patch.object(dibs, "monotonic", return_value=0) as clock:
            ttk.Button.side_effect = button
            root = tk.Tk.return_value
            root.after.side_effect = lambda delay, callback: queue.append(callback)
            root.mainloop.side_effect = run
            dibs.main()

    def test_stop_then_restart(self):
        self.run_scenario("stop")

    def test_focus_loss_then_restart(self):
        self.run_scenario("blur")

    def test_unexpected_reply_blocks_restart(self):
        self.run_scenario("stop", reply="invalid")

    def test_timeout_stops_polling(self):
        self.run_scenario("stop", expired=True)
