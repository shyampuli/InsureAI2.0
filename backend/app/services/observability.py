import logging
import uuid
from typing import Any, Optional

from app.config import settings

logger = logging.getLogger("insureai")


class Observability:
    """Optional Langfuse integration that can never block business requests."""

    def __init__(self):
        self.enabled = False
        self.client = None

        if not settings.LANGFUSE_ENABLED:
            logger.info("[Langfuse] Disabled by LANGFUSE_ENABLED=false.")
            return

        public_key = settings.LANGFUSE_PUBLIC_KEY.strip()
        secret_key = settings.LANGFUSE_SECRET_KEY.strip()
        host = settings.LANGFUSE_BASE_URL.strip()

        if not public_key or not secret_key:
            logger.info("[Langfuse] Disabled - credentials are not configured.")
            return

        try:
            from langfuse import Langfuse

            self.client = Langfuse(
                public_key=public_key,
                secret_key=secret_key,
                host=host,
            )
            self.enabled = True
            logger.info("[Langfuse] Enabled. Telemetry failures are non-blocking.")
        except Exception as exc:
            # Observability must never prevent FastAPI from starting.
            logger.warning("[Langfuse] Initialization failed; continuing without telemetry: %s", exc)
            self.client = None
            self.enabled = False

    def log_event(self, name: str, data: Optional[dict[str, Any]] = None):
        if not self.enabled or self.client is None:
            return

        try:
            if hasattr(self.client, "start_as_current_observation"):
                with self.client.start_as_current_observation(
                    as_type="span",
                    name=name,
                ) as span:
                    if data and hasattr(span, "update"):
                        span.update(metadata=data)
            elif hasattr(self.client, "trace"):
                trace = self.client.trace(name=name)
                if hasattr(trace, "update"):
                    trace.update(metadata=data or {})
        except Exception as exc:
            # Never propagate telemetry errors into /api/query or voice APIs.
            logger.warning("[Langfuse] Event logging failed; business request continues: %s", exc)

    def flush(self):
        if not self.enabled or self.client is None:
            return
        try:
            if hasattr(self.client, "flush"):
                self.client.flush()
        except Exception as exc:
            logger.debug("[Langfuse] Flush failed and was ignored: %s", exc)


observability = Observability()


def create_request_id() -> str:
    return f"REQ-{uuid.uuid4().hex[:10].upper()}"


def log_insurance_query(
    request_id: str,
    customer: str,
    intent: str,
    language: str,
    duration_ms: float,
    extra: Optional[dict[str, Any]] = None,
):
    data = {
        "request_id": request_id,
        "customer": customer,
        "intent": intent,
        "language": language,
        "duration_ms": round(duration_ms, 2),
    }
    if extra:
        data.update(extra)
    logger.info("[INSUREAI] insurance_query: %s", data)
    observability.log_event("insurance_query", data)
