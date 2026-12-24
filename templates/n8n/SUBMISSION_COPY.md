# Eumelos n8n Template Submission Pack

Ready-to-paste copy for submitting `eumelos-n8n-sheets-to-drive-slack.json` to the official n8n Template Library, r/n8n, and the n8n Community Forum.

## 1. Official n8n Template Library Listing

**Template Name:** Batch AI Video & Native Lip-Sync Pipeline (Google Sheets → Eumelos API → Webhook → Drive & Slack)

**Short Description:**
Automatically turn queued rows in Google Sheets into 768p AI videos with native 48kHz lip-sync audio via Eumelos (`api.eumelos.com`), receive completed clips over webhook, archive the MP4s to Google Drive, and post ready links to Slack—with zero monthly subscriptions (`$0.20` per 5s clip).

**Who is this for:**
Performance marketers, UGC creative agencies, and automation builders who batch-test 10–50 spoken 9:16 ad hooks or localized product clips per week and want predictable pay-as-you-go API costs instead of expiring monthly seats.

**How it works:**

1. **Schedule Trigger** checks your Google Sheet every 5 minutes for rows with `status = queued`.
2. **Submit to Eumelos API** sends each prompt (`9:16` or `16:9`, `5s` or `10s`, continuous or 2-shot) to `POST https://api.eumelos.com/v1/videos` with your n8n webhook URL.
3. **Mark Rendering** logs the returned `job_id` and `billed_usd` back into the sheet.
4. **Webhook: Video Ready** catches the completion callback, downloads the MP4, uploads it to Google Drive, marks the sheet row `done` with the Drive URL, and posts a notification to Slack (or alerts you if a render failed and auto-refunded).

**Setup steps:**

1. Create a pay-as-you-go API key at `https://eumelos.com/account` (starts with `$9` = 45 clips; credits never expire).
2. Add `EUMELOS_API_KEY` to your n8n environment variables.
3. Connect Google Sheets, Google Drive, and Slack credentials and paste your Sheet ID, Drive Folder ID, and Slack Channel ID.
4. Copy the Production URL of the **Webhook: Video Ready** node into `webhook_url` on the **Submit to Eumelos API** node and activate the workflow.

## 2. r/n8n Post

**Title:** Built an async n8n batch video + native lip-sync pipeline (Google Sheets → Webhook → Drive & Slack) at $0.20/clip — free JSON template

**Body:**
Sharing a clean async n8n workflow we built for batch-generating spoken 9:16 UGC ad hooks and localized clips without burning n8n execution timeouts on long polling loops.

**Flow:**

* **Part 1 (Submit):** Schedule Trigger → Google Sheets (`status = queued`) → `POST https://api.eumelos.com/v1/videos` (passes `webhook_url`) → updates Sheet to `rendering` with `job_id` & cost.
* **Part 2 (Callback):** Webhook node catches completion → downloads MP4 → uploads to Google Drive → updates Sheet to `done` + Drive link → posts to Slack (with a separate branch if a job fails and auto-refunds).

**Why we built it this way:**

* Most video APIs force either a $30–$100/mo seat with expiring credits or 3-minute synchronous waits that time out n8n nodes.
* This uses webhook callbacks + pay-as-you-go prepaid billing ($0.040/sec = $0.20 per 5s clip, ~60–95s render time on RTX PRO 6000) with native lip-sync audio (`<d>[English] ...</d>` or Hindi/Spanish/etc.).

Full workflow JSON + Make.com blueprint + zero-dependency Python batch CLI are open-source (MIT): https://github.com/premantchaudhari/eumelos-automation-kit

Happy to answer questions on the webhook pattern or prompt formatting if anyone wants to adapt it for Airtable or Notion.

## 3. n8n Community Forum ("Share Your Workflows")

**Title:** [Template] Async Batch AI Video + Lip-Sync Pipeline (Google Sheets → Webhook → Google Drive & Slack)

**Body:**
Hi everyone—sharing a two-part webhook workflow for anyone automating short-form video / UGC hook generation from Google Sheets (or Airtable).

Instead of holding an n8n worker open with `Wait` loops while GPUs render, the workflow splits cleanly into:

1. **Queue dispatcher** (reads `queued` rows, submits `POST /v1/videos` with `webhook_url`, logs `job_id` + `billed_usd`).
2. **Webhook receiver** (validates `status === "completed"`, downloads the binary MP4, uploads to Google Drive, updates the sheet row, and posts the Drive link to Slack).

Workflow JSON + setup notes are attached (`eumelos-n8n-sheets-to-drive-slack.json`) and also hosted here: https://github.com/premantchaudhari/eumelos-automation-kit. Feedback welcome!
