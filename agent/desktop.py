"""One time-limited desktop target. No file paths or window contents in tool output."""
from secrets import token_hex
from threading import Lock
from time import monotonic


class Draft:
    def __init__(self, backend, clock=monotonic):
        self.api = backend
        self.clock = clock
        self.lock = Lock()
        self.count = 0
        self.location = "unknown"
        self.stop("idle")

    def stop(self, reason):
        self.target = None
        self.expected = ""
        self.state = reason

    def prepare(self):
        with self.lock:
            self.stop("waiting")
            self.expected = "Dibs-" + token_hex(8)
            self.deadline = self.clock() + 180
            self.location = "unknown"
            self.count = 0
            return self.expected

    def check(self):
        if self.state in ("waiting", "armed") and self.clock() >= self.deadline:
            self.stop("expired")
        if self.target and self.api.foreground() == self.target[0]:
            self.stop("reclaimed")

    def watch(self, done):
        while not done.wait(0.05):
            with self.lock:
                self.check()

    def status(self):
        with self.lock:
            self.check()
            return f"{self.state} | {self.count} confirmed | last desktop {self.location}"

    def cancel(self):
        with self.lock:
            self.stop("cancelled")
            return self.state

    def append(self, text):
        with self.lock:
            self.check()
            if self.state not in ("waiting", "armed"):
                return "Rejected · " + self.state
            text = text.replace("\r\n", "\n").replace("\r", "\n")
            if not text.strip() or len(text) > 1000 or "\x00" in text:
                return "Rejected · supply 1–1000 plain text characters"
            try:
                if not self.target:
                    target = self.api.find(self.expected)
                    if self.api.foreground() == target[0]:
                        return "Rejected · switch away from Notepad first"
                    self.target = target
                    self.state = "armed"
                location = self.api.desktop(self.target[0])
                if self.location == "other" and location != "other":
                    self.stop("workspace changed")
                    return "Rejected · workspace changed"
                self.location = location
                self.check()
                if not self.target:
                    return "Rejected · " + self.state
                self.api.write(self.target, self.expected, text, self.count == 0)
                self.expected = ("" if self.count == 0 else self.expected) + text
                self.count += 1
                if self.count == 10:
                    self.stop("complete")
                return f"Confirmed {self.count} | desktop {location}"
            except (OSError, RuntimeError, ValueError):
                self.stop("verification failed")
                return "Stopped · inspect the window before retrying. An edit may have landed."
