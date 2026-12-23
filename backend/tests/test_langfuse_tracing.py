import json
import sys
import types
from contextlib import nullcontext
from types import SimpleNamespace

import pytest

from app.services.observability import observability
from app.services import llm


pytestmark = [pytest.mark.non_functional, pytest.mark.integration]


class FakeObservation:
    trace_id = "a" * 32

    def __init__(self, events, name):
        self.events = events
        self.name = name

    def __enter__(self):
        self.events.append(("enter", self.name))
        return self

    def __exit__(self, *_):
        self.events.append(("exit", self.name))

    def update(self, **kwargs):
        self.events.append(("update", self.name, kwargs))


class FakeClient:
    def __init__(self):
        self.events = []

    def create_trace_id(self, seed):
        return "a" * 32

    def start_as_current_observation(self, **kwargs):
        self.events.append(("start", kwargs))
        return FakeObservation(self.events, kwargs["name"])


def test_query_trace_is_nested_and_excludes_customer_data(client, headers, monkeypatch):
    fake = FakeClient()
    monkeypatch.setattr(observability, "enabled", True)
    monkeypatch.setattr(observability, "client", fake)
    monkeypatch.setattr("langfuse.propagate_attributes", lambda **kwargs: nullcontext())

    response = client.post(
        "/api/query",
        headers=headers,
        json={"question": "What policies do I have?", "language": "en"},
    )
    assert response.status_code == 200
    assert response.json()["trace_id"] == "a" * 32
    starts = [event[1]["name"] for event in fake.events if event[0] == "start"]
    assert starts == [
        "answer-insurance-question",
        "classify-intent",
        "retrieve-customer-records",
        "compose-answer",
    ]
    assert fake.events.index(("exit", "compose-answer")) < fake.events.index(("exit", "answer-insurance-question"))
    exported = json.dumps(fake.events)
    assert "What policies do I have?" not in exported
    assert "CUST1001" not in exported
    assert response.json()["answer"] not in exported


def test_telemetry_failure_does_not_block_query(client, headers, monkeypatch):
    class BrokenClient:
        def create_trace_id(self, seed):
            raise RuntimeError("telemetry unavailable")

    monkeypatch.setattr(observability, "enabled", True)
    monkeypatch.setattr(observability, "client", BrokenClient())
    response = client.post(
        "/api/query",
        headers=headers,
        json={"question": "What policies do I have?", "language": "en"},
    )
    assert response.status_code == 200
    assert response.json()["answer"]


def test_generation_records_model_and_usage_without_prompt_or_answer(monkeypatch):
    fake = FakeClient()
    monkeypatch.setattr(observability, "enabled", True)
    monkeypatch.setattr(observability, "client", fake)
    monkeypatch.setattr(llm.settings, "NVIDIA_API_KEY", "test-key")
    monkeypatch.setattr(llm.settings, "NVIDIA_MODEL", "test-model")

    class ModelClient:
        class chat:
            class completions:
                @staticmethod
                def create(**kwargs):
                    return SimpleNamespace(
                        choices=[SimpleNamespace(message=SimpleNamespace(content="Private answer"), finish_reason="stop")],
                        usage=SimpleNamespace(prompt_tokens=12, completion_tokens=3),
                    )

    fake_openai = types.ModuleType("openai")
    fake_openai.OpenAI = lambda **kwargs: ModelClient()
    monkeypatch.setitem(sys.modules, "openai", fake_openai)

    assert llm.call_nvidia("Private system prompt", "Private customer question") == "Private answer"
    start = next(event[1] for event in fake.events if event[0] == "start")
    update = next(event[2] for event in fake.events if event[0] == "update")
    assert start["as_type"] == "generation"
    assert start["model"] == "test-model"
    assert update["usage_details"] == {"input_tokens": 12, "output_tokens": 3}
    exported = json.dumps(fake.events)
    assert "Private system prompt" not in exported
    assert "Private customer question" not in exported
    assert "Private answer" not in exported
