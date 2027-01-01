"""Run the local MCP client alongside two authenticated Chrome tabs."""
import asyncio
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    config = StdioServerParameters(command=sys.executable, args=["agent/server.py"])
    async with stdio_client(config) as streams, ClientSession(*streams) as session:
        await session.initialize()

        async def tool(name, **kwargs):
            result = await session.call_tool(name, kwargs)
            assert not result.isError
            return result.content[0].text

        async def until(expected):
            for _ in range(100):
                current = await tool("tab_progress")
                if current == expected:
                    return
                if process.returncode is not None:
                    break
                await asyncio.sleep(0.2)
            raise AssertionError(f"Expected {expected}, got {current}")

        process = await asyncio.create_subprocess_exec(
            "node", "checks/live.cjs", stdin=asyncio.subprocess.PIPE)
        try:
            link = await tool("connect_tab")
            process.stdin.write((link + "\n").encode())
            await process.stdin.drain()
            await until("armed (0 confirmed)")
            for index, (op, text) in enumerate([
                ("append", "First"), ("append", " draft"), ("replace", "Revised draft")
            ], 1):
                assert await tool("edit_tab", operation=op, text=text) == "queued"
                await until(f"armed ({index} confirmed)")
            await until("stopped (3 confirmed)")
            assert "Rejected" in await tool("edit_tab", operation="append", text="late")
            assert await asyncio.wait_for(process.wait(), 10) == 0
            print("Three acknowledgements and takeover verified")
        finally:
            if process.returncode is None:
                process.kill()
                await process.wait()


if __name__ == "__main__":
    asyncio.run(main())
