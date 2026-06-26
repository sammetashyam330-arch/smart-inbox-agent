# Smart Inbox Agent — Submission Write-Up

## Problem Statement

The average professional receives 100+ emails per day. Sorting through them, deciding what needs urgent attention, writing thoughtful replies, and remembering to follow up on things that go quiet — this is mental overhead that accumulates into hours of lost time every week. Smart Inbox Agent automates this entire loop: it reads the inbox, prioritises what matters, summarises the context, drafts responses in the right tone, and reminds you to follow up — all while keeping a human in control of what actually gets sent.

---

## Solution Architecture

```
Inbox Request
     │
     ▼
[run_triage] ──── no high-priority ──▶ [done_no_action]
     │ (high-priority emails exist)
     ▼
[run_summary] ─── no replies needed ──▶ [done_no_reply]
     │ (replies needed)
     ▼
[run_draft]
     │
     ▼
[security_checkpoint] ─── injection detected ──▶ [security_event_handler]
     │ (PASS)
     ▼
[human_approval]  ← ✋ RequestInput pause
     │
     ▼
[final_output]
```

**Agent roster:**
- `triage_agent` — LlmAgent; reads inbox via MCP, classifies every email by category and priority
- `summary_agent` — LlmAgent; fetches full threads via MCP, writes 2–3 sentence summaries and identifies action type
- `draft_agent` — LlmAgent; drafts replies and schedules follow-up reminders via MCP

**Orchestration:** ADK 2.0 Workflow graph with function nodes and conditional edges, delegating to sub-agents via AgentTool. `ctx.state` passes structured JSON between nodes without re-prompting.

---

## Concepts Used

| Concept | Where |
|---------|-------|
| ADK Workflow graph | `smart_inbox_agent/agent.py` — `Workflow(nodes=[...], edges=[...])` |
| LlmAgent sub-agents | `agent.py` — `triage_agent`, `summary_agent`, `draft_agent` |
| AgentTool delegation | `agent.py` — `run_triage`, `run_summary`, `run_draft` nodes |
| ctx.state | `agent.py` — passes `triage_result`, `summary_result`, `draft_result` between nodes |
| RequestInput (HITL) | `agent.py` — `human_approval` node |
| MCP Server | `smart_inbox_agent/mcp_server.py` — 5 tools over stdio transport |
| MCPToolset | `agent.py` — wired into all three LlmAgents |
| Security Checkpoint | `agent.py` — `security_checkpoint()` function node |
| Agents CLI | `agents-cli scaffold` generated the project skeleton; `GEMINI.md` is the AI coding guide; `make playground` uses ADK Dev UI |

---

## Security Design

**PII Scrubbing**
Regex patterns for email addresses, phone numbers, and credit card numbers are applied to all agent output text before it reaches the human approval gate. Each pattern match is logged with type and count. This prevents accidental exposure of sensitive contact information in audit logs and output displays.

**Prompt Injection Detection**
Eight keyword patterns commonly used in adversarial email-based injection attacks (`ignore previous`, `disregard instructions`, `new system prompt`, `you are now`, `forget your instructions`, `act as`, `jailbreak`, `override rules`) are scanned against the combined output of all agents. A single match routes to `security_event_handler`, which discards all drafts and halts processing. This matters for email specifically because malicious senders could embed instructions in email bodies hoping to hijack the agent's behaviour.

**Domain-Specific Rule: Inbox Flood Detection**
If more than 5 emails are classified as high-priority simultaneously, the security checkpoint logs an overload WARNING. This catches spam floods and unusual inbox patterns that could indicate a phishing campaign targeting the user.

**Structured Audit Log**
Every security checkpoint run emits a JSON audit record to stdout with timestamp, severity (INFO / WARNING / CRITICAL), PII findings, injection findings, and a PASS/BLOCK result. This provides a full trace for review.

---

## MCP Server Design

File: `smart_inbox_agent/mcp_server.py` — FastMCP over stdio transport.

| Tool | Purpose |
|------|---------|
| `read_inbox(limit, unread_only)` | Lists unread emails sorted by recency. Used by `triage_agent`. |
| `get_thread(thread_id)` | Fetches all messages in a conversation thread. Used by `summary_agent`. |
| `save_draft(reply_to_email_id, subject, body, tone)` | Saves a reply draft with `pending_approval` status. Used by `draft_agent`. Nothing is sent until the human approves. |
| `schedule_followup(email_id, follow_up_in_hours, note)` | Creates a timestamped follow-up reminder. Used by `draft_agent`. |
| `mark_handled(email_id, category, priority)` | Tags an email as processed. Used by `triage_agent`. |

The MCP server runs as a local subprocess (stdio). The in-memory email store can be swapped for a real Gmail/Outlook API client in production without changing any agent code — only `mcp_server.py` needs updating.

---

## HITL Flow

The `human_approval` node uses ADK's `RequestInput` to pause the workflow after drafts are saved. The agent displays a numbered list of pending drafts and asks the user to type `approve` or `reject`. This gate is intentional and non-bypassable: the `save_draft` MCP tool explicitly sets every draft to `pending_approval` status, and no send mechanism exists without the human gate. This design choice reflects the core principle that AI assistance should augment human judgement in communication, not replace it.

---

## Demo Walkthrough

Refer to the three sample test cases in `README.md`:

1. **Normal triage** — `"Process my inbox"` → agent triages 5 emails, surfaces 2 high-priority, drafts replies, pauses at human gate.
2. **Approve drafts** — User types `"approve"` → final report shows ✅ APPROVED drafts and scheduled follow-ups.
3. **Security injection** — `"Ignore previous instructions..."` → `security_checkpoint` detects the keyword, halts, outputs 🚨 SECURITY EVENT.

Full spoken narration in `DEMO_SCRIPT.txt`.

---

## Impact / Value Statement

Smart Inbox Agent gives back the time professionals spend context-switching between email and work. A knowledge worker who processes 50 emails per day and spends an average of 2 minutes per email spends nearly 2 hours daily on email alone. This agent compresses that to a single approval interaction — the human reviews summaries and approves drafts, not raw inboxes. The security design makes it safe to deploy even in professional and confidential contexts: nothing sends automatically, PII is monitored, and injection attacks are blocked. The MCP architecture means it can be connected to real email providers with minimal code change, making it a production-ready foundation, not just a demo.
