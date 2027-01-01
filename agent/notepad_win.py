"""Targeted Win32 operations for a single disposable Notepad document."""
import ctypes as c
from ctypes import wintypes as w
from pathlib import PureWindowsPath
from uuid import UUID

user = c.WinDLL("user32", use_last_error=True)
kernel = c.WinDLL("kernel32", use_last_error=True)
callback = c.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)


def bind(lib, name, result, *args):
    proc = getattr(lib, name)
    proc.restype, proc.argtypes = result, args
    return proc


foreground = bind(user, "GetForegroundWindow", w.HWND)
pid_of = bind(user, "GetWindowThreadProcessId", w.DWORD, w.HWND, c.POINTER(w.DWORD))
class_of = bind(user, "GetClassNameW", c.c_int, w.HWND, w.LPWSTR, c.c_int)
enum = bind(user, "EnumWindows", w.BOOL, callback, w.LPARAM)
children = bind(user, "EnumChildWindows", w.BOOL, w.HWND, callback, w.LPARAM)
send = bind(user, "SendMessageTimeoutW", c.c_ssize_t, w.HWND, w.UINT, c.c_size_t,
            c.c_void_p, w.UINT, w.UINT, c.POINTER(c.c_size_t))
open_proc = bind(kernel, "OpenProcess", w.HANDLE, w.DWORD, w.BOOL, w.DWORD)
image = bind(kernel, "QueryFullProcessImageNameW", w.BOOL, w.HANDLE, w.DWORD,
             w.LPWSTR, c.POINTER(w.DWORD))
close = bind(kernel, "CloseHandle", w.BOOL, w.HANDLE)


def pid(hwnd):
    result = w.DWORD()
    pid_of(hwnd, c.byref(result))
    return result.value


def kind(hwnd):
    buf = c.create_unicode_buffer(128)
    class_of(hwnd, buf, len(buf))
    return buf.value.lower()


def notepad(process):
    handle = open_proc(0x1000, False, process)
    if not handle:
        return False
    try:
        path = c.create_unicode_buffer(1024)
        size = w.DWORD(len(path))
        return bool(image(handle, 0, path, c.byref(size))) and (
            PureWindowsPath(path.value).name.lower() == "notepad.exe")
    finally:
        close(handle)


def windows(parent=None):
    items = []

    @callback
    def collect(hwnd, _):
        items.append(hwnd)
        return True

    if parent is None:
        enum(collect, 0)
    else:
        children(parent, collect, 0)
    return items


def editors(root):
    return [hwnd for hwnd in windows(root) if kind(hwnd) in ("edit", "richeditd2dpt")]


def message(hwnd, op, arg=0, data=None):
    result = c.c_size_t()
    if not send(hwnd, op, arg, data, 0x22, 350, c.byref(result)):
        raise RuntimeError("Notepad did not respond")
    return result.value


def matches(hwnd, expected):
    units = len(expected.encode("utf-16-le")) // 2
    # RichEdit can count CRLF differently. Always leave room to detect a suffix.
    size = message(hwnd, 14)
    if size < units - expected.count("\n") or size > units + expected.count("\n"):
        return False
    buf = c.create_unicode_buffer(units + 3)
    message(hwnd, 13, len(buf), c.cast(buf, c.c_void_p))
    return buf.value.replace("\r\n", "\n").replace("\r", "\n") == expected


def find(marker):
    candidates = []
    for root in windows():
        if kind(root) != "notepad" or not notepad(pid(root)):
            continue
        fields = editors(root)
        if len(fields) == 1 and pid(fields[0]) == pid(root) and matches(fields[0], marker):
            candidates.append((root, fields[0], pid(root)))
    if len(candidates) != 1:
        raise RuntimeError("Open exactly one marked document in a separate Notepad window")
    return candidates[0]


def validate(target, expected):
    root, field, process = target
    if (pid(root) != process or pid(field) != process or not notepad(process)
            or kind(root) != "notepad" or editors(root) != [field]
            or not matches(field, expected)):
        raise RuntimeError("Document changed")


def write(target, expected, addition, first):
    root, field, _ = target
    validate(target, expected)
    before = foreground()
    if not before or before == root:
        raise RuntimeError("Target is active or foreground unavailable")
    # Select only the marker on first use. Later edits append at the end.
    message(field, 0xB1, 0 if first else 0x7FFFFFFF, c.c_void_p(-1))
    if foreground() != before or not matches(field, expected):
        raise RuntimeError("Foreground or draft changed")
    text = c.create_unicode_buffer(addition.replace("\n", "\r\n"))
    message(field, 0xC2, 1, c.cast(text, c.c_void_p))
    validate(target, ("" if first else expected) + addition)
    if foreground() != before:
        raise RuntimeError("Foreground changed during edit")


def desktop(root):
    """Query public IVirtualDesktopManager. Missing shell support is unknown."""
    ole = c.OleDLL("ole32")
    try:
        ole.CoInitializeEx(None, 0)
    except OSError:
        return "unknown"
    try:
        def guid(value):
            return (c.c_byte * 16).from_buffer_copy(UUID(value).bytes_le)

        obj = c.c_void_p()
        ole.CoCreateInstance(c.byref(guid("AA509086-5CA9-4C25-8F95-589D3C07B48A")),
                             None, 1, c.byref(guid("A5CD92FF-29BE-454C-8D04-D82879FB3F1B")),
                             c.byref(obj))
        table = c.cast(obj, c.POINTER(c.POINTER(c.c_void_p))).contents
        try:
            current = w.BOOL()
            check = c.WINFUNCTYPE(c.c_long, c.c_void_p, w.HWND, c.POINTER(w.BOOL))(table[3])
            if check(obj, root, c.byref(current)) != 0:
                return "unknown"
            return "current" if current.value else "other"
        finally:
            c.WINFUNCTYPE(w.DWORD, c.c_void_p)(table[2])(obj)
    except OSError:
        return "unknown"
    finally:
        c.WinDLL("ole32").CoUninitialize()
