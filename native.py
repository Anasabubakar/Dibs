"""Windows only. Operate exclusively on the disposable EDIT created by our child."""
import ctypes as c
from ctypes import wintypes as w
from secrets import token_hex

user = c.WinDLL("user32", use_last_error=True)
HWND = w.HWND


def bind(name, result, *args):
    fn = getattr(user, name)
    fn.restype, fn.argtypes = result, args
    return fn


create = bind("CreateWindowExW", HWND, w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD,
              c.c_int, c.c_int, c.c_int, c.c_int, HWND, w.HMENU, w.HINSTANCE, c.c_void_p)
owner = bind("GetWindowThreadProcessId", w.DWORD, HWND, c.POINTER(w.DWORD))
classname = bind("GetClassNameW", c.c_int, HWND, w.LPWSTR, c.c_int)
send = bind("SendMessageTimeoutW", c.c_ssize_t, HWND, w.UINT, c.c_size_t,
            c.c_void_p, w.UINT, w.UINT, c.POINTER(c.c_size_t))
foreground = bind("GetForegroundWindow", HWND)
message = bind("SendMessageW", c.c_ssize_t, HWND, w.UINT, c.c_size_t, c.c_void_p)
WM_SETTEXT, WM_GETTEXT = 12, 13


def transfer(hwnd, pid, action, text=""):
    actual = w.DWORD()
    name = c.create_unicode_buffer(32)
    if not owner(hwnd, c.byref(actual)) or actual.value != pid:
        raise RuntimeError("The target process changed.")
    if not classname(hwnd, name, len(name)) or name.value.lower() != "edit":
        raise RuntimeError("The target control changed.")
    buf = c.create_unicode_buffer(text, 64)
    result = c.c_size_t()
    if not send(hwnd, action, len(buf) if action == WM_GETTEXT else 0,
                c.cast(buf, c.c_void_p), 0x22, 400, c.byref(result)):
        raise RuntimeError("Target closed or timed out.")
    if action == WM_SETTEXT and not result.value:
        raise RuntimeError("The target rejected the write.")
    return buf.value


def roundtrip(hwnd, pid, *, interactive=True):
    before = foreground()
    token = transfer(hwnd, pid, WM_GETTEXT)
    if not token.startswith("read-") or len(token) != 13:
        raise RuntimeError("No fresh challenge.")
    answer = "done-" + token[5:]
    transfer(hwnd, pid, WM_SETTEXT, answer)
    if transfer(hwnd, pid, WM_GETTEXT) != answer:
        raise RuntimeError("Read-back mismatch.")
    if (interactive and not before) or foreground() != before:
        raise RuntimeError("Foreground window changed.")


def target(pipe):
    import tkinter as tk
    root = tk.Tk()
    root.title("Dibs  /  Worker")
    root.geometry("390x245+40+95")
    root.configure(bg="#172e2b")
    tk.Label(root, text="02   /   WORKER", fg="#b8f594", bg="#172e2b",
             font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=24, pady=(22, 6))
    status = tk.Label(root, text="Waiting for you", fg="white", bg="#172e2b",
                      font=("Segoe UI", 18, "bold"))
    status.pack(anchor="w", padx=24)
    root.update_idletasks()
    # WS_CHILD | WS_VISIBLE | ES_READONLY. A genuine Win32 edit control.
    hwnd = create(0x200, "EDIT", "", 0x50000800, 24, 108, 340, 32,
                  root.winfo_id(), None, None, None)
    if not hwnd:
        raise c.WinError(c.get_last_error())
    tk.Label(root, text="Move this window before starting the test.",
             fg="#d0ddd9", bg="#172e2b", font=("Segoe UI", 10)).place(x=22, y=165)
    pipe.send(hwnd)

    def poll():
        try:
            if pipe.poll():
                op, index = pipe.recv()
                if op == "stop":
                    root.destroy()
                    return
                token = "read-" + token_hex(4)
                if not message(hwnd, WM_SETTEXT, 0, c.cast(c.c_wchar_p(token), c.c_void_p)):
                    raise RuntimeError("Challenge setup failed.")
                status.config(text=f"Round {index}  /  10")
                pipe.send("ready")
        except (EOFError, OSError):
            root.destroy()
            return
        root.after(20, poll)

    poll()
    root.mainloop()


def smoke():
    from multiprocessing import Pipe, Process
    parent, child = Pipe()
    proc = Process(target=target, args=(child,))
    proc.start()
    child.close()
    try:
        if not parent.poll(12):
            raise RuntimeError("No target window")
        hwnd = parent.recv()
        try:
            transfer(hwnd, proc.pid + 1, WM_GETTEXT)
        except RuntimeError:
            pass
        else:
            raise AssertionError("Wrong PID accepted")
        for i in range(10):
            parent.send(("challenge", i+1))
            if not parent.poll(3) or parent.recv() != "ready":
                raise RuntimeError("No challenge")
            roundtrip(hwnd, proc.pid, interactive=False)
        print("10 cross-process writes verified. No human typing tested.")
    finally:
        parent.close()
        proc.join(2)
        if proc.is_alive():
            proc.terminate()


if __name__ == "__main__":
    smoke()
