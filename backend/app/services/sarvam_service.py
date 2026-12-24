"""Sarvam REST integration with centralized HTTP/SSL configuration.

The project previously used the sarvamai SDK directly. That SDK creates its own
HTTPX client and, in this environment, performs normal certificate verification,
which fails behind the user's corporate HTTPS interception. The application now
calls Sarvam's documented REST endpoints directly through the shared HTTPX
factory so DISABLE_SSL_VERIFY is applied consistently to the real application
request path and to the smoke test.
"""

import json
import logging
import mimetypes
import time
from typing import Optional

from app.config import settings
from app.services.http_client import pooled_http_client as create_http_client
import httpx
from app.services.languages import normalize_language
from app.services.intent import detect_language

logger = logging.getLogger("insureai.sarvam")


class SarvamAPIError(RuntimeError):
    """Controlled error raised when Sarvam rejects or cannot process a request."""

    def __init__(self, message: str, status_code: int | None = None, request_id: str | None = None):
        super().__init__(message)
        self.status_code = status_code
        self.request_id = request_id


class NoSpeechDetected(ValueError):
    """Sarvam returned a successful response with an empty transcript."""


class SarvamService:
    STT_MODEL = "saaras:v4"
    STT_MODE = "transcribe"
    TTS_MODEL = "bulbul:v4-flash"
    DEFAULT_SPEAKER = "simran_en_customer"
    MAX_AUDIO_BYTES = 20 * 1024 * 1024
    MAX_STT_SECONDS = 30
    MAX_TTS_CHARS = 2500
    MAX_NETWORK_RETRIES = 2

    # Bulbul v4 Flash supports these 11 languages. French remains a browser
    # speech-synthesis fallback because Sarvam Bulbul does not accept fr-FR.
    TTS_LANGUAGES = {
        "en": "en-IN",
        "hi": "hi-IN",
        "te": "te-IN",
        "ta": "ta-IN",
    }

    # Saaras v4 can auto-detect supported speech. These are the existing project
    # languages that Sarvam can be explicitly hinted with.
    STT_LANGUAGE_CODES = {
        "en": "en-IN",
        "hi": "hi-IN",
        "te": "te-IN",
        "ta": "ta-IN",
    }

    def __init__(self):
        self.api_key = settings.SARVAM_API_KEY.strip()
        self.stt_model = settings.SARVAM_STT_MODEL
        self.tts_model = settings.SARVAM_TTS_MODEL
        self.tts_speaker = settings.SARVAM_TTS_SPEAKER
        self.base_url = settings.SARVAM_BASE_URL.rstrip("/")
        if self.api_key:
            logger.info("[Sarvam] REST integration configured.")
        else:
            logger.info("[Sarvam] Disabled - SARVAM_API_KEY is not configured.")

    @property
    def configured(self) -> bool:
        return bool(self.api_key)

    def _headers(self) -> dict[str, str]:
        return {
            "api-subscription-key": self.api_key,
            "Accept": "application/json",
        }

    @staticmethod
    def _error_message(response) -> tuple[str, str | None]:
        request_id = None
        try:
            body = response.json()
        except Exception:
            body = None

        if isinstance(body, dict):
            request_id = body.get("request_id")
            error = body.get("error")
            if isinstance(error, dict):
                request_id = request_id or error.get("request_id")
                message = error.get("message") or error.get("detail")
                if message:
                    return str(message), request_id
            detail = body.get("detail")
            if detail:
                return str(detail), request_id

        text = response.text.strip()
        return (text[:500] if text else f"Sarvam returned HTTP {response.status_code}"), request_id

    def transcribe(
        self,
        audio_bytes: bytes,
        filename: str,
        language_hint: Optional[str] = None,
        keyterms: Optional[list[str]] = None,
        content_type: Optional[str] = None,
    ) -> dict:
        if not self.configured:
            raise RuntimeError("Sarvam API is not configured. Add SARVAM_API_KEY to backend/.env.")
        if not audio_bytes:
            raise ValueError("Audio file is empty.")
        if len(audio_bytes) > self.MAX_AUDIO_BYTES:
            raise ValueError("Audio file is too large. Please record a shorter clip.")

        safe_filename = filename or "recording.webm"
        # Sarvam validates the file part against bare media types. MediaRecorder
        # can include codec parameters even though WebM/Opus itself is supported.
        media_type = (content_type or "").partition(";")[0].strip().lower()
        detected_type = media_type or mimetypes.guess_type(safe_filename)[0] or "application/octet-stream"

        form_data: dict[str, str] = {
            "model": self.stt_model,
            "mode": self.STT_MODE,
        }

        normalized_hint = (language_hint or "").strip().lower().split("-")[0]
        if normalized_hint in self.STT_LANGUAGE_CODES:
            form_data["language_code"] = self.STT_LANGUAGE_CODES[normalized_hint]

        if keyterms and self.stt_model == self.STT_MODEL:
            # Sarvam REST expects keyterms as a JSON-encoded array in one form field.
            form_data["keyterms"] = json.dumps(keyterms[:50], ensure_ascii=False)

        files = {
            "file": (safe_filename, audio_bytes, detected_type),
        }

        response = None
        last_error = None
        retryable_statuses = {429, 500, 502, 503, 504}
        for attempt in range(1, self.MAX_NETWORK_RETRIES + 1):
            response = None
            try:
                with create_http_client(timeout=60.0) as client:
                    response = client.post(
                        f"{self.base_url}/speech-to-text",
                        headers=self._headers(),
                        data=form_data,
                        files=files,
                    )
                if response.status_code not in retryable_statuses:
                    break
            except httpx.RequestError as exc:
                last_error = exc
                logger.warning(
                    "[Sarvam] STT network attempt %s/%s failed: %s",
                    attempt, self.MAX_NETWORK_RETRIES, type(exc).__name__,
                )
            if attempt < self.MAX_NETWORK_RETRIES:
                time.sleep(0.35 * attempt)

        if response is None:
            raise SarvamAPIError(
                "Unable to connect to the Sarvam speech service. Check SARVAM_API_KEY, network access, and local SSL settings.",
            ) from last_error

        if response.status_code in retryable_statuses:
            _, request_id = self._error_message(response)
            logger.error(
                "[Sarvam] STT upstream failure after %s attempts (HTTP %s, request_id=%s)",
                self.MAX_NETWORK_RETRIES, response.status_code, request_id,
            )
            raise SarvamAPIError(
                "Sarvam speech service is temporarily unavailable. Please try again.",
                response.status_code,
                request_id,
            )

        if response.status_code >= 400:
            _, request_id = self._error_message(response)
            logger.error(
                "[Sarvam] STT API returned HTTP %s (request_id=%s)",
                response.status_code,
                request_id,
            )
            raise SarvamAPIError("Sarvam rejected the speech request.", response.status_code, request_id)

        try:
            payload = response.json()
        except Exception as exc:
            raise SarvamAPIError("Sarvam returned an invalid JSON response.") from exc

        if not isinstance(payload, dict) or not isinstance(payload.get("transcript"), str):
            raise SarvamAPIError("Sarvam returned an invalid transcript response.")

        transcript = payload["transcript"].strip()
        detected = payload.get("language_code") or ""
        probability = payload.get("language_probability")
        if not transcript:
            raise NoSpeechDetected("No speech was detected. Please speak clearly and try again.")

        detected_base = detected.lower().split("-")[0] if isinstance(detected, str) else ""
        if detected_base in self.STT_LANGUAGE_CODES:
            normalized = detected_base
        else:
            inferred = detect_language(transcript)
            normalized = inferred if inferred != "en" else normalize_language(language_hint)
        return {
            "text": transcript,
            "language": normalized,
            "language_code": detected or None,
            "confidence": probability,
            "provider": "Sarvam Saaras v4",
            "mode": self.STT_MODE,
            "request_id": payload.get("request_id"),
        }

    def _tts_fallback(self, text: str, language: str, audio_format: str) -> dict | None:
        if audio_format not in {"wav", "mp3"}:
            raise ValueError("Unsupported audio format.")
        if language == "fr":
            return {
                "success": False,
                "fallback_required": True,
                "provider": "browser",
                "language": "fr",
                "reason": "French is not supported by Sarvam Bulbul v4 Flash; the browser voice fallback is used.",
            }
        if len(text) > self.MAX_TTS_CHARS:
            raise ValueError("Speech text is too long. Please request a shorter answer.")
        if not text.strip():
            raise ValueError("Speech text is empty.")
        if not self.configured:
            return {
                "success": False,
                "fallback_required": True,
                "provider": "browser",
                "language": language,
                "reason": "Sarvam API is not configured.",
            }
        return None

    def _tts_payload(self, text: str, language: str, audio_format: str) -> dict:
        return {
            "text": text,
            "language_code": self.TTS_LANGUAGES[language],
            "model": self.tts_model,
            "speaker": self.tts_speaker,
            "output_audio_codec": audio_format,
            "speech_sample_rate": 22050,
        }

    def synthesize(self, text: str, language: str, audio_format: str = "wav") -> dict:
        language = normalize_language(language)
        if fallback := self._tts_fallback(text, language, audio_format):
            return fallback
        request_body = self._tts_payload(text, language, audio_format)

        try:
            with create_http_client(timeout=60.0) as client:
                response = client.post(
                    f"{self.base_url}/text-to-speech",
                    headers=self._headers(),
                    json=request_body,
                )
        except Exception:
            logger.exception("[Sarvam] TTS network request failed")
            raise

        if response.status_code >= 400:
            message, request_id = self._error_message(response)
            logger.error(
                "[Sarvam] TTS API returned HTTP %s (request_id=%s): %s",
                response.status_code,
                request_id,
                message,
            )
            raise SarvamAPIError(message, response.status_code, request_id)

        try:
            payload = response.json()
        except Exception as exc:
            raise SarvamAPIError("Sarvam returned an invalid JSON response.") from exc

        audios = payload.get("audios") or []
        if not audios or not isinstance(audios[0], str):
            raise SarvamAPIError("Sarvam returned no audio.", request_id=payload.get("request_id"))

        return {
            "success": True,
            "fallback_required": False,
            "provider": "Sarvam Bulbul v4 Flash",
            "language": language,
            "language_code": self.TTS_LANGUAGES[language],
            "audio_base64": audios[0],
            "mime_type": "audio/mpeg" if audio_format == "mp3" else "audio/wav",
            "request_id": payload.get("request_id"),
        }

    def open_speech_stream(self, text: str, language: str) -> httpx.Response | dict:
        """Open one MP3 synthesis stream without buffering the audio in memory."""
        language = normalize_language(language)
        if fallback := self._tts_fallback(text, language, "mp3"):
            return fallback
        payload = self._tts_payload(text, language, "mp3")
        payload["output_audio_bitrate"] = "96k"
        with create_http_client(timeout=60.0) as client:
            request = client.build_request(
                "POST", f"{self.base_url}/text-to-speech/stream",
                headers={**self._headers(), "Accept": "audio/mpeg"}, json=payload,
            )
            response = client.send(request, stream=True)
        try:
            if response.status_code >= 400:
                response.read()
                _, request_id = self._error_message(response)
                raise SarvamAPIError("Sarvam rejected the streaming speech request.", response.status_code, request_id)
            if response.headers.get("content-type", "").split(";", 1)[0].strip().lower() != "audio/mpeg":
                raise SarvamAPIError("Sarvam returned an unexpected audio format.")
            return response
        except Exception:
            response.close()
            raise


sarvam_service = SarvamService()
