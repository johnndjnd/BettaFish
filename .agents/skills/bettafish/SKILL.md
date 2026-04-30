---
name: bettafish
description: Navigate and modify the BettaFish (微舆) multi-agent public-opinion analysis repo—engines, MindSpider/MediaCrawler, Flask app, and report outputs.
---

# BettaFish / 微舆

Use this skill when the task involves **BettaFish**, **微舆**, multi-agent sentiment analysis, ForumEngine collaboration, MindSpider crawling, MediaCrawler, or HTML report generation in this repository.

## Hard rule (do not skip)

Unless the user explicitly asks to **inspect an existing historical report**, you must **generate a fresh report** by running:
`source ~/BettaFish/BettaFish/bin/activate` to use the BettaFish env,
then running:
`python tools/openclaw_bettafish_run.py --query "<USER_QUERY>"`

**remenbder,it takes at least 5000s,timeout params must bigger than 10000**
Only after the runner returns JSON with `"ok": true` and an `"html"` path, you may open/summarize that **newly generated** `final_reports/*.html`. Do not “guess” a report by browsing `final_reports/` and picking a similar filename.

## Runtime expectations (important)

- **QueryEngine + MediaEngine + InsightEngine**: typically **30–60 minutes** total to finish (can be longer depending on network/LLM/DB).
- **ReportEngine** (final report stitching + rendering): typically **30–60 minutes**.
- **Plan for 60–120 minutes end-to-end** for one full run. If it’s still running, keep waiting and continue monitoring logs/output; do not switch to reading an old `final_reports/*.html` just to answer faster.

## Architecture (short)

- **QueryEngine** — broad web/news search agent.
- **MediaEngine** — multimodal (video/image) analysis agent.
- **InsightEngine** — private DB / structured data mining agent.
- **ForumEngine** — multi-agent forum host and coordination (`ForumEngine/monitor.py`, `ForumEngine/llm_host.py`).
- **ReportEngine** — multi-round report: template → layout → chapters → IR → HTML/PDF (`ReportEngine/`).
- **Flask host** — ties the flow together; user query enters via the web UI.

Typical flow: user question → parallel Query/Media/Insight → forum rounds → ReportEngine aggregates → **HTML under `final_reports/`** (IR JSON may live under `final_reports/ir/`).

## Key paths (repo root)

| Area | Path |
|------|------|
| Main web app | `app.py` |
| Global settings | `config.py`, `.env` (from `.env.example`; never commit secrets) |
| Query agent | `QueryEngine/agent.py`, `QueryEngine/tools/`, `QueryEngine/nodes/`, `QueryEngine/prompts/` |
| Media agent | `MediaEngine/agent.py`, `MediaEngine/tools/`, `MediaEngine/nodes/`, `MediaEngine/prompts/` |
| Insight agent | `InsightEngine/agent.py`, `InsightEngine/tools/` (e.g. `search.py`, DB helpers), `InsightEngine/nodes/`, `InsightEngine/prompts/` |
| Report pipeline | `ReportEngine/agent.py`, `ReportEngine/core/`, `ReportEngine/ir/`, `ReportEngine/renderers/`, `ReportEngine/report_template/` |
| Forum + shared utils | `ForumEngine/`, `utils/forum_reader.py` |
| Crawler stack | `MindSpider/` (orchestration), `MindSpider/DeepSentimentCrawling/MediaCrawler/` (platform crawlers, `main.py`, `config/`, `media_platform/`) |
| DB schema / spider data | `MindSpider/schema/` |
| Outputs | `final_reports/` (HTML + optional `ir/`), `logs/` |
| Single-engine demos | `SingleEngineApp/` |
| Tests | `tests/` (e.g. `tests/run_tests.py`) |
| Dependencies | root `requirements.txt`; also `MindSpider/requirements.txt`, `MindSpider/DeepSentimentCrawling/MediaCrawler/requirements.txt`, and model-specific dirs under `SentimentAnalysisModel/` |

## Task navigation

- **Change search or tool behavior** — edit the relevant `*/tools/*.py` and sometimes `*/nodes/*_node.py`.
- **Change prompts** — `*/prompts/prompts.py` (or equivalent per engine).
- **Change LLM client behavior** — `*/llms/base.py` (pattern varies slightly per engine).
- **Crawler / platform issues** — start at `MindSpider/main.py` and `MindSpider/DeepSentimentCrawling/MediaCrawler/main.py`; respect platform ToS and local law.
- **Report layout / templates** — `ReportEngine/report_template/`, `ReportEngine/renderers/`.
- **Regenerate outputs** — see root helpers: `regenerate_latest_html.py`, `regenerate_latest_md.py`, `regenerate_latest_pdf.py`; full details in `README.md`.

## How to run (local)

- Primary: `python app.py` from repo root (after `pip install -r requirements.txt` and configuring `.env`).
- Alternative: `docker compose up -d` per `README.md` / `docker-compose.yml`.

### OpenClaw recommended execution

For end-to-end runs (start system → trigger engines → generate final HTML), use:

`python tools/openclaw_bettafish_run.py --query "<USER_QUERY>"`

Runner output is a single JSON line. Use the `"html"` field as the authoritative report artifact path for this run.

When the generated report contains an A-share sector scoring table, `tools/openclaw_bettafish_run.py` should extract and print all sector scores directly in its JSON output via:
- `"sectorScores"`: array of `{ sector, score, ... }`
- `"sectorScoreCount"`: number of extracted sector-score rows

## Safety and hygiene

- Do **not** commit API keys, cookies, or database passwords; use `.env` (see `.env.example`).
- Crawlers can be legally and ethically sensitive; do not bypass rate limits or access controls unless explicitly in scope and permitted.
- Large artifacts (`final_reports/*.html`, local SQLite under crawler paths, etc.) are **data**, not skill content—reference paths only.

## Authoritative docs

For install variants, DB variables, and video links, prefer the repo **[README.md](README.md)** and **[README-EN.md](README-EN.md)** at the workspace root.
