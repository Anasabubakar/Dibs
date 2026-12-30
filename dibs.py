"""Dibs • one typing window and a separate native target."""
import json
import sys
from multiprocessing import Pipe, Process
from time import monotonic
import tkinter as tk
from tkinter import filedialog, ttk

from experiment import Trial, SAMPLE, ROUNDS


def main():
    if sys.platform != "win32":
        sys.exit("Dibs needs Windows and Python with Tk. Run python -m unittest for scoring tests.")
    from native import target, roundtrip
    pipe, child = Pipe()
    proc = Process(target=target, args=(child,), daemon=True)
    proc.start()
    child.close()
    root = tk.Tk()
    root.title("Dibs   /   Typing test")
    root.geometry("+470+95")
    root.configure(bg="#f6f6ef", padx=26, pady=22)
    trial = result = hwnd = None
    waiting = False
    deadline = 0

    def label(text, size=11, bold=False):
        widget = tk.Label(root, text=text, bg="#f6f6ef", fg="#18312b",
                          font=("Segoe UI", size, "bold" if bold else "normal"))
        widget.pack(anchor="w", pady=4)
        return widget

    label("01   /   DIBS", 11, True)
    label("Who gets the next letter?", 20, True)
    label("Place the worker window, then select its layout.")
    layout = ttk.Combobox(root, state="readonly", width=32, values=(
        "Visible", "Covered", "Other Task View desktop", "Second physical monitor",
        "Extended virtual monitor", "Minimized"))
    layout.current(0)
    layout.pack(anchor="w", pady=7)
    label("Press Start and type this once over about 10 seconds.")
    label(SAMPLE, 15, True)
    entry = tk.Entry(root, width=38, font=("Consolas", 14), state="disabled")
    entry.pack(fill="x", pady=8, ipady=5)
    progress = ttk.Progressbar(root, maximum=ROUNDS)
    progress.pack(fill="x", pady=8)
    status = label("Opening the worker…")
    buttons = tk.Frame(root, bg="#f6f6ef")
    buttons.pack(fill="x", pady=(12, 0))

    def discard_reply():
        """Drain the single outstanding challenge before allowing another run."""
        nonlocal waiting
        try:
            if not proc.is_alive() or monotonic() >= deadline:
                raise RuntimeError
            if not pipe.poll():
                root.after(25, discard_reply)
                return
            if pipe.recv() != "ready":
                raise RuntimeError
        except (RuntimeError, OSError, EOFError):
            status.config(text="Worker unavailable. Restart Dibs.")
            return
        waiting = False
        start.config(state="normal")

    def finish(reason="", kind=None):
        nonlocal trial, result
        if kind:
            trial.record(kind)
        result = trial.report(entry.get() == SAMPLE)
        trial = None
        entry.config(state="disabled")
        layout.config(state="readonly")
        start.config(state="disabled" if waiting or not proc.is_alive() else "normal")
        stop.config(state="disabled")
        save.config(state="normal")
        if not reason and result["verdict"] == "Inconclusive":
            reason = "Check spelling and type throughout the run."
        status.config(text=f"{result['verdict']} · {result['verified']}/10 verified\n{reason}")

        if waiting and kind in ("cancelled", "blur"):
            root.after(25, discard_reply)

    def tick():
        nonlocal waiting, deadline
        if trial is None:
            return
        try:
            if not proc.is_alive():
                raise RuntimeError("Worker closed. Restart Dibs.")
            if not waiting:
                pipe.send(("challenge", trial.rounds+1))
                waiting = True
                deadline = monotonic() + 2
            if not pipe.poll():
                if monotonic() > deadline:
                    raise RuntimeError("Worker timeout. Restart Dibs.")
                root.after(25, trial.callback)
                return
            if pipe.recv() != "ready":
                raise RuntimeError("Unexpected worker response.")
            waiting = False
            roundtrip(hwnd, proc.pid)
            trial.record("verified")
            progress["value"] = trial.rounds
            if trial.rounds == ROUNDS:
                finish()
            else:
                root.after(1000, trial.callback)
        except (RuntimeError, OSError, EOFError) as exc:
            finish(str(exc) or "Worker unavailable.", "error")

    def begin():
        nonlocal trial
        if waiting or trial is not None:
            return
        entry.config(state="normal")
        entry.delete(0, "end")
        entry.focus_set()
        start.config(state="disabled")
        stop.config(state="normal")
        save.config(state="disabled")
        layout.config(state="disabled")
        progress["value"] = 0
        status.config(text="Keep typing here. Esc stops the test.")
        trial = Trial(layout.get())
        current = trial
        def step():
            if trial is current:
                tick()
        current.callback = step
        root.after(1000, step)

    def cancel(event=None):
        if trial:
            finish("Stopped by user.", "cancelled")

    def lost(event):
        if trial:
            finish("Typing field lost focus.", "blur")

    def export():
        path = filedialog.asksaveasfilename(defaultextension=".json",
                                            initialfile="dibs-result.json")
        if path:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(result, f, indent=2)

    def ready():
        nonlocal hwnd
        if pipe.poll():
            try:
                hwnd = pipe.recv()
            except EOFError:
                status.config(text="Worker failed to start.")
                return
            status.config(text="Ready")
            start.config(state="normal")
        elif proc.is_alive():
            root.after(100, ready)
        else:
            status.config(text="Worker unavailable.")

    entry.bind("<FocusOut>", lost)
    entry.bind("<KeyRelease>", lambda e: trial.record("edit") if trial and e.char.isprintable() and e.char else None)
    root.bind("<Escape>", cancel)
    start, stop, save = [ttk.Button(buttons, text=name, command=fn, state="disabled")
                         for name, fn in [("Start", begin), ("Stop", cancel), ("Save report", export)]]
    for button in (start, stop, save):
        button.pack(side="left", padx=3)
    ready()
    try:
        root.mainloop()
    finally:
        pipe.close()
        proc.join(1)
        if proc.is_alive():
            proc.terminate()


if __name__ == "__main__":
    main()
