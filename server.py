#!/usr/bin/env python3
"""
MCP Server - Google AI Studio Nano Banana Image Generation
Supports: Nano Banana, Nano Banana Pro, Nano Banana 2
"""

import os
import base64
import asyncio
from typing import Optional
import httpx
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp import types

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
                "Supports Nano Banana, Nano Banana Pro, and Nano Banana 2. "
                "Returns base64 PNG image."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "prompt": {
                        "type": "string",
                        "description": "Text description of the image to generate"
                    },
                    "model": {
                        "type": "string",
                        "enum": ["nano-banana", "nano-banana-pro", "nano-banana-2"],
                        "default": "nano-banana-pro",
                        "description": "Which Nano Banana model to use"
                    },
                    "aspect_ratio": {
                        "type": "string",
                        "enum": ["1:1", "16:9", "9:16", "4:3", "3:4"],
                        "default": "1:1",
                        "description": "Aspect ratio of the generated image"
                    },
                },
                "required": ["prompt"]
            }
        ),
        types.Tool(
            name="edit_image",
            description=(
                "Edit an existing image using Nano Banana. "
                "Provide base64-encoded image and a text instruction."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "image_base64": {
                        "type": "string",
                        "description": "Base64-encoded input image (PNG or JPEG)"
                    },
                    "prompt": {
                        "type": "string",
                        "description": "Instruction for how to edit the image"
                    },
                    "model": {
                        "type": "string",
                        "enum": ["nano-banana", "nano-banana-pro", "nano-banana-2"],
                        "default": "nano-banana-2",
                        "description": "Which Nano Banana model to use"
                    },
                },
                "required": ["image_base64", "prompt"]
            }
        ),
        types.Tool(
            name="list_models",
            description="List all available Nano Banana models with descriptions.",
            inputSchema={"type": "object", "properties": {}}
        ),
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent | types.ImageContent]:
    if not GOOGLE_API_KEY:
        return [types.TextContent(type="text", text="❌ Error: GOOGLE_API_KEY environment variable not set.")]

    if name == "list_models":
        info = (
            "📦 Available Nano Banana Models:\n\n"
            "• **nano-banana** (`gemini-2.5-flash-image`) — Original, fast & efficient\n"
            "• **nano-banana-pro** (`gemini-3-pro-image-preview`) — Best quality, advanced reasoning\n"
            "• **nano-banana-2** (`gemini-3.1-flash-image-preview`) — Best speed + quality balance\n"
        )
        return [types.TextContent(type="text", text=info)]

    if name == "generate_image":
        return await _generate_image(arguments)

    if name == "edit_image":
        return await _edit_image(arguments)

    return [types.TextContent(type="text", text=f"❌ Unknown tool: {name}")]


async def _generate_image(args: dict) -> list:
    prompt = args["prompt"]
    model_key = args.get("model", "nano-banana-pro")
    aspect_ratio = args.get("aspect_ratio", "1:1")
    model_id = MODELS[model_key]

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent"

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseModalities": ["IMAGE", "TEXT"],
        }
    }

    async with httpx.AsyncClient(timeout=120) as client:
        resp = await client.post(
            url,
            json=payload,
            params={"key": GOOGLE_API_KEY}
        )

    if resp.status_code != 200:
        return [types.TextContent(type="text", text=f"❌ API Error {resp.status_code}: {resp.text}")]

    data = resp.json()
    results = []

    try:
        parts = data["candidates"][0]["content"]["parts"]
        for part in parts:
            if "inlineData" in part:
                img_data = part["inlineData"]["data"]
                mime = part["inlineData"].get("mimeType", "image/png")
                results.append(types.ImageContent(type="image", data=img_data, mimeType=mime))
            elif "text" in part:
                results.append(types.TextContent(type="text", text=part["text"]))
    except (KeyError, IndexError) as e:
        return [types.TextContent(type="text", text=f"❌ Failed to parse response: {e}\n{data}")]

    if not results:
        return [types.TextContent(type="text", text="❌ No image returned from API.")]

    return results


async def _edit_image(args: dict) -> list:
    image_b64 = args["image_base64"]
    prompt = args["prompt"]
    model_key = args.get("model", "nano-banana-2")
    model_id = MODELS[model_key]

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent"

    payload = {
        "contents": [{
            "parts": [
                {"text": prompt},
                {"inlineData": {"mimeType": "image/png", "data": image_b64}}
            ]
        }],
        "generationConfig": {
            "responseModalities": ["IMAGE", "TEXT"],
        }
    }

    async with httpx.AsyncClient(timeout=120) as client:
        resp = await client.post(
            url,
            json=payload,
            params={"key": GOOGLE_API_KEY}
        )

    if resp.status_code != 200:
        return [types.TextContent(type="text", text=f"❌ API Error {resp.status_code}: {resp.text}")]

    data = resp.json()
    results = []

    try:
        parts = data["candidates"][0]["content"]["parts"]
        for part in parts:
            if "inlineData" in part:
                img_data = part["inlineData"]["data"]
                mime = part["inlineData"].get("mimeType", "image/png")
                results.append(types.ImageContent(type="image", data=img_data, mimeType=mime))
            elif "text" in part:
                results.append(types.TextContent(type="text", text=part["text"]))
    except (KeyError, IndexError) as e:
        return [types.TextContent(type="text", text=f"❌ Failed to parse response: {e}\n{data}")]

    return results


async def main():
    async with stdio_server() as streams:
        await app.run(streams[0], streams[1], app.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(main())
