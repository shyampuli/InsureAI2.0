SUPPORTED_LANGUAGES = {
    "en": {"name": "English", "tts": "en-IN"},
    "hi": {"name": "Hindi", "tts": "hi-IN"},
    "te": {"name": "Telugu", "tts": "te-IN"},
    "ta": {"name": "Tamil", "tts": "ta-IN"},
    "fr": {"name": "French", "tts": "fr-FR"},
}


def normalize_language(language: str | None) -> str:
    if not language:
        return "en"
    value = language.lower().strip()
    for code in SUPPORTED_LANGUAGES:
        if value.startswith(code):
            return code
    return "en"


def language_name(language: str) -> str:
    return SUPPORTED_LANGUAGES[normalize_language(language)]["name"]


def tts_code(language: str) -> str:
    return SUPPORTED_LANGUAGES[normalize_language(language)]["tts"]
