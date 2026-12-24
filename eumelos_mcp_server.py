#!/usr/bin/env python3
"""Minimal MCP (Model Context Protocol) server for Eumelos Video + Native Lip-Sync API.

Works with Claude Desktop, Cursor, Windsurf, and any MCP-compatible AI agent.
Requires: pip install mcp httpx
Env var:  EUMELOS_API_KEY=eum_...
"""

from __future__ import annotations

import os
from typing import Any, Dict, Optional

import httpx
from mcp.server.fastmcp import FastMCP

API_BASE = os.environ.get("EUMELOS_API_BASE", "https://api.eumelos.com").rstrip("/")
mcp = FastMCP("eumelos-video")


def _headers() -> Dict[str, str]:
    key = os.environ.get("EUMELOS_API_KEY", "").strip()
    if not key:
        raise RuntimeError("Set EUMELOS_API_KEY in your MCP server environment (get one at https://eumelos.com/account).")
    return {
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
    }


@mcp.tool()
async def generate_video(
    prompt: str,
    aspect_ratio: str = "9:16",
    duration_sec: float = 5.0,
    style: str = "ugc_handheld",
    enhance_prompt: bool = True,
    auto_split: bool = False,
    webhook_url: Optional[str] = None,
) -> Dict[str, Any]:
    """Queue a MiniMax H3 Pro video with 48 kHz mastered lip-sync audio ($0.040/sec).

    Wrap spoken dialogue in <d>[English] exact words</d> (or [Hindi], [Spanish], etc.).
    Returns job id, billed_usd, and poll_url. Poll with check_video_status(job_id).
    """
    payload: Dict[str, Any] = {
        "model": "minimax-h3-pro",
        "prompt": prompt,
        "aspect_ratio": aspect_ratio,
        "duration_sec": duration_sec,
        "style": style,
        "enhance_prompt": enhance_prompt,
        "auto_split": auto_split,
    }
    if webhook_url:
        payload["webhook_url"] = webhook_url

    async with httpx.AsyncClient(timeout=45.0) as client:
        resp = await client.post(f"{API_BASE}/v1/videos/generate", json=payload, headers=_headers())
        resp.raise_for_status()
        return resp.json()


@mcp.tool()
async def check_video_status(job_id: str) -> Dict[str, Any]:
    """Check render status and retrieve the downloadable MP4 video_url for a Eumelos job_id."""
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.get(f"{API_BASE}/v1/videos/{job_id}", headers=_headers())
        resp.raise_for_status()
        return resp.json()


@mcp.tool()
async def enhance_video_prompt(
    prompt: str,
    duration_sec: float = 5.0,
    aspect_ratio: str = "9:16",
    style: Optional[str] = None,
    continuous: bool = False,
) -> Dict[str, Any]:
    """Rewrite a rough video idea into a structured MiniMax H3 Director prompt before rendering."""
    payload: Dict[str, Any] = {
        "prompt": prompt,
        "duration_sec": duration_sec,
        "aspect_ratio": aspect_ratio,
        "continuous": continuous,
    }
    if style:
        payload["style"] = style

    async with httpx.AsyncClient(timeout=45.0) as client:
        resp = await client.post(f"{API_BASE}/v1/prompts/enhance", json=payload, headers=_headers())
        resp.raise_for_status()
        return resp.json()


if __name__ == "__main__":
    mcp.run()
