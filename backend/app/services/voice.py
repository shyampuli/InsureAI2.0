from app.services.sarvam_service import sarvam_service
from app.services.languages import normalize_language


KEYTERMS = {
    "en": ["policy", "claim", "premium", "coverage", "beneficiary"],
    "hi": ["पॉलिसी", "दावा", "प्रीमियम", "बीमा", "लाभार्थी"],
    "te": ["పాలసీ", "క్లెయిమ్", "ప్రీమియం", "బీమా", "లబ్ధిదారు"],
    "ta": ["பாலிசி", "கோரிக்கை", "பிரீமியம்", "காப்பீடு", "பயனாளி"],
    "fr": ["contrat", "sinistre", "prime", "garantie", "bénéficiaire"],
}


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
            keyterms=["InsureAI", *KEYTERMS[normalize_language(language)]],
        )

    def synthesize(self, text: str, language: str, audio_format: str = "wav"):
        return sarvam_service.synthesize(text, language, audio_format)

    def open_speech_stream(self, text: str, language: str):
        return sarvam_service.open_speech_stream(text, language)

    @property
    def configured(self):
        return sarvam_service.configured


voice_service = VoiceService()
