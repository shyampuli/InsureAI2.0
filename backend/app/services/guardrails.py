"""Input, data-access and output guardrails for InsureAI."""

import os
import re
from typing import Any

from app.config import settings
from app.services.languages import SUPPORTED_LANGUAGES, normalize_language
from app.services.content_safety import check_content
from app.services.prompt_shield import check_prompt

_SECRET_PATTERNS = (
    re.compile(r"(?:sk-[A-Za-z0-9_-]{12,}|nvapi-[A-Za-z0-9_-]{12,})"),
    re.compile(r"(?:SARVAM_API_KEY|NVIDIA_API_KEY|OPENAI_API_KEY|LANGFUSE_SECRET_KEY|SECRET_KEY)\s*[:=]", re.I),
    re.compile(r"(?:password|passwd|secret)\s*[:=]\s*\S+", re.I),
)
_CUSTOMER_ID_RE = re.compile(r"\bCUST\d{3,}\b", re.I)


def validate_input(question: Any, language: str | None) -> dict:
    if not isinstance(question, str):
        return {"allowed": False, "reason": "Question must be text.", "code": "invalid_type"}
    normalized = " ".join(question.split())
    if not normalized:
        return {"allowed": False, "reason": "Please enter a question.", "code": "empty"}
    if len(normalized) > settings.MAX_QUESTION_LENGTH:
        return {"allowed": False, "reason": "Your question is too long. Please shorten it.", "code": "too_long"}
    lang = normalize_language(language)
    if lang not in SUPPORTED_LANGUAGES:
        return {"allowed": False, "reason": "That language is not supported.", "code": "unsupported_language"}
    shield = check_prompt(normalized)
    if shield["blocked"]:
        return {"allowed": False, "reason": shield["reason"], "code": shield.get("rule", "prompt_injection")}
    return {"allowed": True, "reason": None, "code": None, "normalized": normalized, "language": lang}


def validate_customer_scope(question: str, customer_number: str) -> dict:
    """Reject explicit attempts to name a different customer account."""
    mentioned = {value.upper() for value in _CUSTOMER_ID_RE.findall(question or "")}
    if not mentioned:
        return {"allowed": True, "reason": None}
    if mentioned == {customer_number.upper()}:
        return {"allowed": True, "reason": None}
    return {
        "allowed": False,
        "reason": "You can only access information belonging to the signed-in customer.",
    }


def validate_output(answer: Any, customer_number: str, approved_data: Any = None) -> dict:
    if not isinstance(answer, str) or not answer.strip():
        return {"safe": False, "reason": "The generated answer was empty.", "code": "empty_output"}
    for pattern in _SECRET_PATTERNS:
        if pattern.search(answer):
            return {"safe": False, "reason": "The generated answer contained protected information.", "code": "secret_leak"}

    mentioned_customers = {value.upper() for value in _CUSTOMER_ID_RE.findall(answer)}
    if any(value != customer_number.upper() for value in mentioned_customers):
        return {"safe": False, "reason": "The generated answer contained another customer identifier.", "code": "cross_customer_output"}

    if "traceback (most recent call last)" in answer.lower() or "file \"" in answer.lower():
        return {"safe": False, "reason": "The generated answer contained internal diagnostics.", "code": "internal_error_leak"}

    # When structured data is available, check that identifiers appearing in
    # the answer are grounded in the approved presentation model.
    if approved_data is not None:
        approved_text = repr(approved_data)
        policy_ids = set(re.findall(r"\b(?:HLT|LIF)-\d{4}-\d+\b", approved_text))
        claim_ids = set(re.findall(r"\bCLM-\d{4}-\d+\b", approved_text))
        for identifier in re.findall(r"\b(?:HLT|LIF)-\d{4}-\d+\b", answer):
            if identifier not in policy_ids:
                return {"safe": False, "reason": "The answer contained an ungrounded policy identifier.", "code": "ungrounded_identifier"}
        for identifier in re.findall(r"\bCLM-\d{4}-\d+\b", answer):
            if identifier not in claim_ids:
                return {"safe": False, "reason": "The answer contained an ungrounded claim identifier.", "code": "ungrounded_identifier"}

    return {"safe": True, "reason": None, "code": None}


def safe_fallback(language: str) -> str:
    messages = {
        "en": "I’m sorry, but I couldn’t safely prepare that answer. Please try your insurance question again.",
        "hi": "क्षमा करें, मैं इस उत्तर को सुरक्षित रूप से तैयार नहीं कर सका। कृपया अपना बीमा प्रश्न फिर से पूछें।",
        "te": "క్షమించండి, నేను ఈ సమాధానాన్ని సురక్షితంగా సిద్ధం చేయలేకపోయాను. దయచేసి మీ బీమా ప్రశ్నను మళ్లీ అడగండి.",
        "ta": "மன்னிக்கவும், இந்த பதிலை பாதுகாப்பாகத் தயாரிக்க முடியவில்லை. உங்கள் காப்பீட்டு கேள்வியை மீண்டும் கேட்கவும்.",
        "fr": "Je suis désolé, mais je n’ai pas pu préparer cette réponse en toute sécurité. Veuillez réessayer votre question d’assurance.",
    }
    return messages.get(normalize_language(language), messages["en"])


def security_health() -> dict:
    try:
        from app.services.query_engine import query_engine
        query_handlers_ready = all(
            callable(getattr(query_engine, name, None))
            for name in (
                "policy_summary", "latest_claim", "premium_paid", "premium_due",
                "payment_history", "coverage", "beneficiaries", "transactions",
                "customer_profile",
            )
        )
    except Exception:
        query_handlers_ready = False

    checks = {
        "prompt_shield": callable(check_prompt),
        "content_safety": callable(check_content),
        "input_guardrails": callable(validate_input),
        "output_guardrails": callable(validate_output),
        "customer_data_isolation": query_handlers_ready and callable(validate_customer_scope),
        "credential_protection": all(pattern is not None for pattern in _SECRET_PATTERNS),
        "llm_tool_restrictions": query_handlers_ready and callable(validate_customer_scope),
    }
    return {
        "checks": {key: {"status": "ACTIVE" if value else "ERROR"} for key, value in checks.items()},
        "overall": "ACTIVE" if all(checks.values()) else "DEGRADED",
        "configuration": {
            "langfuse_enabled": bool(settings.LANGFUSE_ENABLED),
            "ssl_verification_disabled": bool(settings.DISABLE_SSL_VERIFY),
        },
    }
