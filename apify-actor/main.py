"""Apify Actor wrapping Eumelos Batch Video + Native Lip-Sync API (api.eumelos.com)."""

from __future__ import annotations

import asyncio
import time
from typing import Any, Dict

import httpx
from apify import Actor

API_BASE = "https://api.eumelos.com"


async def render_one(
    client: httpx.AsyncClient,
    headers: Dict[str, str],
    idx: int,
    prompt: str,
    aspect_ratio: str,
    duration_sec: int,
    style: str,
    auto_split: bool,
) -> Dict[str, Any]:
    payload = {
        "model": "minimax-h3-pro",
        "prompt": prompt,
        "aspect_ratio": aspect_ratio,
        "duration_sec": float(duration_sec),
        "style": style,
        "enhance_prompt": True,
        "auto_split": bool(auto_split) if duration_sec >= 8 else False,
    }
    resp = await client.post(f"{API_BASE}/v1/videos/generate", json=payload, headers=headers)
    resp.raise_for_status()
    created = resp.json()
    job_id = created["id"]

    deadline = time.monotonic() + 480.0
    while time.monotonic() < deadline:
        await asyncio.sleep(4.0)
        poll = await client.get(f"{API_BASE}/v1/videos/{job_id}", headers=headers)
        poll.raise_for_status()
        data = poll.json()
        status = data.get("status")
        if status == "completed":
            return {
                "index": idx,
                "job_id": job_id,
                "status": "completed",
                "video_url": data.get("video_url"),
                "billed_usd": created.get("billed_usd"),
                "seed": data.get("seed"),
                "duration_sec": data.get("duration_sec"),
                "prompt": prompt,
            }
        if status in ("failed", "error", "canceled"):
            return {
                "index": idx,
                "job_id": job_id,
                "status": "failed",
                "error": data.get("error", status),
                "prompt": prompt,
            }
    return {"index": idx, "job_id": job_id, "status": "timeout", "prompt": prompt}


async def main() -> None:
    async with Actor:
        inp = await Actor.get_input() or {}
        api_key = (inp.get("eumelosApiKey") or "").strip()
        prompts = [p.strip() for p in (inp.get("prompts") or []) if str(p).strip()]
        if not api_key or not prompts:
            raise ValueError("Provide both 'eumelosApiKey' and at least one prompt.")

        aspect_ratio = inp.get("aspectRatio", "9:16")
        duration_sec = int(inp.get("durationSec", 5))
        style = inp.get("style", "ugc_handheld")
        auto_split = bool(inp.get("autoSplit", False))
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

        sem = asyncio.Semaphore(3)

        async def _bounded(idx: int, prompt: str) -> None:
            async with sem:
                res = await render_one(
                    client, headers, idx, prompt, aspect_ratio, duration_sec, style, auto_split
                )
                await Actor.push_data(res)

        async with httpx.AsyncClient(timeout=60.0) as client:
            await asyncio.gather(*[_bounded(i, p) for i, p in enumerate(prompts, 1)])


if __name__ == "__main__":
    asyncio.run(main())
