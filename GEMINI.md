# GEMINI.md — Smart Inbox Agent Coding Guide

## Project Overview
Smart Inbox Agent is an ADK 2.0 multi-agent system that triages emails, summarises threads, drafts replies, and schedules follow-ups — with a security checkpoint and human approval gate before any reply is sent.

## Key Files
| File | Purpose |
|------|---------|
| `smart_inbox_agent/agent.py` | Workflow graph + all agents + function nodes |
| `smart_inbox_agent/config.py` | Model + feature flag config (reads from .env) |
| `smart_inbox_agent/mcp_server.py` | MCP stdio server with 5 email tools |
| `smart_inbox_agent/fast_api_app.py` | FastAPI ambient/event-driven mode |
| `pyproject.toml` | Pinned dependencies |
| `Makefile` | Build commands |

## Architecture
```
Inbox Request
     │
     ▼
[run_triage] ──── no high-priority ──▶ [done_no_action]
     │
     ▼ (high-priority emails exist)
[run_summary] ─── no replies needed ──▶ [done_no_reply]
     │
     ▼ (replies needed)
[run_draft]
     │
     ▼
[security_checkpoint] ─── injection detected ──▶ [security_event_handler]
     │
     ▼ (PASS)
[human_approval]  ← RequestInput pause (human types approve/reject)
     │
     ▼
[final_output]
```

## Agents
- **triage_agent** — reads inbox, tags each email with category + priority
- **summary_agent** — fetches full threads, writes 2-3 sentence summaries
- **draft_agent** — writes reply drafts, schedules follow-ups via MCP

## MCP Tools (in `mcp_server.py`)
- `read_inbox` — list unread emails
- `get_thread` — fetch a full conversation thread
- `save_draft` — save a draft reply (pending_approval status)
- `schedule_followup` — set a follow-up reminder
- `mark_handled` — tag email with category + priority

## Security Node
`security_checkpoint()` in `agent.py`:
- PII scrub: email addresses, phone numbers, credit card numbers (regex)
- Injection detection: 8 keyword patterns → SECURITY_EVENT route
- Domain rule: >5 high-priority emails triggers overload WARNING
- Structured JSON audit log on every run (stdout)

## Environment Variables
```
GOOGLE_API_KEY=...          # from aistudio.google.com/apikey
GOOGLE_GENAI_USE_VERTEXAI=False
GEMINI_MODEL=gemini-2.5-flash   # or gemini-2.5-flash-lite for higher quota
```

## Commands
```bash
make install      # uv sync
make playground   # ADK Dev UI at http://localhost:18081
make run          # FastAPI server at http://localhost:8080
make test         # pytest
make lint         # ruff
```

## Windows Note
`make playground` may crash on Windows due to `*` wildcard expansion. Use instead:
```powershell
uv run adk web smart_inbox_agent --host 127.0.0.1 --port 18081 --reload_agents
```

## Pinned Dependency Ranges
```
google-adk[gcp]>=2.0.0,<3.0.0
mcp>=1.0.0,<2.0.0
fastapi>=0.110,<1.0
uvicorn>=0.29,<1.0
```
Never use `gemini-1.5-*` — those models are retired (404).
