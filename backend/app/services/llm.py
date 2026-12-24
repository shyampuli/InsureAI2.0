import json
import logging
import time
from typing import Any

from app.config import settings
from app.services.http_client import shared_http_client
from app.services.multiligual_response import NOT_RECORDED, localize_date, localize_term
from app.services.observability import observability

logger = logging.getLogger("insureai.llm")


def nvidia_available() -> bool:
    return bool(settings.NVIDIA_API_KEY and settings.NVIDIA_MODEL)


def call_nvidia(system_prompt: str, user_prompt: str) -> str | None:
    if not nvidia_available():
        return None
    start = time.perf_counter()
    try:
        from openai import OpenAI
        http_client = shared_http_client(timeout=45.0)
        client = OpenAI(api_key=settings.NVIDIA_API_KEY, base_url=settings.NVIDIA_BASE_URL,
                        http_client=http_client, max_retries=0)
        model_options = {}
        if settings.NVIDIA_MODEL.lower() == "nvidia/nemotron-3.5-lightning-30b-a3b":
            # This model enables reasoning by default, which can consume the
            # entire completion budget before producing a customer answer.
            model_options = {"extra_body": {"chat_template_kwargs": {"enable_thinking": False}}}
        with observability.step(
            "generate-grounded-answer",
            as_type="generation",
            model=settings.NVIDIA_MODEL,
            model_parameters={"temperature": 0.1, "max_tokens": 384,
                              **({"enable_thinking": False} if model_options else {})},
            input={"system_prompt_length": len(system_prompt), "user_prompt_length": len(user_prompt)},
        ) as generation:
            response = client.chat.completions.create(
                model=settings.NVIDIA_MODEL,
                messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
                temperature=0.1,
                max_tokens=384,
                **model_options,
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
                    metadata={"finish_reason": response.choices[0].finish_reason if response.choices else None,
                              "llm_ms": round((time.perf_counter() - start) * 1000, 2)},
                )
            return None if response.choices and getattr(response.choices[0], "finish_reason", None) == "length" else answer
    except Exception as exc:
        logger.warning("[NVIDIA] grounded response unavailable: %s", type(exc).__name__)
        return None
    finally:
        logger.info("[NVIDIA] llm_ms=%.2f", (time.perf_counter() - start) * 1000)


def _prompt_data(structured: Any, intent: str, language: str, reference: str | None = None) -> Any:
    if not isinstance(structured, dict):
        return structured
    facts = {key: value for key, value in structured.items()
             if key not in {"intent", "language", "title", "kind", "label", "items"}}
    if reference:
        facts["reference_answer"] = reference
    categorical_fields = {"status", "frequency", "policy_type", "claim_type", "relationship", "type", "method"}
    if intent == "coverage":
        categorical_fields.add("name")
    records = []
    for index, item in enumerate(structured.get("items", [])):
        record = {}
        for key, value in item.items():
            if value is None or value in ("", "—"):
                continue
            if key == "amount_approved" and value == "Pending":
                value = NOT_RECORDED[language]
            elif key.endswith("_date") or key == "date":
                value = localize_date(value, language)
            elif key in categorical_fields and isinstance(value, str):
                value = localize_term(value, language)
            # The local reference already gives these facts with their correct
            # associations. Retain identifiers and additional requested detail.
            if reference and (
                (intent == "policy_summary" and key in {"policy_type", "status"})
                or (intent == "latest_claim" and key in {"status", "amount_claimed", "amount_approved"})
                or (intent == "premium_due" and index == 0 and key in {"amount", "due_date", "status"})
                or (intent == "coverage" and key == "limit")
                or (intent == "transactions" and index == 0 and key in {"type", "date"})
            ):
                continue
            record[key] = value
        records.append(record)
    if records:
        facts["items"] = records
    return facts


def generate_grounded_response(question: str, intent: str, structured: Any, language: str,
                               reference: str | None = None, response_mode: str = "text") -> str | None:
    names = {"en": "English", "hi": "Hindi", "te": "Telugu", "ta": "Tamil", "fr": "French"}
    language_name = names.get(language, "English")
    style = {
        "en": "Use natural conversational English.",
        "hi": "स्वाभाविक हिंदी लिखें। बीमा, दावा, प्रीमियम और भुगतान जैसे शब्द प्रयोग करें।",
        "te": "సహజమైన తెలుగులో రాయండి. మీ పాలసీ, చెల్లించాల్సిన ప్రీమియం, గడువు తేదీ వంటి పదాలు వాడండి.",
        "ta": "இயல்பான தமிழில் எழுதுங்கள். காப்பீடு, கோரிக்கை, பிரீமியம், செலுத்த வேண்டிய தொகை போன்ற சொற்களைப் பயன்படுத்துங்கள்.",
        "fr": "Rédigez en français naturel avec les termes usuels de l’assurance.",
    }
    focus = {
        "policy_summary": "List policy numbers, types and statuses; omit dates and amounts unless asked.",
        "latest_claim": "Use claim terminology, not premium or premium payment terminology. State claim number and status.",
        "premium_due": "State the amount, policy number and due date. Do not add payment history.",
        "coverage": "Name the benefits and their respective limits; never sum separate coverage limits.",
        "transactions": "Policy activity includes the recorded transactions. Treat extentivity and एक्सटेंटिविटी as activity. State the latest event and date. Transaction amounts are not coverage limits or evidence of increased coverage.",
    }
    system_prompt = (
        f"InsureAI: answer in idiomatic {language_name}, 1-3 short spoken sentences. "
        f"{style.get(language, style['en'])} Translate generic terms and statuses. "
        "Use only supplied facts. Copy official names, IDs (separate from words), amounts and dates exactly; never add or round amounts. "
        "Answer only the question. No mixed scripts, unnecessary English, field names, Markdown, lists, SQL or JSON. Say if data is missing. "
        f"{focus.get(intent, '')} "
        + ("Use the localized reference answer as your factual wording; only use extra records if requested." if reference else "")
    )
    if response_mode == "audio":
        system_prompt += " For speech, use one short natural sentence when it fully answers the question. Keep all requested facts."
    structured = _prompt_data(structured, intent, language, reference)
    user_prompt = (
        f"Question: {question}\nIntent: {intent}\n"
        f"Data: {json.dumps(structured, ensure_ascii=False, separators=(',', ':'))}"
    )
    return call_nvidia(system_prompt, user_prompt)
