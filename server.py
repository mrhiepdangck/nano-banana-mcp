#!/usr/bin/env python3
"""
MCP Server - Google AI Studio Nano Banana Image Generation
HTTP/SSE transport for Claude.ai compatibility
"""

import os
import asyncio
import httpx
from mcp.server import Server
from mcp.server.sse import SseServerTransport
from starlette.applications import Starlette
from starlette.routing import Mount, Route
from starlette.requests import Request
from starlette.responses import Response
from mcp import types
import uvicorn

app = Server("nano-banana-mcp")

GOOGLE_API_KEY = os.environ.get("GOOGLE_API_KEY", "")

MODELS = {
    "nano-banana": "gemini-2.5-flash-image",
    "nano-banana-pro": "gemini-3-pro-image-preview",
    "nano-banana-2": "gemini-3.1-flash-image-preview",
}


@app.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="generate_image",
            description=(
                "Generate images using Google's Nano Banana models (Gemini Image). "
                "Supports Nano Banana, Nano Banana Pro, and Nano Banana 2."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "prompt": {"type": "string", "description": "Text description of the image"},
                    "model": {
                        "type": "string",
                        "enum": ["nano-banana", "nano-banana-pro", "nano-banana-2"],
                        "default": "nano-banana-pro",
                    },
                },
                "required": ["prompt"]
            }
        ),
        types.Tool(
            name="edit_image",
            description="Edit an existing image using Nano Banana.",
            inputSchema={
                "type": "object",
                "properties": {
                    "image_base64": {"type": "string"},
                    "prompt": {"type": "string"},
                    "model": {
                        "type": "string",
                        "enum": ["nano-banana", "nano-banana-pro", "nano-banana-2"],
                        "default": "nano-banana-2",
                    },
                },
                "required": ["image_base64", "prompt"]
            }
        ),
        types.Tool(
            name="list_models",
            description="List all available Nano Banana models.",
            inputSchema={"type": "object", "properties": {}}
        ),
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list:
    if not GOOGLE_API_KEY:
        return [types.TextContent(type="text", text="Error: GOOGLE_API_KEY not set.")]

    if name == "list_models":
        return [types.TextContent(type="text", text=(
            "Available Nano Banana Models:\n"
            "- nano-banana (gemini-2.5-flash-image): Fast\n"
            "- nano-banana-pro (gemini-3-pro-image-preview): Best quality\n"
            "- nano-banana-2 (gemini-3.1-flash-image-preview): Best balance\n"
        ))]

    if name == "generate_image":
        return await _generate_image(arguments)

    if name == "edit_image":
        return await _edit_image(arguments)

    return [types.TextContent(type="text", text=f"Unknown tool: {name}")]


async def _call_gemini(model_id: str, payload: dict) -> list:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent"
    async with httpx.AsyncClient(timeout=120) as client:
        resp = await client.post(url, json=payload, params={"key": GOOGLE_API_KEY})

    if resp.status_code != 200:
        return [types.TextContent(type="text", text=f"API Error {resp.status_code}: {resp.text}")]

    data = resp.json()
    results = []
    try:
        for part in data["candidates"][0]["content"]["parts"]:
            if "inlineData" in part:
                results.append(types.ImageContent(
                    type="image",
                    data=part["inlineData"]["data"],
                    mimeType=part["inlineData"].get("mimeType", "image/png")
                ))
            elif "text" in part:
                results.append(types.TextContent(type="text", text=part["text"]))
    except (KeyError, IndexError) as e:
        return [types.TextContent(type="text", text=f"Parse error: {e}")]

    return results or [types.TextContent(type="text", text="No image returned.")]


async def _generate_image(args: dict) -> list:
    model_id = MODELS[args.get("model", "nano-banana-pro")]
    payload = {
        "contents": [{"parts": [{"text": args["prompt"]}]}],
        "generationConfig": {"responseModalities": ["IMAGE", "TEXT"]}
    }
    return await _call_gemini(model_id, payload)


async def _edit_image(args: dict) -> list:
    model_id = MODELS[args.get("model", "nano-banana-2")]
    payload = {
        "contents": [{"parts": [
            {"text": args["prompt"]},
            {"inlineData": {"mimeType": "image/png", "data": args["image_base64"]}}
        ]}],
        "generationConfig": {"responseModalities": ["IMAGE", "TEXT"]}
    }
    return await _call_gemini(model_id, payload)


def create_starlette_app(mcp_server: Server) -> Starlette:
    sse = SseServerTransport("/messages/")

    async def handle_sse(request: Request) -> Response:
        async with sse.connect_sse(
            request.scope, request.receive, request._send
        ) as streams:
            await mcp_server.run(
                streams[0], streams[1],
                mcp_server.create_initialization_options()
            )
        return Response()

    return Starlette(routes=[
        Route("/sse", endpoint=handle_sse),
        Mount("/messages/", app=sse.handle_post_message),
    ])


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    starlette_app = create_starlette_app(app)
    uvicorn.run(starlette_app, host="0.0.0.0", port=port)
