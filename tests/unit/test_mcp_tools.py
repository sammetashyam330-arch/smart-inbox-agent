"""Unit tests for MCP tool logic (in-memory store)."""
import json
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))


def test_read_inbox_returns_emails():
    from smart_inbox_agent.mcp_server import read_inbox
    result = json.loads(read_inbox(limit=10, unread_only=False))
    assert isinstance(result, list)
    assert len(result) > 0
    assert "id" in result[0]
    assert "subject" in result[0]


def test_get_thread_valid():
    from smart_inbox_agent.mcp_server import get_thread
    result = json.loads(get_thread("thread_001"))
    assert result["thread_id"] == "thread_001"
    assert result["message_count"] >= 1


def test_get_thread_invalid():
    from smart_inbox_agent.mcp_server import get_thread
    result = json.loads(get_thread("thread_999"))
    assert "error" in result


def test_save_draft():
    from smart_inbox_agent.mcp_server import save_draft
    result = json.loads(save_draft("email_001", "Re: Contract renewal", "Thank you, we will renew."))
    assert "draft_id" in result
    assert result["status"].startswith("saved")


def test_mark_handled():
    from smart_inbox_agent.mcp_server import mark_handled
    result = json.loads(mark_handled("email_002", "newsletter", "low"))
    assert result["status"] == "handled"
    assert result["category"] == "newsletter"


def test_schedule_followup():
    from smart_inbox_agent.mcp_server import schedule_followup
    result = json.loads(schedule_followup("email_003", 24, "Send Q3 section"))
    assert "followup_id" in result
    assert "scheduled_at" in result
