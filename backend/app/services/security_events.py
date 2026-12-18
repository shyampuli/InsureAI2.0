import json
import logging
from datetime import datetime, timezone
from pathlib import Path


SECURITY_LOG_DIR = Path("logs")
SECURITY_LOG_DIR.mkdir(exist_ok=True)

SECURITY_LOG_FILE = SECURITY_LOG_DIR / "security_events.jsonl"


def log_security_event(
    event_type: str,
    customer_number: str | None = None,
    details: dict | None = None,
):

    event = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event_type": event_type,
        "customer_number": customer_number,
        "details": details or {},
    }

    with SECURITY_LOG_FILE.open(
        "a",
        encoding="utf-8",
    ) as file:

        file.write(
            json.dumps(
                event,
                ensure_ascii=False,
            )
            + "\n"
        )

    logging.getLogger("insureai.security").warning(
        "[SECURITY] %s",
        event,
    )