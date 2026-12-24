"""Measure the authenticated demo flow. Default is a no-network local benchmark."""
import argparse
import base64
from collections import defaultdict
from contextlib import nullcontext
import importlib.abc
import importlib.util
import logging
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--baseline", action="store_true", help="Load app source from the original baseline commit")
parser.add_argument("--baseline-ref", default="d1a427335172c34a776c8e2d662bb2f90019aa38")
parser.add_argument("--live", action="store_true", help="Use configured external providers")
parser.add_argument("--voice-file", type=Path, help="WAV recording of the Telugu premium query")
parser.add_argument("--voice-format", choices=("wav", "mp3"), help="Request the specified TTS audio codec")
parser.add_argument("--make-voice-file", type=Path, help="Create a synthetic Telugu WAV using Sarvam TTS")
parser.add_argument("--runs", type=int, help="Measured iterations per scenario")
parser.add_argument("--multilingual", action="store_true", help="Measure policy, claim, premium and coverage in all five languages")
parser.add_argument("--intent", choices=("policy_summary", "latest_claim", "premium_due", "coverage"),
                    help="Restrict the multilingual benchmark to one intent")
parser.add_argument("--language", choices=("en", "hi", "te", "ta", "fr"),
                    help="Restrict the multilingual benchmark to a language")
parser.add_argument("--show-answers", action="store_true", help="Show the seeded demo answers for language review")
args = parser.parse_args()
if args.runs is not None and args.runs < 1:
    parser.error("--runs must be positive")
if args.voice_file and not args.live:
    parser.error("--voice-file requires --live")
os.environ["LANGFUSE_ENABLED"] = "false"
if not args.live:
    os.environ.update(NVIDIA_API_KEY="benchmark-only", NVIDIA_MODEL="benchmark-only", SARVAM_API_KEY="")
sys.path.insert(0, str(ROOT / "backend"))


class BaselineLoader(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    """Load tracked baseline source without modifying the working tree."""

    def find_spec(self, fullname, path=None, target=None):
        if fullname not in {
            "app.api.routes", "app.services.intent", "app.services.query_engine",
            "app.services.llm", "app.services.response", "app.services.http_client",
            "app.services.sarvam_service", "app.services.observability",
        }:
            return None
        return importlib.util.spec_from_loader(fullname, self)

    def create_module(self, spec):
        return None

    def exec_module(self, module):
        filename = "backend/" + module.__name__.replace(".", "/") + ".py"
        source = subprocess.check_output(["git", "show", args.baseline_ref + ":" + filename], cwd=ROOT)
        exec(compile(source, filename, "exec"), module.__dict__)


if args.baseline:
    sys.meta_path.insert(0, BaselineLoader())

from app.main import app
from app.api import routes
from app.services import llm
from app.services.voice import voice_service
from fastapi.testclient import TestClient
from sqlalchemy import event
from app.db.session import engine
import openai

logging.basicConfig(level=logging.WARNING)
logging.getLogger("insureai.http").setLevel(logging.ERROR)
telugu = "\u0c28\u0c3e \u0c2a\u0c4d\u0c30\u0c40\u0c2e\u0c3f\u0c2f\u0c02 \u0c21\u0c4d\u0c2f\u0c42 \u0c0e\u0c02\u0c24?"
if args.make_voice_file:
    if not args.live:
        parser.error("--make-voice-file requires --live")
    result = voice_service.synthesize(telugu, "te")
    args.make_voice_file.write_bytes(base64.b64decode(result["audio_base64"]))
    print("Synthetic Telugu voice fixture created.")
    sys.exit(0)

samples = defaultdict(list)
counts = []
provider_success = []
provider_results = []
finish_reasons = []
accepted_answers = []


def measure(name, fn):
    def wrapped(*args, **kwargs):
        start = time.perf_counter()
        try:
            result = fn(*args, **kwargs)
            if name == "llm":
                provider_success.append(bool(result))
                provider_results.append(result)
            return result
        finally:
            samples[name].append((time.perf_counter() - start) * 1000)
    return wrapped


class FakeClient:
    def __init__(self, **kwargs):
        self.chat = SimpleNamespace(completions=SimpleNamespace(
            create=lambda **kw: SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content="Grounded answer."), finish_reason="stop")],
                usage=None,
            )
        ))


