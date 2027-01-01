"""Run as a local MCP stdio server with python agent/server.py."""
from secrets import token_hex
from threading import Thread

from mcp.server.fastmcp import FastMCP

from bridge import make_server

mcp = FastMCP("Dibs")


@mcp.tool()
def open_pad() -> str:
    """Create a private local pad link. Show it to the user. Replaces any pending pad."""
    return f"http://{server.host}/agent.html?pad={token_hex(8)}#{server.bridge.prepare()}"


@mcp.tool()
def pad_status() -> str:
    """Check the pad state. Only delivered means the extension confirmed the write."""
    return server.bridge.status()


@mcp.tool()
def send_draft(text: str) -> str:
    """Queue one user-requested plain text draft of up to 2000 characters on an armed pad."""
    return server.bridge.send(text)


@mcp.tool()
def connect_tab() -> str:
    """Show the user this private setup link once. Replaces any pending session."""
    return f"http://{server.host}/connect.html?id={token_hex(8)}#{server.bridge.prepare(live=True)}"


@mcp.tool()
def edit_tab(operation: str, text: str) -> str:
    """Append or replace Dibs' own draft. Use append or replace. Check tab_progress before retrying."""
    return server.bridge.send(text, operation)


@mcp.tool()
def tab_progress() -> str:
    """Check state and acknowledged edit count. Only queue another edit when armed."""
    return server.bridge.progress()


if __name__ == "__main__":
    with make_server() as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            mcp.run(transport="stdio")
        finally:
            server.shutdown()
