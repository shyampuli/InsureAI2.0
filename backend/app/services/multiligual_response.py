MESSAGES = {
    "en": {"unknown": "I can help with your policies, claims, premiums, payments, coverage, beneficiaries and policy activity."},
    "hi": {"unknown": "मैं आपकी पॉलिसी, क्लेम, प्रीमियम, भुगतान, कवरेज, लाभार्थियों और पॉलिसी गतिविधियों में मदद कर सकता हूँ।"},
    "te": {"unknown": "మీ పాలసీలు, క్లెయిమ్‌లు, ప్రీమియంలు, చెల్లింపులు, కవరేజ్, లబ్ధిదారులు మరియు పాలసీ కార్యకలాపాల గురించి నేను సహాయం చేయగలను."},
    "ta": {"unknown": "உங்கள் பாலிசிகள், கோரிக்கைகள், பிரீமியம், கட்டணங்கள், கவரேஜ், பயனாளிகள் மற்றும் பாலிசி செயல்பாடுகள் குறித்து நான் உதவ முடியும்."},
    "fr": {"unknown": "Je peux vous aider avec vos polices, réclamations, primes, paiements, couvertures, bénéficiaires et activités de police."},
}


def msg(language: str, key: str, **kwargs) -> str:
    text = MESSAGES.get(language, MESSAGES["en"]).get(key, MESSAGES["en"].get(key, ""))
    return text.format(**kwargs)
