import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from sqlalchemy import event

from app.config import settings
from app.db.session import engine
from app.services.voice import voice_service

pytestmark = [pytest.mark.functional, pytest.mark.integration]


@pytest.mark.parametrize("question, table", [
    ("What is my premium due?", "premium_payments"),
    ("What is the status of my latest claim?", "claims"),
])
def test_query_uses_one_targeted_select_and_one_completion(client, headers, monkeypatch, question, table):
    import openai

    monkeypatch.setattr(settings, "NVIDIA_API_KEY", "test-key")
    monkeypatch.setattr(settings, "NVIDIA_MODEL", "nvidia/nemotron-3.5-lightning-30b-a3b")
    completion = Mock(return_value=SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content="Here is your recorded information."), finish_reason="stop")],
        usage=None,
    ))
    monkeypatch.setattr(openai, "OpenAI", lambda **kwargs: SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=completion))
    ))
    transcribe = Mock()
    synthesize = Mock()
    monkeypatch.setattr(voice_service, "transcribe", transcribe)
    monkeypatch.setattr(voice_service, "synthesize", synthesize)
    statements = []

    def capture(conn, cursor, statement, parameters, context, executemany):
        statements.append(statement.lower())

    event.listen(engine, "before_cursor_execute", capture)
    try:
        response = client.post("/api/query", headers=headers, json={"question": question, "response_mode": "text"})
    finally:
        event.remove(engine, "before_cursor_execute", capture)
    assert response.status_code == 200
    # Authentication loads the customer, then one joined query retrieves intent data.
    assert len(statements) == 2
    assert table in statements[1]
    assert "password_hash" not in statements[1]
    completion.assert_called_once()
    args = completion.call_args.kwargs
    assert args["max_tokens"] == 384
    assert args["extra_body"]["chat_template_kwargs"]["enable_thinking"] is False
    prompt = args["messages"][1]["content"]
    data = json.loads(prompt.partition("Data: ")[2])
    assert "title" not in data
    assert "CUST1002" not in prompt
    transcribe.assert_not_called()
    synthesize.assert_not_called()


def test_unknown_skips_generation_and_voice(client, headers, monkeypatch):
    generate = Mock()
    monkeypatch.setattr("app.services.response.generate_grounded_response", generate)
    response = client.post("/api/query", headers=headers, json={"question": "What is a prime number?"})
    assert response.status_code == 200
    assert response.json()["intent"] == "unknown"
    generate.assert_not_called()


def test_audio_mode_requires_explicit_synthesis_request(client, headers, monkeypatch):
    synthesize = Mock(return_value={"success": True, "audio_base64": "demo", "language": "en"})
    monkeypatch.setattr(voice_service, "synthesize", synthesize)
    response = client.post("/api/query", headers=headers, json={
        "question": "What is my premium due?", "response_mode": "audio",
    })
    assert response.status_code == 200
    synthesize.assert_not_called()
    answer = response.json()["answer"]
    response = client.post("/api/voice/synthesize", headers=headers, json={"text": answer, "language": "en"})
    assert response.status_code == 200
    synthesize.assert_called_once_with(answer, "en")


def test_browser_mp3_is_optional_and_preserves_single_synthesis(client, headers, monkeypatch):
    synthesize = Mock(return_value={"success": True, "audio_base64": "demo", "mime_type": "audio/mpeg"})
    monkeypatch.setattr(voice_service, "synthesize", synthesize)
    response = client.post("/api/voice/synthesize", headers=headers, json={
        "text": "Your premium is due.", "language": "en", "audio_format": "mp3",
    })
    assert response.status_code == 200
    assert response.json()["mime_type"] == "audio/mpeg"
    synthesize.assert_called_once_with("Your premium is due.", "en", "mp3")
