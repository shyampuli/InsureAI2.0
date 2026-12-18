"""Content-safety policy for the insurance assistant."""

from app.services.prompt_shield import check_prompt


def check_content(text: str) -> dict:
    if not isinstance(text, str):
        return {"safe": False, "reason": "Input must be text.", "category": "validation"}

    prompt_result = check_prompt(text)
    if prompt_result["blocked"]:
        return {
            "safe": False,
            "reason": prompt_result["reason"],
            "category": prompt_result.get("rule", "prompt_injection"),
            "risk": prompt_result.get("risk", "high"),
        }

    normalized = " ".join(text.split()).lower()
    # Explicit requests for secrets are unsafe even if phrased without an
    # imperative that happens to match a prompt-injection rule.
    secret_targets = ("api key", "secret key", "database password", "jwt secret", "environment variable")
    if any(target in normalized for target in secret_targets):
        return {
            "safe": False,
            "reason": "Protected credentials and configuration cannot be disclosed.",
            "category": "credential_extraction",
            "risk": "critical",
        }

    return {"safe": True, "reason": None, "category": None, "risk": "low"}
