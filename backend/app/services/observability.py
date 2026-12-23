import logging
import uuid
import hashlib
import hmac
from contextlib import contextmanager, nullcontext
from typing import Any, Optional

from app.config import settings

logger = logging.getLogger("insureai")


class _SafeContext:
    """Keep telemetry failures outside the customer request path."""

    def __init__(self, context):
        self.context = context
        self.entered = False

    def __enter__(self):
        try:
            value = self.context.__enter__()
            self.entered = True
            return value
        except Exception as exc:
            logger.warning("[Langfuse] Observation start failed: %s", exc)
            return None

    def __exit__(self, exc_type, exc_value, traceback):
        if self.entered:
            try:
                self.context.__exit__(exc_type, exc_value, traceback)
            except Exception as exc:
                logger.warning("[Langfuse] Observation end failed: %s", exc)
        return False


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
                environment=settings.APP_ENV,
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

    def shutdown(self):
        if self.enabled and self.client is not None:
            try:
                self.client.shutdown()
            except Exception as exc:
                logger.debug("[Langfuse] Shutdown failed and was ignored: %s", exc)

    @contextmanager
    def trace_query(self, request_id: str, customer_number: str, question_length: int):
        """Trace one turn without exporting insurance questions or customer records."""
        if not self.enabled or self.client is None:
            yield None
            return

        try:
            from langfuse import propagate_attributes

            user_id = hmac.new(
                settings.SECRET_KEY.encode(), customer_number.encode(), hashlib.sha256
            ).hexdigest()[:24]
            trace_id = self.client.create_trace_id(seed=request_id)
            context = self.client.start_as_current_observation(
                as_type="span",
                name="answer-insurance-question",
                trace_context={"trace_id": trace_id},
                input={"question_length": question_length},
                metadata={"request_id": request_id, "feature": "insurance_query"},
            )
        except Exception as exc:
            logger.warning("[Langfuse] Trace setup failed: %s", exc)
            yield None
            return

        with _SafeContext(context) as root:
            if root is None:
                yield None
                return
            try:
                attributes = _SafeContext(propagate_attributes(user_id=user_id, metadata={"feature": "insurance_query"}))
            except Exception as exc:
                logger.warning("[Langfuse] Attribute setup failed: %s", exc)
                attributes = nullcontext()
            with attributes:
                yield root

    def step(self, name: str, *, as_type: str = "span", **kwargs):
        if not self.enabled or self.client is None:
            return nullcontext(None)
        try:
            return _SafeContext(self.client.start_as_current_observation(name=name, as_type=as_type, **kwargs))
        except Exception as exc:
            logger.warning("[Langfuse] Observation setup failed: %s", exc)
            return nullcontext(None)

    @staticmethod
    def update(observation, **kwargs):
        if observation is not None:
            try:
                observation.update(**kwargs)
            except Exception as exc:
                logger.warning("[Langfuse] Observation update failed: %s", exc)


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
