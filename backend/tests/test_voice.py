import pytest

pytestmark = [pytest.mark.functional, pytest.mark.voice]


from app.services.voice import voice_service



def test_transcribe_empty_audio_validation(client, headers):
    response = client.post("/api/voice/transcribe", headers=headers, files={"file": ("empty.webm", b"", "audio/webm")})
    assert response.status_code == 400


def test_transcribe_rejects_oversized_audio(client, headers):
    response = client.post("/api/voice/transcribe", headers=headers, files={"file": ("large.webm", b"0" * (20 * 1024 * 1024 + 1), "audio/webm")})
    assert response.status_code == 413


def test_tts_validates_empty_text(client, headers):
    response = client.post("/api/voice/synthesize", headers=headers, json={"text": "", "language": "en"})
    assert response.status_code == 422


def test_sarvam_configuration_is_safe_without_key():
    assert voice_service.configured is False


def test_external_sarvam_tts_is_skipped_without_key():
    if not voice_service.configured:
        pytest.skip("SARVAM_API_KEY is not configured for local tests")

def test_sarvam_upstream_errors_are_safe(monkeypatch, client, headers):
    from app.api import routes
    from app.services.sarvam_service import SarvamAPIError

    monkeypatch.setattr(
        routes.voice_service,
        "transcribe",
        lambda *args, **kwargs: (_ for _ in ()).throw(SarvamAPIError("bad key", 403, "REQ-SAFE")),
    )
    response = client.post(
        "/api/voice/transcribe",
        headers=headers,
        files={"file": ("recording.webm", b"audio", "audio/webm")},
    )
    assert response.status_code == 503
    assert "SARVAM_API_KEY" in response.json()["detail"]
    assert "REQ-SAFE" not in response.json()["detail"]


@pytest.mark.parametrize(
    ("provider_status", "expected_status", "message"),
    [
        (None, 503, "temporarily unavailable"),
        (429, 503, "rate-limited"),
        (502, 503, "temporarily unavailable"),
        (422, 400, "rejected the audio"),
    ],
)
def test_transcription_provider_failure_mapping(
    monkeypatch, client, headers, provider_status, expected_status, message
):
    from app.services.sarvam_service import SarvamAPIError

    def fail(**kwargs):
        raise SarvamAPIError("internal provider detail", provider_status)

    monkeypatch.setattr(voice_service, "transcribe", fail)
    response = client.post(
        "/api/voice/transcribe",
        headers=headers,
        files={"file": ("recording.webm", b"audio", "audio/webm")},
    )
    assert response.status_code == expected_status
    assert message in response.json()["detail"]
    assert "internal provider detail" not in response.text
