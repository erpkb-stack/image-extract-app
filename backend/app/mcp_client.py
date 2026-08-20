"""
Thin wrapper around the official `mcp` Python SDK for talking to an OCR MCP
server over stdio. Each call opens a fresh subprocess connection -- simplest
and most robust choice for a scaffold; if you need lower latency at scale,
pool sessions per server instead.
"""
from __future__ import annotations

import base64
import os
from contextlib import AsyncExitStack
from dataclasses import dataclass

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from app.config import MCPServerConfig


@dataclass
class OCRResult:
    server_used: str
    text: str
    raw_response: str
    ok: bool
    error: str | None = None


class MCPOCRClientError(Exception):
    pass


async def run_ocr(server: MCPServerConfig, image_path: str) -> OCRResult:
    """Call an OCR MCP server's tool on a local image file and return text."""
    params = StdioServerParameters(
        command=server.command,
        args=server.args,
        env={**os.environ, **server.env},
    )

    try:
        async with AsyncExitStack() as stack:
            read, write = await stack.enter_async_context(stdio_client(params))
            session: ClientSession = await stack.enter_async_context(
                ClientSession(read, write)
            )
            await session.initialize()

            if server.input_mode == "file_path":
                arguments = {"image_file": image_path} if server.tool_name == "ocr_image_file" \
                    else {"image_file": image_path} if server.tool_name == "perform_ocr" \
                    else {"path": image_path}
            else:  # base64
                with open(image_path, "rb") as f:
                    b64 = base64.b64encode(f.read()).decode("utf-8")
                arguments = {"image_base64": b64}

            result = await session.call_tool(server.tool_name, arguments=arguments)

            text_parts = [
                block.text for block in result.content if getattr(block, "type", "") == "text"
            ]
            joined = "\n".join(text_parts).strip()

            if result.isError or not joined:
                return OCRResult(
                    server_used=server.name,
                    text="",
                    raw_response=joined,
                    ok=False,
                    error=joined or "empty response from OCR server",
                )

            return OCRResult(
                server_used=server.name,
                text=joined,
                raw_response=joined,
                ok=True,
            )
    except Exception as exc:  # noqa: BLE001 - surface any transport/tool error to caller
        return OCRResult(
            server_used=server.name,
            text="",
            raw_response="",
            ok=False,
            error=f"{type(exc).__name__}: {exc}",
        )
