import json
from contextlib import nullcontext
from unittest.mock import Mock

import httpx
import pytest

from app.services.sarvam_service import SarvamService
from app.services.voice import voice_service


pytestmark = [pytest.mark.functional, pytest.mark.voice]


class AudioChunks(httpx.SyncByteStream):
    def __init__(self):
        self.closed = False

    def __iter__(self):
        yield b"first-mp3-frame"
        yield b"second-mp3-frame"

    def close(self):
        self.closed = True


@pytest.mark.parametrize("language,language_code", [("en", "en-IN"), ("hi", "hi-IN"), ("te", "te-IN"), ("ta", "ta-IN")])
def test_sarvam_streams_one_binary_request_in_each_language(monkeypatch, language, language_code):
    calls = []
    audio = AudioChunks()

    def transport(request):
        calls.append(request)
        return httpx.Response(200, headers={"content-type": "audio/mpeg"}, stream=audio)

    service = SarvamService()
    service.api_key = "test-key"
    with httpx.Client(transport=httpx.MockTransport(transport)) as http:
        monkeypatch.setattr("app.services.sarvam_service.create_http_client", lambda **kwargs: nullcontext(http))
        response = service.open_speech_stream("Your recorded answer", language)
        assert not audio.closed
        assert list(response.iter_bytes()) == [b"first-mp3-frame", b"second-mp3-frame"]
        assert audio.closed
    assert len(calls) == 1
    assert calls[0].url.path == "/text-to-speech/stream"
    payload = json.loads(calls[0].content)
    assert payload["text"] == "Your recorded answer"
    assert payload["language_code"] == language_code
    assert payload["model"] == service.tts_model
    assert payload["speaker"] == service.tts_speaker
    assert payload["output_audio_codec"] == "mp3"
    assert payload["output_audio_bitrate"] == "96k"


def test_stream_endpoint_returns_binary_audio_and_closes_source(client, headers, monkeypatch):
    audio = AudioChunks()
    source = httpx.Response(200, headers={"content-type": "audio/mpeg"}, stream=audio)
    open_stream = Mock(return_value=source)
    monkeypatch.setattr(voice_service, "open_speech_stream", open_stream)
    response = client.post("/api/voice/synthesize/stream", headers=headers,
                           json={"text": "Your premium is due.", "language": "en"})
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("audio/mpeg")
    assert response.content == b"first-mp3-framesecond-mp3-frame"
    assert audio.closed
    open_stream.assert_called_once_with("Your premium is due.", "en")


def test_stream_requires_authentication(client, monkeypatch):
    open_stream = Mock()
    monkeypatch.setattr(voice_service, "open_speech_stream", open_stream)
    response = client.post("/api/voice/synthesize/stream", json={"text": "Hello", "language": "en"})
    assert response.status_code == 403
    open_stream.assert_not_called()


def test_french_stream_uses_browser_fallback(client, headers, monkeypatch):
    monkeypatch.setattr("app.services.sarvam_service.create_http_client", Mock(side_effect=AssertionError("Unexpected API call")))
    response = client.post("/api/voice/synthesize/stream", headers=headers, json={"text": "Bonjour", "language": "fr"})
    assert response.status_code == 200
    assert response.json()["fallback_required"] is True
    assert response.json()["provider"] == "browser"


def test_query_audio_mode_does_not_start_stream_automatically(client, headers, monkeypatch):
    stream = Mock()
    monkeypatch.setattr(voice_service, "open_speech_stream", stream)
    response = client.post("/api/query", headers=headers,
                           json={"question": "What is my premium due?", "response_mode": "audio"})
    assert response.status_code == 200
    stream.assert_not_called()