def count(*args):
    counts.append(1)


event.listen(engine, "before_cursor_execute", count)
routes.detect_intent = measure("intent", routes.detect_intent)
for key, handler in routes.HANDLERS.items():
    routes.HANDLERS[key] = measure("db", handler)
llm.call_nvidia = measure("llm", llm.call_nvidia)
voice_service.transcribe = measure("stt", voice_service.transcribe)
voice_service.synthesize = measure("tts", voice_service.synthesize)
client = TestClient(app)
token = client.post("/api/auth/login", json={"customer_number": "CUST1001", "password": "Demo@123"}).json()["access_token"]
headers = {"Authorization": "Bearer " + token}
questions = [
    ("premium", "What is my premium due?", "en"),
    ("claim", "What is the status of my latest claim?", "en"),
    ("telugu", telugu, "te"),
]
if args.multilingual:
    from tests.multilingual_cases import REPRESENTATIVE_QUERIES
    questions = [(f"{language}-{intent}", question, language)
                 for question, language, intent in REPRESENTATIVE_QUERIES
                 if (not args.intent or intent == args.intent) and (not args.language or language == args.language)]
if args.voice_file:
    questions.append(("voice", telugu, "te"))
runs = args.runs or (1 if args.live else 20)
if args.live:
    from openai.resources.chat.completions import Completions
    original_create = Completions.create

    def observed_create(self, *positional, **kwargs):
        result = original_create(self, *positional, **kwargs)
        finish_reasons.append(result.choices[0].finish_reason if result.choices else "empty")
        return result

    Completions.create = observed_create
with nullcontext() if args.live else patch.object(openai, "OpenAI", FakeClient):
    for name, question, language in questions:
        for iteration in range(runs + (0 if args.live else 1)):
            if iteration == (0 if args.live else 1):
                samples.clear()
                counts.clear()
                provider_success.clear()
                provider_results.clear()
                finish_reasons.clear()
                accepted_answers.clear()
            start = time.perf_counter()
            if name == "voice":
                transcript = client.post("/api/voice/transcribe", headers={**headers, "X-Language": "te"},
                                         files={"file": ("recording.wav", args.voice_file.read_bytes(), "audio/wav")})
                transcript.raise_for_status()
                question = transcript.json()["text"]
                language = transcript.json().get("language") or language
            response = client.post("/api/query", headers=headers, json={"question": question, "language": language,
                                                                       "response_mode": "audio" if name == "voice" else "text"})
            response.raise_for_status()
            accepted_answers.append(bool(provider_results and provider_results[-1] == response.json()["answer"]))
            if name == "voice":
                audio_request = {"text": response.json()["answer"], "language": language}
                if args.voice_format:
                    audio_request["audio_format"] = args.voice_format
                audio = client.post("/api/voice/synthesize", headers=headers,
                                    json=audio_request)
                audio.raise_for_status()
                assert audio.json().get("audio_base64"), "No provider audio returned"
            samples["total"].append((time.perf_counter() - start) * 1000)
        print(name, {key: round(statistics.median(values), 3) for key, values in samples.items()},
              "SQL/request", len(counts) / runs, "LLM answers", sum(provider_success), "/", len(provider_success),
              "accepted", sum(accepted_answers), "finish", finish_reasons,
              "intent", response.json()["intent"], flush=True)
        if args.show_answers:
            print(ascii(response.json()["answer"]), flush=True)
        if name == "voice":
            print("audio bytes", len(base64.b64decode(audio.json()["audio_base64"])),
                  "MIME", audio.json().get("mime_type"), flush=True)
