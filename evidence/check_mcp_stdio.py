"""Проверка MCP по stdio из корня проекта интерпретатором с пакетом mcp."""
import asyncio
import json
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    server = StdioServerParameters(
        command="./tool/paper-numbers-mcp", env={"MCP_PYTHON": sys.executable}
    )
    async with stdio_client(server) as (incoming, outgoing):
        async with ClientSession(incoming, outgoing) as client:
            await client.initialize()
            tools = await client.list_tools()
            assert [tool.name for tool in tools.tools] == ["paper_numcheck"], tools
            print("tools/list:", tools.tools[0].name)
            result = await client.call_tool(
                "paper_numcheck", {"path": "paper/limitations_test.md"}
            )
            payload = json.loads(result.content[0].text)
            assert payload["checked"] == 6 and payload["unmatched"] == 1, payload
            print("tools/call:", payload["checked"], "проверено,", payload["unmatched"], "несовпадение")
            print(next(item for item in payload["items"] if item["source"] is None))


if __name__ == "__main__":
    asyncio.run(main())
