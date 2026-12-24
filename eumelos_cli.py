#!/usr/bin/env python3
"""Eumelos Batch UGC & Video CLI — zero external dependencies (Python 3.10+ stdlib).

Usage:
  export EUMELOS_API_KEY="eum_..."
  python3 eumelos_cli.py render "A founder speaks excitedly to camera..." --aspect 9:16 --duration 5
  python3 eumelos_cli.py batch examples/ugc_hooks_10.csv --out ./renders --concurrency 3
  python3 eumelos_cli.py batch examples/ugc_hooks_10.csv --dry-run
"""

from __future__ import annotations

import argparse
import concurrent.futures
import csv
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional

API_BASE = os.environ.get("EUMELOS_API_BASE", "https://api.eumelos.com").rstrip("/")
PRICE_PER_SEC = 0.040


def _api_request(
    method: str,
    path: str,
    api_key: str,
    payload: Optional[Dict[str, Any]] = None,
    timeout: int = 45,
) -> Dict[str, Any]:
    url = f"{API_BASE}{path}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Accept": "application/json",
        "User-Agent": "eumelos-automation-kit/0.1.0",
    }
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code} on {method} {path}: {body}") from exc


def _download_file(url: str, dest: Path, timeout: int = 120) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": "eumelos-automation-kit/0.1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        dest.write_bytes(resp.read())


def render_single(
    *,
    api_key: str,
    prompt: str,
    out_path: Path,
    aspect_ratio: str = "9:16",
    duration_sec: float = 5.0,
    style: str = "ugc_handheld",
    enhance_prompt: bool = True,
    auto_split: bool = False,
    seed: Optional[int] = None,
    poll_interval: float = 4.0,
    poll_timeout: float = 480.0,
) -> Dict[str, Any]:
    payload: Dict[str, Any] = {
        "model": "minimax-h3-pro",
        "prompt": prompt,
        "aspect_ratio": aspect_ratio,
        "duration_sec": duration_sec,
        "style": style,
        "enhance_prompt": enhance_prompt,
        "auto_split": auto_split,
    }
    if seed is not None:
        payload["seed"] = seed

    created = _api_request("POST", "/v1/videos/generate", api_key, payload=payload)
    job_id = created["id"]
    deadline = time.monotonic() + poll_timeout

    while True:
        status_resp = _api_request("GET", f"/v1/videos/{job_id}", api_key)
        status = status_resp.get("status")
        if status == "completed":
            video_url = status_resp.get("video_url")
            if not video_url:
                raise RuntimeError(f"Job {job_id} completed without video_url")
            out_path.parent.mkdir(parents=True, exist_ok=True)
            _download_file(video_url, out_path)
            return {
                "job_id": job_id,
                "status": "completed",
                "file": str(out_path),
                "video_url": video_url,
                "billed_usd": created.get("billed_usd", round(duration_sec * PRICE_PER_SEC, 4)),
                "seed": status_resp.get("seed", created.get("seed")),
                "duration_sec": status_resp.get("duration_sec", duration_sec),
            }
        if status in ("failed", "error", "canceled"):
            raise RuntimeError(f"Job {job_id} failed: {status_resp.get('error', status_resp)}")
        if time.monotonic() > deadline:
            raise TimeoutError(f"Job {job_id} did not finish within {int(poll_timeout)}s")
        time.sleep(poll_interval)


def load_batch_rows(csv_path: Path) -> List[Dict[str, str]]:
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        rows = [row for row in reader if (row.get("prompt") or "").strip()]
    if not rows:
        raise SystemExit(f"No valid rows with a 'prompt' column found in {csv_path}")
    return rows


