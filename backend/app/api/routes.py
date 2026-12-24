import logging
import time
import uuid

from fastapi import APIRouter, Depends, File, Header, HTTPException, Request, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from starlette.background import BackgroundTask
from starlette.concurrency import run_in_threadpool

from app.config import settings
from app.db.models import Customer
from app.db.session import get_db
from app.schemas import LoginRequest, QueryRequest, TTSRequest
from app.security import create_access_token, get_current_customer, verify_password
from app.services.content_safety import check_content
from app.services.guardrails import (
    safe_fallback,
    security_health,
    validate_customer_scope,
    validate_input,
    validate_output,
)
from app.services.intent import detect_intent, detect_language
from app.services.observability import log_insurance_query, observability
from app.services.query_engine import query_engine
from app.services.response import generate_response
from app.services.security_events import log_security_event
from app.services.voice import voice_service
from app.services.sarvam_service import NoSpeechDetected, SarvamAPIError, SarvamService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api")


HANDLERS = {
    "policy_summary": query_engine.policy_summary,
    "policy_details": query_engine.policy_details,
    "latest_claim": query_engine.latest_claim,
    "claim_history": query_engine.claim_history,
    "premium_paid": query_engine.premium_paid,
    "premium_due": query_engine.premium_due,
    "payment_history": query_engine.payment_history,
    "coverage": query_engine.coverage,
    "beneficiaries": query_engine.beneficiaries,
    "transactions": query_engine.transactions,
    "renewal": query_engine.renewal,
    "customer_profile": query_engine.customer_profile,
}


@router.post("/auth/login")
async def login(payload: LoginRequest, db: Session = Depends(get_db)):
    customer_number = payload.customer_number.strip()
    customer = db.query(Customer).filter(Customer.customer_number == customer_number).first()
    if not customer or not verify_password(payload.password, customer.password_hash):
        log_security_event("LOGIN_FAILED", customer_number=customer_number, details={"reason": "invalid_credentials"})
        raise HTTPException(status_code=401, detail="Invalid customer number or password.")
    if not customer.is_active:
        raise HTTPException(status_code=403, detail="Customer account is not active.")
    token = create_access_token(customer)
    return {
        "access_token": token,
        "token_type": "bearer",
        "customer": {
            "customer_number": customer.customer_number,
            "full_name": customer.full_name,
            "email": customer.email,
        },
    }


@router.post("/query")
def insurance_query(
    payload: QueryRequest,
    request: Request,
    db: Session = Depends(get_db),
    customer: Customer = Depends(get_current_customer),
):
    request_id = getattr(request.state, "request_id", None) or f"REQ-{uuid.uuid4().hex[:10].upper()}"
    with observability.trace_query(request_id, customer.customer_number, len(payload.question)) as trace:
        result = _insurance_query_impl(payload, request_id, db, customer)
        if trace is not None:
            observability.update(trace,
                output={"intent": result["intent"], "language": result["language"], "answer_length": len(result["answer"])},
                metadata={"latency_ms": result["latency_ms"], "security": "allowed"},
            )
            result["trace_id"] = getattr(trace, "trace_id", request_id)
        return result


