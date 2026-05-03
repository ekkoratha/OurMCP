#!/usr/bin/env python3
"""
MCP Client for Engineering MCP Server
Connects to the server via stdio and provides a simple interface to call tools.
"""

import asyncio
import json
from typing import Any, Dict, List, Optional

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


class MCPClient:
    def __init__(self, server_command: List[str]):
        """
        server_command: e.g. ["python", "/path/to/mcp_server.py"]
        """
        self.server_params = StdioServerParameters(command=server_command[0], args=server_command[1:])
        self.session: Optional[ClientSession] = None
        self.stdio_cm = None
        self.session_cm = None

    async def __aenter__(self):
        """Connect to the MCP server."""
        self.stdio_cm = stdio_client(self.server_params)
        self._read_stream, self._write_stream = await self.stdio_cm.__aenter__()
        self.session_cm = ClientSession(self._read_stream, self._write_stream)
        self.session = await self.session_cm.__aenter__()
        await self.session.initialize()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Clean up connections."""
        if self.session_cm:
            await self.session_cm.__aexit__(exc_type, exc_val, exc_tb)
        if self.stdio_cm:
            await self.stdio_cm.__aexit__(exc_type, exc_val, exc_tb)

    async def list_tools(self) -> List[Dict[str, Any]]:
        """Get all available tools from the server."""
        result = await self.session.list_tools()
        return [tool.model_dump() for tool in result.tools]

    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        """
        Call a specific tool on the server.
        Returns the text content of the response.
        """
        result = await self.session.call_tool(tool_name, arguments=arguments)
        # Extract text content from the response
        if result.content:
            texts = [item.text for item in result.content if hasattr(item, 'text')]
            return "\n".join(texts)
        return "No content returned."


# Simple CLI for testing the client
async def main():
    import sys
    if len(sys.argv) < 2:
        print("Usage: python mcp_client.py <tool_name> [json_args]")
        print("Example: python mcp_client.py get_all_orders")
        print("Example: python mcp_client.py create_order '{\"userId\":1,\"productName\":\"Tablet\",\"quantity\":1}'")
        sys.exit(1)

    tool_name = sys.argv[1]
    args = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}

    # Path to your MCP server script – adjust as needed
    server_script = "server.py"  # or absolute path

    async with MCPClient(["python", server_script]) as client:
        if tool_name == "list_tools":
            tools = await client.list_tools()
            print(json.dumps(tools, indent=2))
        else:
            result = await client.call_tool(tool_name, args)
            print(result)


if __name__ == "__main__":
    asyncio.run(main())