def cmd_render(args: argparse.Namespace) -> int:
    api_key = args.api_key or os.environ.get("EUMELOS_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("Missing EUMELOS_API_KEY. Set env var or pass --api-key.")
    out_path = Path(args.out)
    print(f"[eumelos] Submitting {args.duration_sec:g}s ({args.aspect}) render...")
    result = render_single(
        api_key=api_key,
        prompt=args.prompt,
        out_path=out_path,
        aspect_ratio=args.aspect,
        duration_sec=args.duration_sec,
        style=args.style,
        enhance_prompt=not args.no_enhance,
        auto_split=args.auto_split,
        seed=args.seed,
    )
    print(f"[eumelos] Done -> {result['file']} (job={result['job_id']}, cost=${result['billed_usd']:.2f})")
    return 0


def cmd_batch(args: argparse.Namespace) -> int:
    rows = load_batch_rows(Path(args.csv_file))
    total_est = sum(float(r.get("duration_sec") or args.duration) * PRICE_PER_SEC for r in rows)

    if args.dry_run:
        print(f"[dry-run] {len(rows)} clips queued from {args.csv_file} | Estimated cost: ${total_est:.2f}")
        for idx, r in enumerate(rows, 1):
            hid = (r.get("hook_id") or f"clip_{idx:02d}").strip()
            dur = float(r.get("duration_sec") or args.duration)
            ar = (r.get("aspect_ratio") or args.aspect).strip()
            st = (r.get("style") or args.style).strip()
            print(f"  {idx:02d}. {hid} | {dur:g}s | {ar} | {st} | ${dur * PRICE_PER_SEC:.2f} | {r['prompt'][:72]}...")
        return 0

    api_key = args.api_key or os.environ.get("EUMELOS_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("Missing EUMELOS_API_KEY. Set env var or pass --api-key.")

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"[eumelos] Running batch of {len(rows)} clips (concurrency={args.concurrency}, est=${total_est:.2f})")

    def _run_one(idx: int, row: Dict[str, str]) -> Dict[str, Any]:
        hook_id = (row.get("hook_id") or f"clip_{idx:02d}").strip()
        dur = float(row.get("duration_sec") or args.duration)
        ar = (row.get("aspect_ratio") or args.aspect).strip()
        style = (row.get("style") or args.style).strip()
        auto_split = str(row.get("auto_split") or args.auto_split).strip().lower() in ("1", "true", "yes")
        seed = int(row["seed"]) if (row.get("seed") or "").strip().isdigit() else None
        out_path = out_dir / f"{hook_id}.mp4"
        try:
            res = render_single(
                api_key=api_key,
                prompt=row["prompt"].strip(),
                out_path=out_path,
                aspect_ratio=ar,
                duration_sec=dur,
                style=style,
                enhance_prompt=not args.no_enhance,
                auto_split=auto_split,
                seed=seed,
            )
            print(f"  [OK] {hook_id} -> {out_path.name} (${res['billed_usd']:.2f})")
            return {"hook_id": hook_id, **res, "error": ""}
        except Exception as exc:
            print(f"  [FAIL] {hook_id}: {exc}", file=sys.stderr)
            return {
                "hook_id": hook_id,
                "job_id": "",
                "status": "failed",
                "file": "",
                "video_url": "",
                "billed_usd": 0.0,
                "seed": "",
                "duration_sec": dur,
                "error": str(exc),
            }

    results: List[Dict[str, Any]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, min(args.concurrency, 4))) as pool:
        futs = [pool.submit(_run_one, idx, r) for idx, r in enumerate(rows, 1)]
        for fut in concurrent.futures.as_completed(futs):
            results.append(fut.result())

    results.sort(key=lambda x: x["hook_id"])
    manifest_path = out_dir / "manifest.csv"
    with manifest_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["hook_id", "status", "job_id", "file", "billed_usd", "seed", "duration_sec", "video_url", "error"],
        )
        writer.writeheader()
        writer.writerows(results)

    ok_count = sum(1 for r in results if r["status"] == "completed")
    spent = sum(float(r.get("billed_usd") or 0.0) for r in results)
    print(f"[eumelos] Finished: {ok_count}/{len(results)} clips | Total billed: ${spent:.2f} | Manifest: {manifest_path}")
    return 0 if ok_count == len(results) else 1


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="eumelos",
        description="Pay-as-you-go AI video + native lip-sync batch CLI for api.eumelos.com ($0.040/sec).",
    )
    p.add_argument("--api-key", default="", help="Eumelos API key (defaults to EUMELOS_API_KEY env var)")
    sub = p.add_subparsers(dest="command", required=True)

    r = sub.add_parser("render", help="Render a single video clip")
    r.add_argument("prompt", help="Prompt text (wrap spoken dialogue in <d>[English] ...</d>)")
    r.add_argument("--out", default="output.mp4", help="Output MP4 path")
    r.add_argument("--aspect", default="9:16", choices=["9:16", "16:9"])
    r.add_argument("--duration", dest="duration_sec", type=float, default=5.0)
    r.add_argument("--style", default="ugc_handheld")
    r.add_argument("--auto-split", action="store_true", help="Use 2-shot auto-split for 8s-10s scenes")
    r.add_argument("--no-enhance", action="store_true", help="Disable Director prompt enhancement")
    r.add_argument("--seed", type=int, default=None)
    r.set_defaults(func=cmd_render)

    b = sub.add_parser("batch", help="Batch-render clips from a CSV file")
    b.add_argument("csv_file", help="Path to CSV with columns: hook_id,prompt[,aspect_ratio,duration_sec,style,auto_split,seed]")
    b.add_argument("--out", default="./renders", help="Directory for output MP4s and manifest.csv")
    b.add_argument("--aspect", default="9:16", choices=["9:16", "16:9"])
    b.add_argument("--duration", type=float, default=5.0)
    b.add_argument("--style", default="ugc_handheld")
    b.add_argument("--auto-split", action="store_true")
    b.add_argument("--no-enhance", action="store_true")
    b.add_argument("--concurrency", type=int, default=3, help="Parallel renders (1-4)")
    b.add_argument("--dry-run", action="store_true", help="Validate CSV and estimate cost without spending credits")
    b.set_defaults(func=cmd_batch)
    return p


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