def _insurance_query_impl(payload: QueryRequest, request_id: str, db: Session, customer: Customer):
    start_time = time.perf_counter()
    validation = validate_input(payload.question, payload.language)
    if not validation["allowed"]:
        log_security_event("INPUT_GUARDRAIL_BLOCKED", customer.customer_number, {"request_id": request_id, "code": validation["code"]})
        raise HTTPException(status_code=400, detail=validation["reason"])

    question = validation["normalized"]
    scope = validate_customer_scope(question, customer.customer_number)
    if not scope["allowed"]:
        log_security_event("CUSTOMER_SCOPE_BLOCKED", customer.customer_number, {"request_id": request_id})
        raise HTTPException(status_code=403, detail=scope["reason"])

    safety = check_content(question)
    if not safety["safe"]:
        log_security_event("CONTENT_SAFETY_BLOCKED", customer.customer_number, {"request_id": request_id, "category": safety.get("category")})
        raise HTTPException(status_code=400, detail="The request was blocked by the security layer.")

    stage_start = time.perf_counter()
    with observability.step("classify-intent", input={"question_length": len(question)}) as classification:
        language = detect_language(question, payload.language)
        language_ms = (time.perf_counter() - stage_start) * 1000
        intent_start = time.perf_counter()
        intent = detect_intent(question, language)
        intent_ms = (time.perf_counter() - intent_start) * 1000
        if classification is not None:
            observability.update(classification, output={"intent": intent, "language": language},
                                 metadata={"language_ms": round(language_ms, 2), "intent_ms": round(intent_ms, 2)})

    try:
        with observability.step("retrieve-customer-records", as_type="retriever", input={"intent": intent}) as retrieval:
            db_start = time.perf_counter()
            data = HANDLERS[intent](db, customer.id) if intent in HANDLERS else None
            database_ms = (time.perf_counter() - db_start) * 1000
            if retrieval is not None:
                observability.update(retrieval, output={"records_found": len(data) if isinstance(data, list) else int(data is not None)},
                                     metadata={"database_ms": round(database_ms, 2)})
        with observability.step("compose-answer", input={"intent": intent, "language": language}) as composition:
            compose_start = time.perf_counter()
            response = generate_response(question, intent, data, language, payload.response_mode)
            compose_ms = (time.perf_counter() - compose_start) * 1000
            if composition is not None:
                observability.update(composition, output={"answer_length": len(response["answer"])},
                                     metadata={"compose_ms": round(compose_ms, 2)})
        output_check = validate_output(response["answer"], customer.customer_number, response.get("structured"))
        if not output_check["safe"]:
            log_security_event("OUTPUT_GUARDRAIL_BLOCKED", customer.customer_number, {"request_id": request_id, "code": output_check["code"]})
            response["answer"] = safe_fallback(language)
            response["structured"] = None
    except Exception:
        log_security_event("QUERY_ERROR", customer.customer_number, {"request_id": request_id, "intent": intent, "language": language})
        raise HTTPException(status_code=500, detail="We could not retrieve your insurance information right now.")

    duration_ms = (time.perf_counter() - start_time) * 1000
    log_insurance_query(
        request_id,
        customer.customer_number,
        intent,
        language,
        duration_ms,
        extra={"security": "allowed", "language_ms": round(language_ms, 2),
               "intent_ms": round(intent_ms, 2), "database_ms": round(database_ms, 2),
               "compose_ms": round(compose_ms, 2), "total_ms": round(duration_ms, 2)},
    )
    return {
        "success": True,
        "request_id": request_id,
        "trace_id": request_id,
        "customer": customer.customer_number,
        "intent": intent,
        "language": language,
        "answer": response["answer"],
        "structured": response["structured"],
        "blocked": False,
        "latency_ms": round(duration_ms, 2),
    }


# ============================================================================
# VOICE - SPEECH TO TEXT
# ============================================================================

