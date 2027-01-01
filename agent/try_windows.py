"""Interactive Task View trial. No MCP client or external Python packages needed."""
import tkinter as tk
from time import monotonic
from tkinter import ttk

import notepad_win
from desktop import Draft

SAMPLE = "I can keep typing while my other window works."


def main():
    app = tk.Tk()
    app.title("Dibs / Windows")
    panel = ttk.Frame(app, padding=22)
    panel.pack()
    draft = Draft(notepad_win)
    marker = tk.StringVar()
    summary = tk.StringVar()
    active = False
    timer = None
    recent = 0
    overlaps = 0
    other = 0

    def label(text):
        ttk.Label(panel, text=text, wraplength=490).pack(anchor="w", pady=5)

    label("DIBS   /   06     •     Two desktops")
    label("Copy the entire marker into a new blank Notepad window. No extra spaces or newline.")
    code = ttk.Entry(panel, width=34, state="readonly", textvariable=marker)
    code.pack(anchor="w")
    label("Move Notepad to Desktop 2 with Win+Tab. Come back here on Desktop 1. "
          "Press Start and type this sentence over ten seconds.")
    label(SAMPLE)
    entry = ttk.Entry(panel, width=56, state="disabled")
    entry.pack(pady=8)

    def reset():
        marker.set(draft.prepare())
        summary.set("Marker valid for three minutes. Esc stops the test.")
        code.selection_range(0, "end")
        code.focus_set()
        start.config(state="normal")

    def finish(reason):
        nonlocal active
        if timer is not None:
            app.after_cancel(timer)
        if not active:
            return
        active = False
        draft.cancel()
        exact = entry.get() == SAMPLE
        entry.config(state="disabled")
        reset_button.config(state="normal")
        summary.set(f"{reason}\n{draft.count}/10 confirmed · {other} on another desktop · "
                    f"{overlaps} near a key release\nExact sentence: {exact}. "
                    "Use a fresh blank window for another run.")

    def step():
        nonlocal other, overlaps, timer
        timer = None
        if not active:
            return
        if app.focus_get() != entry:
            return finish("Interrupted · typing focus changed")
        result = draft.append(f"Dibs line {draft.count + 1}\n")
        if not result.startswith("Confirmed"):
            return finish(result)
        other += int(draft.location == "other")
        overlaps += int(monotonic() - recent < 1)
        summary.set(result)
        if draft.count < 10:
            timer = app.after(1000, step)
        else:
            finish("Finished · last desktop " + draft.location)

    def begin():
        nonlocal active, recent, overlaps, other, timer
        recent, overlaps, other = float("-inf"), 0, 0
        entry.config(state="normal")
        entry.delete(0, "end")
        entry.focus_set()
        active = True
        start.config(state="disabled")
        reset_button.config(state="disabled")
        summary.set("Keep typing…")
        timer = app.after(1000, step)

    def key(event):
        nonlocal recent
        if active and event.char and event.char.isprintable():
            recent = monotonic()

    entry.bind("<KeyRelease>", key)
    entry.bind("<FocusOut>", lambda _: finish("Interrupted · typing focus changed"))
    app.bind("<Escape>", lambda _: finish("Stopped"))
    ttk.Label(panel, textvariable=summary, wraplength=490).pack(anchor="w", pady=8)
    start = ttk.Button(panel, text="Start", command=begin)
    start.pack(side="left")
    reset_button = ttk.Button(panel, text="New marker", command=reset)
    reset_button.pack(side="left")
    reset()
    app.mainloop()


if __name__ == "__main__":
    main()
