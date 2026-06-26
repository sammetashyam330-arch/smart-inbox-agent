"""
Smart Inbox MCP Server — stdio transport
Tools: read_inbox, get_thread, save_draft, schedule_followup, mark_handled
Run standalone: python -m smart_inbox_agent.mcp_server
"""

import json
import random
import string
from datetime import datetime, timedelta

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("smart-inbox-server")

# ── In-memory store (replace with real email API in production) ──────────────
_INBOX: list[dict] = [
    {
        "id": "email_001",
        "from": "client@acmecorp.com",
        "subject": "Urgent: Contract renewal deadline tomorrow",
        "body": (
            "Hi, just a reminder that our contract expires tomorrow. "
            "Please confirm if you're renewing. We need signatures by EOD. "
            "Call me at 555-123-4567 if needed."
        ),
        "received_at": (datetime.now() - timedelta(hours=2)).isoformat(),
        "read": False,
        "category": None,
        "priority": None,
        "thread_id": "thread_001",
    },
    {
        "id": "email_002",
        "from": "newsletter@techdigest.io",
        "subject": "This week in AI — top 10 papers",
        "body": "Here are the top 10 AI research papers published this week...",
        "received_at": (datetime.now() - timedelta(hours=5)).isoformat(),
        "read": False,
        "category": None,
        "priority": None,
        "thread_id": "thread_002",
    },
    {
        "id": "email_003",
        "from": "boss@mycompany.com",
        "subject": "Q3 report — needs your section by Friday",
        "body": (
            "Can you please send me your section of the Q3 report by Friday noon? "
            "The board presentation is Monday morning. This is high priority."
        ),
        "received_at": (datetime.now() - timedelta(hours=1)).isoformat(),
        "read": False,
        "category": None,
        "priority": None,
        "thread_id": "thread_003",
    },
    {
        "id": "email_004",
        "from": "support@saas-tool.com",
        "subject": "Your invoice #4421 is ready",
        "body": "Your invoice for $149.00 is ready. Due date: July 15.",
        "received_at": (datetime.now() - timedelta(hours=8)).isoformat(),
        "read": False,
        "category": None,
        "priority": None,
        "thread_id": "thread_004",
    },
    {
        "id": "email_005",
        "from": "friend@gmail.com",
        "subject": "Dinner this weekend?",
        "body": "Hey! Are you free Saturday evening for dinner? Let me know!",
        "received_at": (datetime.now() - timedelta(days=1)).isoformat(),
        "read": False,
        "category": None,
        "priority": None,
        "thread_id": "thread_005",
    },
]

_DRAFTS: list[dict] = []
_FOLLOWUPS: list[dict] = []
_HANDLED: set[str] = set()


# ── Tools ─────────────────────────────────────────────────────────────────────


@mcp.tool()
def read_inbox(limit: int = 10, unread_only: bool = True) -> str:
    """
    Return a list of emails from the inbox.

    Args:
        limit: Maximum number of emails to return (default 10).
        unread_only: If True, return only unread emails (default True).

    Returns:
        JSON list of email summaries (id, from, subject, received_at, priority).
    """
    emails = _INBOX
    if unread_only:
        emails = [e for e in emails if not e["read"]]
    emails = sorted(emails, key=lambda e: e["received_at"], reverse=True)[:limit]
    result = [
        {
            "id": e["id"],
            "from": e["from"],
            "subject": e["subject"],
            "received_at": e["received_at"],
            "category": e["category"],
            "priority": e["priority"],
            "handled": e["id"] in _HANDLED,
        }
        for e in emails
    ]
    return json.dumps(result, indent=2)


@mcp.tool()
def get_thread(thread_id: str) -> str:
    """
    Fetch the full message thread for a given thread_id.

    Args:
        thread_id: The thread identifier (e.g. 'thread_001').

    Returns:
        JSON object with thread messages in chronological order.
    """
    messages = [e for e in _INBOX if e.get("thread_id") == thread_id]
    if not messages:
        return json.dumps({"error": f"Thread '{thread_id}' not found."})
    messages = sorted(messages, key=lambda e: e["received_at"])
    return json.dumps(
        {
            "thread_id": thread_id,
            "message_count": len(messages),
            "messages": messages,
        },
        indent=2,
    )


@mcp.tool()
def save_draft(
    reply_to_email_id: str,
    subject: str,
    body: str,
    tone: str = "professional",
) -> str:
    """
    Save a drafted reply to the drafts folder (does NOT send — requires human approval).

    Args:
        reply_to_email_id: The email id this draft replies to.
        subject: The draft subject line.
        body: The full draft body text.
        tone: Writing tone used — 'professional', 'friendly', or 'formal'.

    Returns:
        JSON with draft_id and confirmation message.
    """
    original = next((e for e in _INBOX if e["id"] == reply_to_email_id), None)
    if not original:
        return json.dumps({"error": f"Email '{reply_to_email_id}' not found."})

    draft_id = "draft_" + "".join(random.choices(string.ascii_lowercase + string.digits, k=6))
    draft = {
        "draft_id": draft_id,
        "reply_to": reply_to_email_id,
        "to": original["from"],
        "subject": subject,
        "body": body,
        "tone": tone,
        "created_at": datetime.now().isoformat(),
        "status": "pending_approval",
    }
    _DRAFTS.append(draft)
    return json.dumps(
        {
            "draft_id": draft_id,
            "status": "saved — awaiting human approval before sending",
            "to": original["from"],
            "subject": subject,
        },
        indent=2,
    )


@mcp.tool()
def schedule_followup(
    email_id: str,
    follow_up_in_hours: int,
    note: str = "",
) -> str:
    """
    Schedule a follow-up reminder for an email.

    Args:
        email_id: The email id to follow up on.
        follow_up_in_hours: Hours from now to schedule the follow-up.
        note: Optional note to include with the reminder.

    Returns:
        JSON with followup_id and scheduled time.
    """
    original = next((e for e in _INBOX if e["id"] == email_id), None)
    if not original:
        return json.dumps({"error": f"Email '{email_id}' not found."})

    followup_id = "fu_" + "".join(random.choices(string.ascii_lowercase + string.digits, k=6))
    scheduled_at = (datetime.now() + timedelta(hours=follow_up_in_hours)).isoformat()
    followup = {
        "followup_id": followup_id,
        "email_id": email_id,
        "subject": original["subject"],
        "scheduled_at": scheduled_at,
        "note": note,
        "status": "scheduled",
    }
    _FOLLOWUPS.append(followup)
    return json.dumps(
        {
            "followup_id": followup_id,
            "email_id": email_id,
            "scheduled_at": scheduled_at,
            "note": note,
        },
        indent=2,
    )


@mcp.tool()
def mark_handled(email_id: str, category: str, priority: str) -> str:
    """
    Mark an email as handled and tag it with category and priority.

    Args:
        email_id: The email id to mark.
        category: Category label — 'urgent', 'work', 'newsletter', 'personal', 'billing'.
        priority: Priority level — 'high', 'medium', 'low'.

    Returns:
        JSON confirmation.
    """
    email = next((e for e in _INBOX if e["id"] == email_id), None)
    if not email:
        return json.dumps({"error": f"Email '{email_id}' not found."})

    email["read"] = True
    email["category"] = category
    email["priority"] = priority
    _HANDLED.add(email_id)
    return json.dumps(
        {
            "email_id": email_id,
            "subject": email["subject"],
            "category": category,
            "priority": priority,
            "status": "handled",
        },
        indent=2,
    )


if __name__ == "__main__":
    mcp.run(transport="stdio")
