import logging
from typing import Any

from app.config import settings
from app.services.http_client import create_http_client
from app.services.observability import observability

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
        with observability.step(
            "generate-grounded-answer",
            as_type="generation",
            model=settings.NVIDIA_MODEL,
            model_parameters={"temperature": 0.1, "max_tokens": 700},
            input={"system_prompt_length": len(system_prompt), "user_prompt_length": len(user_prompt)},
        ) as generation:
            response = client.chat.completions.create(
                model=settings.NVIDIA_MODEL,
                messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
                temperature=0.1,
                max_tokens=700,
            )
            answer = response.choices[0].message.content.strip() if response.choices and response.choices[0].message.content else None
            if generation is not None:
                usage = getattr(response, "usage", None)
                details = (
                    {"input_tokens": usage.prompt_tokens, "output_tokens": usage.completion_tokens}
                    if usage is not None else None
                )
                observability.update(generation,
                    output={"answer_length": len(answer or ""), "has_answer": bool(answer)},
                    usage_details=details,
                    metadata={"finish_reason": response.choices[0].finish_reason if response.choices else None},
                )
            return answer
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
