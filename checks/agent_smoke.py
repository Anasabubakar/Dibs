"""Use a real MCP client. Pass --chrome for the unpacked extension test."""
import asyncio
import json
import sys
from urllib.request import Request, urlopen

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

        async def until(state):
            for _ in range(80):
                if await tool("pad_status") == state:
                    return
                await asyncio.sleep(0.25)
            raise AssertionError(f"Expected {state}, got {await tool('pad_status')}")

        draft = "One tab for me. One for Dibs.\nDraft #4"
        if "--chrome" in sys.argv:
            process = await asyncio.create_subprocess_exec(
                "node", "checks/agent.cjs", stdin=asyncio.subprocess.PIPE)
            try:
                for final in ("delivered", "stopped"):
                    link = await tool("open_pad")
                    process.stdin.write((link + "\n").encode())
                    await process.stdin.drain()
                    await until("armed")
                    if final == "delivered":
                        assert await tool("send_draft", text=draft) == "queued"
                    await until(final)
                assert "Rejected" in await tool("send_draft", text="too late")
                assert await asyncio.wait_for(process.wait(), 15) == 0
            finally:
                if process.returncode is None:
                    process.kill()
                    await process.wait()
        else:
            link = await tool("open_pad")
            page, key = link.split("#")
            base = page.rsplit("/", 1)[0]

            def request(op):
                headers = {"X-Dibs-Key": key, "X-Dibs-Client": "test"}
                with urlopen(Request(base + "/" + op, headers=headers), timeout=3) as reply:
                    return json.load(reply)

            assert request("poll")["state"] == "armed"
            assert await tool("send_draft", text=draft) == "queued"
            assert request("poll") == {"text": draft}
            assert request("ack")["state"] == "delivered"
            await until("delivered")
        print("MCP delivery verified")


if __name__ == "__main__":
    asyncio.run(main())
