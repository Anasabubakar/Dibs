"""Scoring for Dibs' two-window experiment. No keyboard hooks or text logs."""
from dataclasses import dataclass, field
from time import monotonic

SAMPLE = "I call dibs on my keyboard."
ROUNDS = 10


@dataclass
class Trial:
    layout: str
    start: float = field(default_factory=monotonic)
    events: list = field(default_factory=list)
    rounds: int = 0
    edits: int = 0
    overlaps: int = 0
    losses: int = 0
    failed: bool = False
    last_edit: float = float("-inf")

    def record(self, kind, now=None):
        now = monotonic() if now is None else now
        if kind == "edit":
            self.edits += 1
            self.last_edit = now
        elif kind == "blur":
            self.losses += 1
        elif kind == "verified":
            self.rounds += 1
            if 0 <= now - self.last_edit <= 1:
                self.overlaps += 1
        elif kind in ("error", "cancelled"):
            self.failed = True
        else:
            raise ValueError(kind)
        self.events.append({"ms": round((now - self.start)*1000), "event": kind})

    def report(self, exact):
        if self.failed or self.losses:
            verdict = "Interrupted"
        elif self.rounds != ROUNDS or not exact or self.overlaps < 2:
            verdict = "Inconclusive"
        else:
            verdict = "Passed"
        return dict(verdict=verdict, layout=self.layout, verified=self.rounds,
                    edits=self.edits, recent_edits=self.overlaps,
                    focus_losses=self.losses, exact=exact, events=self.events.copy())
