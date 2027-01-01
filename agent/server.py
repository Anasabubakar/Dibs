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


if __name__ == "__main__":
    with make_server() as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            mcp.run(transport="stdio")
        finally:
            server.shutdown()
