"""Hugging Face Space (BYOK Gradio Demo) for Eumelos Video + Native Lip-Sync API."""

from __future__ import annotations

import tempfile
import time
from pathlib import Path
from typing import Tuple

import gradio as gr
import httpx

API_BASE = "https://api.eumelos.com"


def generate_clip(
    api_key: str,
    prompt: str,
    aspect_ratio: str,
    duration_sec: int,
    style: str,
    auto_split: bool,
) -> Tuple[str | None, str]:
    key = (api_key or "").strip()
    if not key:
        return None, "Enter your Eumelos API key (get one at https://eumelos.com/account)."
    if len((prompt or "").strip()) < 3:
        return None, "Enter a prompt describing the scene and spoken dialogue."

    headers = {
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": "minimax-h3-pro",
        "prompt": prompt.strip(),
        "aspect_ratio": aspect_ratio,
        "duration_sec": float(duration_sec),
        "style": style,
        "enhance_prompt": True,
        "auto_split": bool(auto_split) if duration_sec >= 8 else False,
    }

    with httpx.Client(timeout=60.0) as client:
        r = client.post(f"{API_BASE}/v1/videos", json=payload, headers=headers)
        if r.status_code >= 400:
            return None, f"API Error ({r.status_code}): {r.text[:400]}"
        created = r.json()
        job_id = created["id"]
        billed = created.get("billed_usd", round(duration_sec * 0.04, 2))

        deadline = time.monotonic() + 480.0
        while time.monotonic() < deadline:
            time.sleep(4.0)
            poll = client.get(f"{API_BASE}/v1/videos/{job_id}", headers=headers)
            poll.raise_for_status()
            data = poll.json()
            status = data.get("status")
            if status == "completed" and data.get("video_url"):
                mp4 = client.get(data["video_url"], timeout=120.0)
                mp4.raise_for_status()
                out = Path(tempfile.gettempdir()) / f"{job_id}.mp4"
                out.write_bytes(mp4.content)
                return str(out), f"Completed | Job: {job_id} | Billed: ${billed:.2f} | Seed: {data.get('seed')}"
            if status in ("failed", "error", "canceled"):
                return None, f"Failed (auto-refunded): {data.get('error', status)}"

    return None, f"Timed out waiting for job {job_id}. Check your clip history at https://eumelos.com/studio."


with gr.Blocks(title="Eumelos — MiniMax H3 Video + Native Lip-Sync API") as demo:
    gr.Markdown(
        "# Eumelos — MiniMax H3 Video + Native 48kHz Lip-Sync API\n"
        "Pay-as-you-go **$0.040/sec** (`5s = $0.20`, `10s = $0.40`). No monthly subscription; credits never expire. "
        "Get an API key at [eumelos.com/account](https://eumelos.com/account)."
    )
    with gr.Row():
        with gr.Column():
            api_key = gr.Textbox(label="Eumelos API Key", type="password", placeholder="eum_...")
            prompt = gr.Textbox(
                label="Prompt (wrap speech in <d>[English] ...</d>)",
                lines=4,
                value="Vertical 9:16 handheld smartphone UGC in a sunlit home office. A founder smiles warmly at camera: <d>[English] Twenty cents per spoken clip, zero monthly subscription, and credits that never expire.</d>",
            )
            with gr.Row():
                aspect = gr.Radio(["9:16", "16:9"], value="9:16", label="Aspect Ratio")
                duration = gr.Radio([5, 8, 10], value=5, label="Duration (sec)")
            with gr.Row():
                style = gr.Dropdown(
                    ["ugc_handheld", "studio_35mm", "stylized_3d", "anime_2d", "auto"],
                    value="ugc_handheld",
                    label="Style",
                )
                auto_split = gr.Checkbox(value=False, label="2-Shot Auto-Split (for 8s/10s)")
            run_btn = gr.Button("Generate Video ($0.040/sec)", variant="primary")
        with gr.Column():
            out_video = gr.Video(label="Rendered MP4")
            out_status = gr.Textbox(label="Job Telemetry", interactive=False)

    run_btn.click(
        generate_clip,
        inputs=[api_key, prompt, aspect, duration, style, auto_split],
        outputs=[out_video, out_status],
    )

if __name__ == "__main__":
    demo.launch()
