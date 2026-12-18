import logging
from typing import Any

from app.config import settings
from app.services.http_client import create_http_client

logger = logging.getLogger("insureai.llm")


def nvidia_available() -> bool:
    return bool(settings.NVIDIA_API_KEY and settings.NVIDIA_MODEL)


def call_nvidia(system_prompt: str, user_prompt: str) -> str | None:
    if not nvidia_available():
        return None
    try:
        from openai import OpenAI
        http_client = create_http_client(timeout=45.0)
        client = OpenAI(api_key=settings.NVIDIA_API_KEY, base_url=settings.NVIDIA_BASE_URL, http_client=http_client)
        response = client.chat.completions.create(
            model=settings.NVIDIA_MODEL,
            messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
            temperature=0.1,
            max_tokens=700,
        )
        if not response.choices or not response.choices[0].message.content:
            return None
        return response.choices[0].message.content.strip()
    except Exception as exc:
        logger.warning("[NVIDIA] grounded response unavailable: %s", exc)
        return None


def generate_grounded_response(question: str, intent: str, structured: Any, language: str) -> str | None:
    names = {"en": "English", "hi": "Hindi", "te": "Telugu", "ta": "Tamil", "fr": "French"}
    language_name = names.get(language, "English")
    system_prompt = f"""
You are InsureAI, a professional insurance customer representative.
Write the final customer answer entirely in {language_name} ({language}).

Grounding rules:
- The authenticated application has already selected an approved intent and customer-scoped data.
- The supplied PRESENTATION DATA is the only source of insurance facts.
- Never invent, infer, estimate or modify policy numbers, amounts, dates, statuses, names or other insurance facts.
- Do not generate SQL or discuss internal database structures.
- Do not output JSON, Python dictionaries, ORM objects or raw field names.
- Turn the supplied presentation data into a concise, natural, customer-facing answer.
- Preserve factual identifiers, dates and monetary values exactly as supplied.
- If the presentation data says there is no data, explain that politely in {language_name}.
- The answer must be useful when read aloud.
"""
    user_prompt = f"""
Customer question:
{question}

Approved intent:
{intent}

Requested language:
{language_name} ({language})

PRESENTATION DATA (grounded, customer-scoped):
{structured}

Return only the polished customer-facing answer in {language_name}.
"""
    return call_nvidia(system_prompt, user_prompt)
