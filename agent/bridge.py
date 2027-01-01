"""Single-use, loopback-only delivery for the Dibs scratchpad."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from secrets import token_urlsafe
from threading import Lock
from time import monotonic

PAD = Path(__file__).with_name("pad.html").read_bytes()


CONNECT = Path(__file__).with_name("connect.html").read_bytes()


class Bridge:
    def __init__(self):
        self.lock = Lock()
        self.key = ""
        self.state = "idle"
        self.draft = ""
        self.until = 0

    def prepare(self, live=False):
        with self.lock:
            self.live = live
            self.count = 0
            self.key = token_urlsafe(32)
            self.state = "waiting"
            self.client = None
            self.until = monotonic() + 120
            self.draft = ""
            return self.key

    def expire(self):
        if self.key and monotonic() >= self.until:
            self.finish("expired")

    def finish(self, state):
        self.state = state
        self.draft = self.key = ""

    def status(self):
        with self.lock:
            self.expire()
            return self.state

    def progress(self):
        with self.lock:
            self.expire()
            return f"{self.state} ({getattr(self, 'count', 0)} confirmed)"

    def send(self, text, operation=None):
        with self.lock:
            self.expire()
            if self.state != "armed":
                return "Rejected. Pad state is " + self.state
            if self.live != (operation is not None) or operation not in (None, "append", "replace"):
                return "Rejected. Wrong session or operation."
            self.operation = operation
            if not text.strip() or len(text) > 2000 or "\x00" in text:
                return "Rejected. Supply 1–2000 characters of plain text."
            self.draft = text.replace("\r\n", "\n").replace("\r", "\n")
            self.state = "queued"
            return self.state

    def handle(self, key, client, op):
        with self.lock:
            self.expire()
            if not self.key or key != self.key or not client or len(client) > 64:
                return None
            if self.client is None and op == "poll":
                self.client = client
                self.state = "armed"
            if self.client != client:
                return None
            if op == "stop":
                self.finish("stopped")
            elif op == "ack" and self.state == "dispatched":
                self.count += 1
                if self.live and self.count < 10:
                    self.state = "armed"
                else:
                    self.finish("delivered")
            elif op == "poll" and self.state == "queued":
                self.state = "dispatched"
                draft, self.draft = self.draft, ""
                if self.live:
                    return {"text": draft, "operation": self.operation, "number": self.count + 1}
                return {"text": draft}
            elif op != "poll":
                return None
            return {"state": self.state}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.headers.get("Host") != self.server.host:
            return self.send_error(403)
        if self.path.partition("?")[0] == "/connect.html":
            return self.reply(CONNECT, "text/html; charset=utf-8")
        if self.path.partition("?")[0] == "/agent.html":
            return self.reply(PAD, "text/html; charset=utf-8")
        if self.path not in ("/poll", "/stop", "/ack"):
            return self.send_error(404)
        result = self.server.bridge.handle(
            self.headers.get("X-Dibs-Key"), self.headers.get("X-Dibs-Client"), self.path[1:])
        if result is None:
            return self.send_error(403)
        self.reply(json.dumps(result).encode(), "application/json")

    def reply(self, data, mime):
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy",
                         "default-src 'none'; style-src 'unsafe-inline'; connect-src 'self'; "
                         "frame-ancestors 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(data)


def make_server():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.host = f"127.0.0.1:{server.server_port}"
    server.bridge = Bridge()
    return server
