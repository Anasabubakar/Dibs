"""Optional Windows-only stdio MCP server. Run separately from browser tools."""
from threading import Event, Thread

from mcp.server.fastmcp import FastMCP

import notepad_win
from desktop import Draft

mcp = FastMCP("Dibs Windows")
draft = Draft(notepad_win)


@mcp.tool()
def prepare_notepad() -> str:
    """Return a marker. Ask the user to type it into a new blank Notepad window, switch away and confirm."""
    return draft.prepare()


@mcp.tool()
def append_notepad(text: str) -> str:
    """After user confirmation, replace the marker once and append subsequent plain text. Never saves."""
    return draft.append(text)


@mcp.tool()
def notepad_status() -> str:
    """Report confirmed edit count and last observed workspace without exposing the draft."""
    return draft.status()


@mcp.tool()
def stop_notepad() -> str:
    """End the current Notepad session without undoing edits."""
    return draft.cancel()


if __name__ == "__main__":
    done = Event()
    Thread(target=draft.watch, args=(done,), daemon=True).start()
    try:
        mcp.run(transport="stdio")
    finally:
        done.set()
