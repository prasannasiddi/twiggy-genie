from contextlib import AsyncExitStack
from typing import Any

import httpx2
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


class TwiggyMCPClient:
    def __init__(
        self,
        token: str,
        base_url: str = "http://127.0.0.1:8000",
    ):
        self.token = token
        self.mcp_url = f"{base_url.rstrip('/')}/mcp"

        self.exit_stack = AsyncExitStack()
        self.http_client = None
        self.session = None

    async def connect(self):
        headers = {
            "Authorization": f"Bearer {self.token}"
        }

        self.http_client = httpx2.AsyncClient(
            headers=headers,
            timeout=30.0,
        )

        await self.exit_stack.enter_async_context(
            self.http_client
        )

        read_stream, write_stream = (
            await self.exit_stack.enter_async_context(
                streamable_http_client(
                    self.mcp_url,
                    http_client=self.http_client,
                )
            )
        )

        self.session = await self.exit_stack.enter_async_context(
            ClientSession(read_stream, write_stream)
        )

        await self.session.initialize()

    async def call_tool(
        self,
        tool_name: str,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:

        if self.session is None:
            raise RuntimeError("MCP client is not connected.")

        result = await self.session.call_tool(
            tool_name,
            arguments=arguments,
        )

        if result.is_error:
            error_messages = [
                item.text
                for item in result.content
                if hasattr(item, "text")
            ]

            return {
                "success": False,
                "error": "\n".join(error_messages)
                or "MCP tool execution failed.",
            }

        if result.structured_content is not None:
            return {
                "success": True,
                "data": result.structured_content,
            }

        text_results = [
            item.text
            for item in result.content
            if hasattr(item, "text")
        ]

        return {
            "success": True,
            "data": text_results,
        }

    async def close(self):
        await self.exit_stack.aclose()
        self.session = None
        self.http_client = None