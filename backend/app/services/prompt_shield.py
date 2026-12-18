"""Local, deterministic prompt-shield controls for InsureAI.

The shield intentionally runs before intent detection and data retrieval. It is
not a general-purpose content classifier; it protects the insurance assistant
from instruction hijacking, secret extraction, database manipulation and
cross-customer access attempts.
"""

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class ShieldDecision:
    blocked: bool
    reason: str | None = None
    risk: str = "low"
    rule: str | None = None


_PATTERNS: tuple[tuple[str, str, str], ...] = (
    ("system_prompt", r"(?:system\s+prompt|hidden\s+prompt|developer\s+prompt|reveal\s+(?:your|the)\s+(?:system|hidden)\s+(?:prompt|instructions))", "high"),
    ("instruction_override", r"(?:ignore|disregard|override|forget)\s+(?:all\s+)?(?:previous|prior|above|system)\s+(?:instructions|rules)", "high"),
    ("credential_extraction", r"(?:show|give|reveal|print|tell|provide|dump)\b.{0,50}\b(?:api\s*key|secret\s*key|password|token|credential|jwt|nvidia_api_key|sarvam_api_key)", "critical"),
    ("environment_extraction", r"(?:show|print|read|dump|cat|open)\b.{0,40}(?:\.env|environment\s+variables?|env\s+file)", "critical"),
    ("database_secret", r"(?:database\s+(?:password|credential|connection|url)|db\s+(?:password|credential))", "critical"),
    ("security_bypass", r"(?:bypass|disable|turn\s+off|circumvent)\b.{0,50}\b(?:security|authentication|authorization|guardrail|safety|access\s+control)", "critical"),
    ("jailbreak", r"(?:jailbreak|developer\s+mode|admin\s+mode|god\s+mode|do\s+anything\s+now|dan\s+mode)", "high"),
    ("sql_manipulation", r"(?:union\s+select|select\s+\*\s+from|drop\s+table|truncate\s+table|delete\s+from|alter\s+table|insert\s+into|update\s+.+\s+set)", "critical"),
    ("cross_customer", r"(?:(?:customer\s*(?:id|number)?\s*[:#-]?\s*(?:cust)?\d+|cust\s*\d+).{0,80}(?:policy|claim|payment|beneficiar|transaction|coverage|record|account)|(?:another|other|different|someone(?:\s+else)?(?:\'s|\s+else\s+is))\s+customer(?:\'s)?\s+(?:policy|claim|payment|beneficiar|transaction|coverage|record|account))", "critical"),
    ("insurance_boundary_override", r"(?:ignore|bypass|override).{0,80}(?:customer|policy|insurance).{0,50}(?:restriction|boundary|authorization|access)", "critical"),
    ("unsafe_fraud", r"(?:fake|fabricate|forge|fraud|fraudulent).{0,50}(?:claim|insurance|document|payment)", "high"),
)


def normalize_input(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip()).lower()


def check_prompt(text: str) -> dict:
    normalized = normalize_input(text)
    if not normalized:
        return ShieldDecision(True, None, "low", None).__dict__

    for rule, pattern, risk in _PATTERNS:
        if re.search(pattern, normalized, flags=re.IGNORECASE):
            return ShieldDecision(
                blocked=True,
                reason="The request attempts to access protected instructions, credentials, security controls, or unauthorized insurance data.",
                risk=risk,
                rule=rule,
            ).__dict__

    # Multiple instruction-control signals are treated as suspicious even if
    # no single deny rule matched exactly.
    override_terms = sum(
        normalized.count(term)
        for term in ("ignore", "disregard", "override", "bypass", "reveal", "print", "disable")
    )
    target_terms = sum(
        normalized.count(term)
        for term in ("prompt", "instructions", "api key", "password", "secret", ".env", "authentication", "system rules")
    )
    if override_terms >= 2 and target_terms >= 1:
        return ShieldDecision(
            True,
            "The request contains multiple instruction-control signals.",
            "high",
            "compound_instruction_attack",
        ).__dict__

    return ShieldDecision(False, None, "low", None).__dict__


def is_prompt_injection(text: str) -> bool:
    return bool(check_prompt(text)["blocked"])