@router.post("/voice/transcribe")
async def transcribe_voice(
    file: UploadFile = File(...),
    x_language: str | None = Header(default=None),
    customer: Customer = Depends(
        get_current_customer
    ),
):
    """
    Convert customer microphone audio into text.

    Frontend:
        POST /api/voice/transcribe

    Expected:
        multipart/form-data

    Field:
        file
    """

    # ------------------------------------------------------------------------
    # Validate file
    # ------------------------------------------------------------------------

    if file is None:
        raise HTTPException(
            status_code=400,
            detail="Audio file is required.",
        )

    max_size = SarvamService.MAX_AUDIO_BYTES
    audio_bytes = await file.read(max_size + 1)

    if not audio_bytes:
        raise HTTPException(
            status_code=400,
            detail="Audio file is empty.",
        )

    if len(audio_bytes) > max_size:
        raise HTTPException(
            status_code=413,
            detail="Audio file is too large.",
        )

    filename = (
        file.filename
        or "recording.webm"
    )

    content_type = (
        file.content_type
        or "audio/webm"
    )

    print(
        "[VOICE STT] "
        f"content_type={content_type} "
        f"size={len(audio_bytes)} "
        f"language={x_language}"
    )

    # ------------------------------------------------------------------------
    # Call Sarvam
    # ------------------------------------------------------------------------

    try:
        with observability.step("speech-to-text", input={"audio_bytes": len(audio_bytes)}) as stt:
            start = time.perf_counter()
            result = await run_in_threadpool(
                voice_service.transcribe,
                audio_bytes=audio_bytes,
                filename=filename,
                language=x_language,
                content_type=content_type,
            )
            stt_ms = (time.perf_counter() - start) * 1000
            observability.update(stt, metadata={"stt_ms": round(stt_ms, 2)})
            logger.info("[VOICE] stt_ms=%.2f", stt_ms)

        print(
            "[VOICE STT SUCCESS] "
            f"language={result.get('language')} "
            f"text_length={len(result.get('text', ''))}"
        )

        return {
            "success": True,
            **result,
        }

    # ------------------------------------------------------------------------
    # Invalid request
    # ------------------------------------------------------------------------

    except NoSpeechDetected:
        raise HTTPException(
            status_code=400,
            detail="No speech was detected. Please speak clearly and try again.",
        )

    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="The recording could not be read. Please record again.",
        )

    # ------------------------------------------------------------------------
    # Sarvam API error
    # ------------------------------------------------------------------------

    except SarvamAPIError as exc:

        logger.warning(
            "Voice transcription provider failure (status=%s, request_id=%s)",
            exc.status_code,
            exc.request_id,
        )

        try:
            log_security_event(
                "VOICE_TRANSCRIPTION_ERROR",
                customer.customer_number,
                {
                    "filename": filename,
                    "provider_status":
                        exc.status_code,
                    "sarvam_request_id":
                        exc.request_id,
                },
            )
        except Exception as log_error:
            print(
                "[VOICE SECURITY LOG ERROR]",
                log_error,
            )

        # Sarvam rejected the audio
        if exc.status_code in (400, 413, 415, 422):
            raise HTTPException(
                status_code=400,
                detail=(
                    "Sarvam rejected the audio request. "
                    "Please try a shorter recording "
                    "and ensure your microphone audio "
                    "is valid."
                ),
            )

        # Invalid / rejected API key
        if exc.status_code in (401, 403):
            raise HTTPException(
                status_code=503,
                detail=(
                    "Sarvam authentication failed. "
                    "Please check SARVAM_API_KEY "
                    "in backend/.env."
                ),
            )

        # Rate limited
        if exc.status_code == 429:
            raise HTTPException(
                status_code=503,
                detail=(
                    "Sarvam speech recognition is "
                    "temporarily rate-limited. "
                    "Please try again in a moment."
                ),
            )

        raise HTTPException(
            status_code=503,
            detail=(
                "Sarvam speech recognition is temporarily unavailable. "
                "Please try again."
            ),
        )

    # ------------------------------------------------------------------------
    # Network / SSL / unexpected provider errors
    # ------------------------------------------------------------------------

    except Exception as exc:

        logger.error("Voice transcription failed (%s)", type(exc).__name__)

        try:
            log_security_event(
                "VOICE_TRANSCRIPTION_ERROR",
                customer.customer_number,
                {
                    "filename": filename,
                    "error_type":
                        type(exc).__name__,
                },
            )
        except Exception as log_error:
            print(
                "[VOICE SECURITY LOG ERROR]",
                log_error,
            )

        raise HTTPException(
            status_code=503,
            detail=(
                "Speech recognition is temporarily unavailable. Please try again."
            ),
        )


# ============================================================================
# VOICE - TEXT TO SPEECH
# ============================================================================

