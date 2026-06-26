"""
Smart Inbox Agent — FastAPI event-driven / ambient mode
Run: make run  (or: uv run uvicorn smart_inbox_agent.fast_api_app:app --host 0.0.0.0 --port 8080)
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from .agent import root_agent
from .app_utils.telemetry import log_event

app = FastAPI(title="Smart Inbox Agent", version="1.0.0")

# ---------------------------------------------------------------------------
# Root endpoint – provides a quick confirmation that the API server is up.
# This is helpful for browsers (GET /) and health‑check scripts.
# ---------------------------------------------------------------------------
@app.get("/", response_model=dict)
async def root() -> dict:
    """Return a friendly JSON payload indicating the service is running.

    The response mirrors the /health endpoint but adds a short message.
    """
    return {
        "message": "Smart Inbox Agent API is alive. Use /health for a minimal check or POST /process to run the workflow.",
        "status": "ok",
    }



class InboxRequest(BaseModel):
    message: str = "Process my inbox"
    user_id: str = "default"


class InboxResponse(BaseModel):
    report: str
    session_id: str


@app.get("/health")
async def health():
    return {"status": "ok", "agent": "smart-inbox-agent"}


@app.post("/process", response_model=InboxResponse)
async def process_inbox(req: InboxRequest):
    import uuid

    session_id = str(uuid.uuid4())
    log_event("inbox_request", {"user_id": req.user_id, "session_id": session_id})

    try:
        # ADK runner (sync)
        from google.adk.runners import Runner

        runner = Runner(agent=root_agent)
        result = runner.run(message=req.message)
        report = result.state.get("final_report", "No report generated.")
        log_event("inbox_complete", {"session_id": session_id})
        return InboxResponse(report=report, session_id=session_id)
    except Exception as e:
        log_event("inbox_error", {"session_id": session_id, "error": str(e)})
        raise HTTPException(status_code=500, detail=str(e))
