"""Basic telemetry helpers — structured stdout logging."""
import json
from datetime import datetime


def log_event(event_type: str, data: dict) -> None:
    print(json.dumps({"ts": datetime.now().isoformat(), "event": event_type, **data}), flush=True)
