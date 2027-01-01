"""Windows CI only. Start and clean up our own disposable Notepad process."""
import asyncio
import subprocess
import sys
import tempfile
import tkinter as tk
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "agent"))
import notepad_win as win  # noqa: E402


async def main():
    config = StdioServerParameters(command=sys.executable, args=["agent/windows_agent.py"])
    async with stdio_client(config) as streams, ClientSession(*streams) as session:
        await session.initialize()

        async def tool(name, **arguments):
            response = await session.call_tool(name, arguments)
            assert not response.isError
            return response.content[0].text

        marker = await tool("prepare_notepad")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "Dibs-CI.txt"
            path.write_text(marker, encoding="utf-8")
            proc = subprocess.Popen(["notepad.exe", str(path)])
            root = None
            try:
                for _ in range(100):
                    try:
                        target = win.find(marker)
                        break
                    except RuntimeError:
                        await asyncio.sleep(0.1)
                else:
                    raise AssertionError("No matching Notepad window")
                assert target[2] == proc.pid
                root = tk.Tk()
                entry = tk.Entry(root)
                entry.pack()
                root.update()
                root.lift()
                entry.focus_force()
                root.update()
                front = win.foreground()
                assert front and win.pid(front) == win.pid(root.winfo_id()), "No foreground test window"
                expected = ""
                for index, chunk in enumerate(["First line\n", "Second line\n", "Done ✓"], 1):
                    entry.insert("end", str(index))
                    root.update()
                    outcome = await tool("append_notepad", text=chunk)
                    print(outcome)
                    assert outcome.startswith("Confirmed"), outcome
                    expected += chunk
                    root.update()
                    assert win.foreground() == front and root.focus_get() == entry
                    assert win.matches(target[1], expected)
                assert entry.get() == "123"
                assert path.read_text(encoding="utf-8") == marker
                win.message(target[1], 12, 0, win.c.cast(win.c.c_wchar_p("manual edit"), win.c.c_void_p))
                assert "Stopped" in await tool("append_notepad", text="blocked")
                assert win.matches(target[1], "manual edit")
                print("Three Notepad edits verified. Foreground retained. Manual edit preserved.")
            finally:
                if root:
                    root.destroy()
                if proc.poll() is None:
                    proc.terminate()
                proc.wait(timeout=5)


if __name__ == "__main__":
    asyncio.run(main())
