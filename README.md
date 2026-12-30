# Dibs

Can an agent work in one window while you keep typing in another, in the same Windows session?

**Experiment 01 · Who gets the next letter?**

This first test uses a scripted worker and two windows in separate processes. One holds your typing sample. The other creates a fresh challenge in a standard Windows edit control every round. Dibs reads that control, sends a reply directly to it and verifies the result. No global keyboard events, mouse movements or clipboard operations are needed.

## Try it on Windows

Use Windows 11 with Python 3.12 including Tk. No third-party packages or administrator access required. From the project folder run:

```powershell
py -3.12 dibs.py
```

1. Leave the worker visible for the first run. Click **Start** in the typing window.
2. Type the displayed sentence once over ten seconds. Keep the typing field focused. Press Esc to cancel.
3. Save the optional JSON report. Repeat with the worker covered, then on another Task View desktop. Move it **before** starting. If you already have a second physical or virtual monitor, try that separately.

The selected layout is self-reported. Dibs does not install a display driver or change your monitor settings. If you cancel during a pending worker response and Start stays disabled, reopen Dibs.

## Reading a result

- **Passed** requires 10 verified replies, an exact final sentence, printable key releases within the preceding second of at least two replies, and no detected focus loss.
- **Inconclusive** means the evidence was incomplete. A typo or finishing too quickly can cause this.
- **Interrupted** means the field lost focus, the test stopped or the target failed verification.

The report contains relative event times, counts, layout and verdict. Only type the test sentence. The app checks the text locally and excludes it from the report.

This measures a standard EDIT control. It does not prove that pixels stay fresh, that every transient focus change was detected, or that Chrome, Electron or ChatGPT's built-in controller can do the same. No AI client is connected yet.

## Checks

Run `python -m unittest -v` for portable scoring tests. On Windows, `python native.py` starts a disposable worker and checks process identity and ten cross-process replies. A headless run can have no foreground window. Human typing and desktop switching require a separate interactive run.

## Next experiment

Compare these results with a browser tab in an existing profile. Record whether progress continues while the window is out of sight. Report failures with Windows build, layout and counts, without personal text or screenshots.

[MIT](LICENSE)
