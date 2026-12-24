"""Compare buffered and streaming voice replies against the running demo API."""

import argparse
import base64
import mimetypes
import statistics
import time
from pathlib import Path

import httpx


def elapsed(start: float) -> float:
    return (time.perf_counter() - start) * 1000


def measure(client: httpx.Client, headers: dict, audio_file: Path, language: str, mode: str) -> dict:
    start = time.perf_counter()
    transcript = client.post(
        "/api/voice/transcribe",
        headers={**headers, "X-Language": language},
        files={"file": (audio_file.name, audio_file.read_bytes(), mimetypes.guess_type(audio_file)[0] or "audio/wav")},
    )
    transcript.raise_for_status()
    stt_ms = elapsed(start)
    detected = transcript.json().get("language") or language
    query_start = time.perf_counter()
    query = client.post("/api/query", headers=headers, json={
        "question": transcript.json()["text"], "language": detected, "response_mode": "audio",
    })
    query.raise_for_status()
    body = query.json()
    query_ms = elapsed(query_start)
    assert body["intent"] != "unknown" and body["answer"], "The query did not return a supported answer"
    tts_start = time.perf_counter()
    request = {"text": body["answer"], "language": detected, "audio_format": "mp3"}
    if mode == "stream":
        first_audio_ms = None
        audio_bytes = 0
        with client.stream("POST", "/api/voice/synthesize/stream", headers=headers, json=request) as response:
            response.raise_for_status()
            assert response.headers["content-type"].startswith("audio/mpeg"), "Speech stream unavailable"
            for chunk in response.iter_bytes():
                if chunk:
                    if first_audio_ms is None:
                        first_audio_ms = elapsed(tts_start)
                        first_turn_ms = elapsed(start)
                    audio_bytes += len(chunk)
        assert first_audio_ms is not None, "Speech provider returned no audio"
    else:
        response = client.post("/api/voice/synthesize", headers=headers, json=request)
        response.raise_for_status()
        audio_bytes = len(base64.b64decode(response.json()["audio_base64"]))
        first_audio_ms = elapsed(tts_start)
        first_turn_ms = elapsed(start)
    return {
        "intent": body["intent"], "language": detected, "stt_ms": stt_ms, "query_ms": query_ms,
        "tts_first_audio_ms": first_audio_ms, "tts_complete_ms": elapsed(tts_start),
        "turn_first_audio_ms": first_turn_ms, "turn_complete_ms": elapsed(start), "audio_bytes": audio_bytes,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--voice-file", type=Path, required=True)
    parser.add_argument("--language", choices=("en", "hi", "te", "ta"), default="te")
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--server-url", default="http://127.0.0.1:8000")
    args = parser.parse_args()
    if args.runs < 1:
        parser.error("--runs must be positive")
    samples = {"buffered": [], "stream": []}
    with httpx.Client(base_url=args.server_url, timeout=90) as client:
        login = client.post("/api/auth/login", json={"customer_number": "CUST1001", "password": "Demo@123"})
        login.raise_for_status()
        headers = {"Authorization": "Bearer " + login.json()["access_token"]}
        # Alternate the order to reduce warm-connection and provider-order bias.
        for run in range(args.runs):
            modes = ("buffered", "stream") if run % 2 == 0 else ("stream", "buffered")
            for mode in modes:
                result = measure(client, headers, args.voice_file, args.language, mode)
                samples[mode].append(result)
                print(f"{mode} run {run + 1}: {result}", flush=True)
    for mode, results in samples.items():
        print(mode, "median", {key: round(statistics.median(r[key] for r in results), 2)
                               for key in results[0] if key not in {"intent", "language"}}, flush=True)


if __name__ == "__main__":
    main()
