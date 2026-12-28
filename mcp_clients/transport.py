"""Optional MCP SDK client; no external connection is opened on import."""

import asyncio
import json
import os
import time
import uuid
from contextvars import ContextVar
from contextlib import asynccontextmanager
from typing import Any

# Optional observation only; clients behave identically without a web subscriber.
mcp_observer: ContextVar = ContextVar("pedagoai_mcp_observer", default=None)


class MCPToolClient:
    def __init__(self, url: str = "", *, token: str | None = None, timeout_seconds: float = 60,
                 command: str | None = None, args: list[str] | None = None):
        self.url, self.token, self.timeout = url, token, timeout_seconds
        self.command, self.args = command, args or []

    @asynccontextmanager
    async def _session(self):
        import httpx2
        from mcp import ClientSession
        from mcp.client.streamable_http import streamable_http_client

        if self.command:
            from mcp import StdioServerParameters
            from mcp.client.stdio import stdio_client
            # Forward only the opt-in flag, never provider credentials to arbitrary servers.
            env = {"ALLOW_EXTERNAL_GENERATION": os.getenv("ALLOW_EXTERNAL_GENERATION", "false")}
            async with stdio_client(StdioServerParameters(command=self.command, args=self.args, env=env)) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    yield session
            return
        if not self.url:
            raise ValueError("An MCP URL or stdio command is required.")
        headers = {"Authorization": "Bearer " + self.token} if self.token else {}
        async with httpx2.AsyncClient(headers=headers, timeout=self.timeout) as client:
            async with streamable_http_client(self.url, http_client=client) as (read, write, _):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    yield session

    async def list_tools(self) -> list[dict[str, Any]]:
        async def discover():
            async with self._session() as session:
                tools = []
                cursor = None
                while True:
                    from mcp.types import PaginatedRequestParams
                    result = await session.list_tools(params=PaginatedRequestParams(cursor=cursor) if cursor else None)
                    tools.extend(tool.model_dump(mode="json", by_alias=True) for tool in result.tools)
                    cursor = getattr(result, "next_cursor", None)
                    if not cursor:
                        return tools
        return await asyncio.wait_for(discover(), timeout=self.timeout)

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        observer = mcp_observer.get()
        call_id, started = uuid.uuid4().hex, time.monotonic()

        def observed(status, error=None):
            if observer:
                try:
                    observer({"id": call_id, "name": name, "status": status,
                              "seconds": round(time.monotonic() - started, 3), "error": error})
                except Exception:
                    pass  # Monitoring must never change tool execution.

        async def call():
            async with self._session() as session:
                return await session.call_tool(name, arguments, read_timeout_seconds=self.timeout)
        observed("Running")
        try:
            result = await asyncio.wait_for(call(), timeout=self.timeout)
        except Exception as error:
            observed("Failed", type(error).__name__)
            raise
        observed("Failed" if getattr(result, "is_error", False) else "Completed")
        if getattr(result, "is_error", False):
            raise RuntimeError("MCP tool reported an error: " + name)
        structured = getattr(result, "structured_content", None)
        if isinstance(structured, dict):
            return structured
        for item in getattr(result, "content", []):
            if getattr(item, "type", None) == "image":
                return {"status": "success", "mime_type": item.mime_type, "image_base64": item.data}
        for item in getattr(result, "content", []):
            if getattr(item, "type", None) == "text":
                try:
                    value = json.loads(item.text)
                except json.JSONDecodeError:
                    return {"status": "success", "text": item.text}
                if isinstance(value, dict):
                    return value
        raise ValueError("MCP tool returned no structured JSON object.")

    def invoke(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        return asyncio.run(self.call_tool(name, arguments))
