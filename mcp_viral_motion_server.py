"""
Viral Motion Video Studio — Official MCP Server & Apify Server Actor Wrapper (v3.0)
Allows Claude Desktop, Cursor, Antigravity, n8n, and Apify Store users to generate
9:16 30fps viral motion graphics videos (.mp4) using a compact ~600-token JSON plan or topic.
"""
from __future__ import annotations
import os
import sys
import json
import asyncio
from typing import Any

# Ensure root workspace is importable
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from core.motion_engine import (
    PRESET_PLANS,
    THEMES,
    generate_plan_from_topic,
    render_motion_video_from_plan,
    list_exported_motion_videos,
)

MCP_TOOLS_MANIFEST = [
    {
        "name": "render_viral_tiktok_video",
        "description": (
            "Renders a 9:16 30fps MP4 short-form motion graphics video (TikTok/Reels/Shorts) "
            "from either a topic, one of 8 flagship viral presets (SAedit4 Liquid Glass, Dan Koe Minimalist Vector, "
            "Historical Parchment Sketch, Bar Chart Race, Interactive Quiz, 3D Orbit, Editorial Story, Flash Sale), "
            "or a custom 600-token video_plan JSON."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "topic": {
                    "type": "string",
                    "description": "Topic or hook to auto-generate script, voiceover, SFX, and 9:16 video.",
                },
                "preset": {
                    "type": "string",
                    "enum": list(PRESET_PLANS.keys()),
                    "description": "Optional flagship viral format preset key.",
                },
                "theme": {
                    "type": "string",
                    "enum": list(THEMES.keys()),
                    "default": "saedit_liquid_cyan",
                    "description": "Color & aesthetic theme palette.",
                },
                "custom_plan": {
                    "type": "object",
                    "description": "Optional full video_plan.json structure for fine-grained scene control.",
                },
            },
        },
    },
    {
        "name": "list_flagship_video_presets",
        "description": "Lists all 8 flagship viral motion video presets and available visual themes.",
        "inputSchema": {"type": "object", "properties": {}},
    },
]


async def execute_tool(tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    if tool_name == "list_flagship_video_presets":
        return {
            "presets": [
                {"id": k, "title": v.get("title", k), "theme": v.get("theme"), "scenes_count": len(v.get("scenes", []))}
                for k, v in PRESET_PLANS.items()
            ],
            "themes": list(THEMES.keys()),
        }

    if tool_name == "render_viral_tiktok_video":
        custom_plan = arguments.get("custom_plan")
        preset = arguments.get("preset", "")
        topic = arguments.get("topic", "")
        theme = arguments.get("theme", "saedit_liquid_cyan")

        if isinstance(custom_plan, dict) and custom_plan.get("scenes"):
            plan_data = custom_plan
        elif preset and preset in PRESET_PLANS:
            plan_data = PRESET_PLANS[preset]
        elif topic:
            plan_data = await generate_plan_from_topic(topic, theme=theme)
        else:
            plan_data = PRESET_PLANS["saedit4_liquid_hybrid"]

        result = await render_motion_video_from_plan(plan_data)
        return {
            "status": "success",
            "job_id": result.get("job_id"),
            "video_path": result.get("video_path"),
            "video_url": result.get("video_url"),
            "contact_sheet_url": result.get("contact_sheet_url"),
            "duration_sec": result.get("duration_sec"),
            "billing_event": "video_rendered_mp4",
        }

    raise ValueError(f"Unknown tool: {tool_name}")


async def run_stdio_mcp_loop() -> None:
    """Standard JSON-RPC 2.0 over stdio loop for Claude Desktop / Cursor / Antigravity MCP."""
    loop = asyncio.get_event_loop()
    while True:
        line = await loop.run_in_executor(None, sys.stdin.readline)
        if not line:
            break
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
            req_id = req.get("id")
            method = req.get("method", "")
            params = req.get("params") or {}

            if method == "initialize":
                resp = {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {"tools": {}},
                        "serverInfo": {"name": "tiktok-viral-motion-mcp", "version": "3.0.0"},
                    },
                }
            elif method == "tools/list":
                resp = {"jsonrpc": "2.0", "id": req_id, "result": {"tools": MCP_TOOLS_MANIFEST}}
            elif method == "tools/call":
                t_name = params.get("name", "")
                t_args = params.get("arguments") or {}
                out = await execute_tool(t_name, t_args)
                resp = {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {"content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False, indent=2)}]},
                }
            else:
                resp = {"jsonrpc": "2.0", "id": req_id, "result": {}}

            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()
        except Exception as exc:
            err_resp = {
                "jsonrpc": "2.0",
                "id": req.get("id") if "req" in locals() and isinstance(req, dict) else None,
                "error": {"code": -32000, "message": str(exc)},
            }
            sys.stdout.write(json.dumps(err_resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="TikTok Viral Motion Studio — MCP Server & Apify Actor Runner")
    parser.add_argument("--test-tools", action="store_true", help="Print MCP tools manifest and test list_flagship_video_presets")
    parser.add_argument("--apify-input", type=str, default="", help="Run once in Apify Actor mode with JSON input string or file")
    args = parser.parse_args()

    if args.test_tools:
        out = asyncio.run(execute_tool("list_flagship_video_presets", {}))
        print(json.dumps({"mcp_server": "tiktok-viral-motion-mcp v3.0", "tools_count": len(MCP_TOOLS_MANIFEST), "sample_output": out}, ensure_ascii=False, indent=2))
    elif args.apify_input:
        payload = json.loads(args.apify_input) if args.apify_input.strip().startswith("{") else json.load(open(args.apify_input, "r", encoding="utf-8"))
        res = asyncio.run(execute_tool("render_viral_tiktok_video", payload))
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        asyncio.run(run_stdio_mcp_loop())