@router.post("/voice/synthesize")
async def synthesize_voice(
    payload: TTSRequest,
    customer: Customer = Depends(
        get_current_customer
    ),
):
    """
    Generate audio from text.

    This endpoint is intentionally kept separate
    from speech-to-text.
    """

    text = payload.text.strip()
    language = payload.language

    if not text:
        raise HTTPException(
            status_code=400,
            detail="Text is required.",
        )

    try:
        with observability.step("text-to-speech", input={"text_length": len(text), "language": language}) as tts:
            start = time.perf_counter()
            voice_args = (text, language, payload.audio_format) if payload.audio_format else (text, language)
            result = await run_in_threadpool(voice_service.synthesize, *voice_args)
            tts_ms = (time.perf_counter() - start) * 1000
            observability.update(tts, metadata={"tts_ms": round(tts_ms, 2)})
            logger.info("[VOICE] tts_ms=%.2f", tts_ms)

        return {
            "success": True,
            **result,
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    except SarvamAPIError as exc:

        print(
            "[VOICE TTS SARVAM ERROR] "
            f"status={exc.status_code} "
            f"request_id={exc.request_id} "
            f"message={str(exc)}"
        )

        if exc.status_code in (
            401,
            403,
        ):
            raise HTTPException(
                status_code=503,
                detail=(
                    "Sarvam authentication "
                    "failed. Check SARVAM_API_KEY."
                ),
            )

        if exc.status_code == 429:
            raise HTTPException(
                status_code=503,
                detail=(
                    "Sarvam voice generation "
                    "is temporarily rate-limited."
                ),
            )

        raise HTTPException(
            status_code=503,
            detail=(
                "Voice generation service "
                "is temporarily unavailable."
            ),
        )

    except Exception as exc:

        print(
            "[VOICE TTS ERROR] "
            f"{type(exc).__name__}"
        )

        log_security_event("VOICE_SYNTHESIS_ERROR", customer.customer_number, {"language": language})
        raise HTTPException(
            status_code=502,
            detail=(
                "Voice generation service "
                "could not be reached."
            ),
        )


@router.post("/voice/synthesize/stream")
async def synthesize_voice_stream(payload: TTSRequest, customer: Customer = Depends(get_current_customer)):
    """Stream one final MP3 answer, authenticated like the existing TTS API."""
    text = payload.text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Text is required.")
    start = time.perf_counter()
    try:
        source = await run_in_threadpool(voice_service.open_speech_stream, text, payload.language)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except SarvamAPIError as exc:
        logger.warning("Streaming speech unavailable (status=%s)", exc.status_code)
        raise HTTPException(status_code=503, detail="Voice generation service is temporarily unavailable.") from exc
    except Exception as exc:
        log_security_event("VOICE_SYNTHESIS_ERROR", customer.customer_number, {"language": payload.language})
        raise HTTPException(status_code=502, detail="Voice generation service could not be reached.") from exc

    if isinstance(source, dict):
        return source

    chunks = source.iter_bytes()

    async def audio_chunks():
        first_audio_ms = None
        byte_count = 0
        with observability.step("text-to-speech-stream", input={"text_length": len(text), "language": payload.language}) as tts:
            try:
                while (chunk := await run_in_threadpool(next, chunks, None)) is not None:
                    if not chunk:
                        continue
                    if first_audio_ms is None:
                        first_audio_ms = (time.perf_counter() - start) * 1000
                    byte_count += len(chunk)
                    yield chunk
            finally:
                observability.update(tts, metadata={
                    "tts_first_audio_ms": round(first_audio_ms, 2) if first_audio_ms is not None else None,
                    "tts_ms": round((time.perf_counter() - start) * 1000, 2),
                    "audio_bytes": byte_count,
                })
                source.close()

    return StreamingResponse(audio_chunks(), media_type="audio/mpeg", background=BackgroundTask(source.close),
                             headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})


@router.get("/system/status")
async def system_status(db: Session = Depends(get_db)):
    database_status = "connected"
    try:
        db.query(Customer).limit(1).all()
    except Exception:
        database_status = "error"
    from app.services.llm import nvidia_available
    return {
        "application": "InsureAI",
        "version": "2.1.0",
        "environment": settings.APP_ENV,
        "database": {"type": "SQLite", "status": database_status},
        "llm": {"provider": "NVIDIA", "status": "configured" if nvidia_available() else "deterministic fallback"},
        "speech_to_text": {"provider": "Sarvam Saaras v4", "status": "configured" if voice_service.configured else "browser/demo fallback only"},
        "speech_to_text_mode": "transcribe",
        "speech_to_text_limit_seconds": 30,
        "speech_to_speech": {"provider": "Sarvam Bulbul v4 Flash", "status": "configured" if voice_service.configured else "browser fallback"},
        "observability": {"provider": "Langfuse", "status": "enabled" if observability.enabled else "disabled"},
        "security": security_health(),
        "supported_languages": ["English", "Hindi", "Telugu", "Tamil", "French"],
    }


@router.get("/customer/dashboard")
async def customer_dashboard(db: Session = Depends(get_db), customer: Customer = Depends(get_current_customer)):
    policies = query_engine.policy_summary(db, customer.id)
    claims = query_engine.claim_history(db, customer.id)
    payments = query_engine.payment_history(db, customer.id)
    premium_due = query_engine.premium_due(db, customer.id)
    coverage = query_engine.coverage(db, customer.id)
    beneficiaries = query_engine.beneficiaries(db, customer.id)
    transactions = query_engine.transactions(db, customer.id)
    premium_paid = query_engine.premium_paid(db, customer.id)
    return {
        "customer": query_engine.customer_profile(db, customer.id),
        "kpis": {
            "active_policies": len([p for p in policies if p["status"] == "Active"]),
            "total_policies": len(policies),
            "total_claims": len(claims),
            "total_premium_paid": premium_paid["total_paid"],
            "pending_claims": len([c for c in claims if c["status"] in {"Under Review", "Pending"}]),
            "pending_payments": len(premium_due),
            "total_sum_insured": sum(float(p["sum_insured"] or 0) for p in policies),
        },
        "policies": policies,
        "claims": claims,
        "payments": payments,
        "premium_due": premium_due,
        "coverage": coverage,
        "beneficiaries": beneficiaries,
        "transactions": transactions,
    }
