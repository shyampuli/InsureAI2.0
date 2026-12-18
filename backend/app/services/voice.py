from app.services.sarvam_service import sarvam_service


class VoiceService:
    """Single voice facade used by the API. Sarvam is primary; browser TTS is fallback."""

    def transcribe(
        self,
        audio_bytes: bytes,
        filename: str = "audio.webm",
        language=None,
        content_type: str | None = None,
    ):
        return sarvam_service.transcribe(
            audio_bytes=audio_bytes,
            filename=filename,
            language_hint=language,
            content_type=content_type,
            keyterms=[
                "InsureAI",
                "policy",
                "claim",
                "premium",
                "coverage",
                "beneficiary",
            ],
        )

    def synthesize(self, text: str, language: str):
        return sarvam_service.synthesize(text, language)

    @property
    def configured(self):
        return sarvam_service.configured


voice_service = VoiceService()
