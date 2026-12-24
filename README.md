# Eumelos Automation Kit (CLI + MCP Server + n8n & Make.com Templates)

Plug-and-play batch video & lip-sync automation tools for **[Eumelos](https://eumelos.com)** (`api.eumelos.com`).

- **Exact nominal pricing:** `$0.040/sec` (`5s = $0.20`, `10s = $0.40`) — no monthly subscription, credits never expire.
- **Built-in safety net:** Failed renders auto-refund; 1-click self-serve Glitch Refunds (up to 2/account within 24h).

## What's Inside

1. **`eumelos_cli.py`** — Zero-dependency Python CLI for single renders and concurrent CSV batch UGC runs (`manifest.csv` + MP4 downloads).
2. **`eumelos_mcp_server.py`** — MCP server exposing `generate_video`, `check_video_status`, and `enhance_video_prompt` to Claude Desktop, Cursor, and AI agents.
3. **`templates/n8n/eumelos-n8n-sheets-to-drive-slack.json`** — Google Sheets → `POST /v1/videos/generate` → Webhook → Google Drive + Slack.
4. **`templates/make/eumelos-make-batch-ugc-10x-blueprint.json`** — 10-variant 9:16 UGC hook batch generator ($2.00 total run).

## Quickstart: Batch UGC CLI (Zero Dependencies)

```bash
export EUMELOS_API_KEY="eum_your_key_here"

# Preview cost without spending credits
python3 eumelos_cli.py batch examples/ugc_hooks_10.csv --dry-run

# Render all 10 spoken 9:16 UGC hooks ($2.00 total)
python3 eumelos_cli.py batch examples/ugc_hooks_10.csv --out ./renders --concurrency 3
```

## Quickstart: MCP Server (Claude Desktop / Cursor)

```bash
pip install ".[mcp]"
```

Add to your MCP config (`claude_desktop_config.json` or `.cursor/mcp.json`):

```json
{
  "mcpServers": {
    "eumelos-video": {
      "command": "python3",
      "args": ["/absolute/path/to/eumelos_mcp_server.py"],
      "env": {
        "EUMELOS_API_KEY": "eum_your_key_here"
      }
    }
  }
}
```

## Glama MCP Server Listing

Eumelos MCP server on Glama: https://glama.ai/mcp/servers/premantchaudhari/eumelos-automation-kit

On Glama you can browse the server's tools, check its quality score, and test it online using [MCP Inspector](https://glama.ai/mcp/inspector) before installing locally.

## Quickstart: n8n & Make.com

- **n8n:** Import `templates/n8n/eumelos-n8n-sheets-to-drive-slack.json`, set `EUMELOS_API_KEY`, connect Google Sheets/Drive/Slack, and copy your Production Webhook URL into the HTTP Request node.
- **Make.com:** Create a new scenario → click `...` → **Import Blueprint** → upload `templates/make/eumelos-make-batch-ugc-10x-blueprint.json` and paste your API key in Modules 3 and 5.

Get an API key at [eumelos.com/account](https://eumelos.com/account) (1 free 5s Google-verified preview or `$9` Starter pack = 45 clips).
