# Eumelos Batch AI Video & Lip-Sync Generator

Batch-generate 768p AI videos with native 48kHz spoken lip-sync audio via **[Eumelos](https://eumelos.com)** (`api.eumelos.com`).

## Why Use This Actor

- **Pay-as-you-go pricing (`$0.040/sec`):** `$0.20` per 5s clip, `$0.40` per 10s clip. No monthly subscriptions and prepaid credits never expire.
- **Native multilingual lip-sync:** Wrap spoken lines in `<d>[English] exact words</d>` (or `[Hindi]`, `[Spanish]`, etc.).
- **Batch concurrency:** Renders up to 3 prompts in parallel and writes every completed job's `video_url`, `job_id`, `billed_usd`, and `seed` directly to the Apify dataset.
- **Built-in safety net:** Failed renders auto-refund on Eumelos; 1-click Glitch Refunds available within 24 hours.

## Input

| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `eumelosApiKey` | String (secret) | Yes | Your API key from [eumelos.com/account](https://eumelos.com/account) (`eum_...`) |
| `prompts` | String[] | Yes | List of video prompts to render in batch |
| `aspectRatio` | `"9:16"` \| `"16:9"` | No | Output aspect ratio (default: `"9:16"`) |
| `durationSec` | `5` \| `8` \| `10` | No | Clip duration in seconds (default: `5`) |
| `style` | String | No | `ugc_handheld`, `studio_35mm`, `stylized_3d`, `anime_2d`, or `auto` |
| `autoSplit` | Boolean | No | Enable 2-shot multi-cut stitching for `8s`/`10s` scenes (default: `false`) |

## Output

Each item pushed to the default dataset contains:

```json
{
  "index": 1,
  "job_id": "vid_abc123...",
  "status": "completed",
  "video_url": "https://api.eumelos.com/media/vid_abc123....mp4",
  "billed_usd": 0.2,
  "seed": 123456789,
  "duration_sec": 5.04,
  "prompt": "..."
}
```

*Note: Temporary MP4 URLs on `api.eumelos.com` remain downloadable for 72 hours.*
