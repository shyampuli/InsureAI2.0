"""Real Sarvam TTS smoke test.

Run from the backend directory:
    python test_sarvam.py

The test uses the exact same SarvamService and centralized HTTPX configuration
as the FastAPI application. It never prints the API key and writes the returned
WAV audio to sarvam_test_output.wav.
"""

from pathlib import Path

from app.services.sarvam_service import sarvam_service


def main():
    if not sarvam_service.configured:
        raise SystemExit("SARVAM_API_KEY is not configured in backend/.env")

    result = sarvam_service.synthesize(
        text="नमस्ते। यह InsureAI का Sarvam voice smoke test है।",
        language="hi",
    )

    if not result.get("success") or not result.get("audio_base64"):
        raise SystemExit(
            f"Sarvam TTS did not return audio. Provider: {result.get('provider')}; "
            f"reason: {result.get('reason', 'unknown')}"
        )

    import base64

    audio = base64.b64decode(result["audio_base64"])
    output = Path("sarvam_test_output.wav")
    output.write_bytes(audio)

    print(f"Sarvam TTS OK. Audio written to: {output.resolve()}")
    print(f"Sarvam request id: {result.get('request_id')}")


if __name__ == "__main__":
    main()
