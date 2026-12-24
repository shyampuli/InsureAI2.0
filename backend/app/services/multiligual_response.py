from datetime import date


MESSAGES = {
    "en": {"unknown": "I can help with your policies, claims, premiums, payments, coverage, beneficiaries and policy activity."},
    "hi": {"unknown": "मैं आपकी पॉलिसी, क्लेम, प्रीमियम, भुगतान, कवरेज, लाभार्थियों और पॉलिसी गतिविधियों में मदद कर सकता हूँ।"},
    "te": {"unknown": "మీ పాలసీలు, క్లెయిమ్‌లు, ప్రీమియంలు, చెల్లింపులు, కవరేజ్, లబ్ధిదారులు మరియు పాలసీ కార్యకలాపాల గురించి నేను సహాయం చేయగలను."},
    "ta": {"unknown": "உங்கள் பாலிசிகள், கோரிக்கைகள், பிரீமியம், கட்டணங்கள், கவரேஜ், பயனாளிகள் மற்றும் பாலிசி செயல்பாடுகள் குறித்து நான் உதவ முடியும்."},
    "fr": {"unknown": "Je peux vous aider avec vos polices, réclamations, primes, paiements, couvertures, bénéficiaires et activités de police."},
}

# These are display translations of known categorical values, never changes to
# stored records. Official plan names, personal names and identifiers stay exact.
TERMS = {
    "Active": {"hi": "सक्रिय", "te": "అమల్లో ఉంది", "ta": "செயலில் உள்ளது", "fr": "en vigueur"},
    "Inactive": {"hi": "निष्क्रिय", "te": "అమల్లో లేదు", "ta": "செயலில் இல்லை", "fr": "inactive"},
    "Expired": {"hi": "समाप्त", "te": "గడువు ముగిసింది", "ta": "காலாவதியானது", "fr": "expirée"},
    "Approved": {"hi": "स्वीकृत", "te": "ఆమోదించబడింది", "ta": "ஒப்புதல் அளிக்கப்பட்டது", "fr": "approuvée"},
    "Under Review": {"hi": "समीक्षाधीन", "te": "పరిశీలనలో ఉంది", "ta": "பரிசீலனையில் உள்ளது", "fr": "en cours d’examen"},
    "Pending": {"hi": "लंबित", "te": "నిర్ణయం ఇంకా తీసుకోలేదు", "ta": "நிலுவையில் உள்ளது", "fr": "en attente"},
    "Rejected": {"hi": "अस्वीकृत", "te": "తిరస్కరించబడింది", "ta": "நிராகரிக்கப்பட்டது", "fr": "rejetée"},
    "Denied": {"hi": "अस्वीकृत", "te": "తిరస్కరించబడింది", "ta": "நிராகரிக்கப்பட்டது", "fr": "refusée"},
    "Settled": {"hi": "निपटाया गया", "te": "పరిష్కరించబడింది", "ta": "தீர்வு காணப்பட்டது", "fr": "réglée"},
    "Paid": {"hi": "भुगतान किया गया", "te": "చెల్లించారు", "ta": "செலுத்தப்பட்டது", "fr": "payée"},
    "Due": {"hi": "भुगतान बाकी", "te": "చెల్లించాల్సి ఉంది", "ta": "செலுத்த வேண்டியுள்ளது", "fr": "à payer"},
    "Annual": {"hi": "वार्षिक", "te": "వార్షిక", "ta": "ஆண்டு", "fr": "annuelle"},
    "Monthly": {"hi": "मासिक", "te": "నెలవారీ", "ta": "மாதாந்திர", "fr": "mensuelle"},
    "Quarterly": {"hi": "त्रैमासिक", "te": "మూడు నెలలకొకసారి", "ta": "காலாண்டு", "fr": "trimestrielle"},
    "Health Insurance": {"hi": "स्वास्थ्य बीमा", "te": "ఆరోగ్య బీమా", "ta": "மருத்துவக் காப்பீடு", "fr": "assurance santé"},
    "Life Insurance": {"hi": "जीवन बीमा", "te": "జీవిత బీమా", "ta": "ஆயுள் காப்பீடு", "fr": "assurance vie"},
    "Hospitalization": {"hi": "अस्पताल में भर्ती", "te": "ఆసుపత్రిలో చేరి చికిత్స పొందడం", "ta": "மருத்துவமனையில் அனுமதிக்கப்பட்டு சிகிச்சை பெறுதல்", "fr": "hospitalisation"},
    "Emergency Treatment": {"hi": "आपातकालीन उपचार", "te": "అత్యవసర చికిత్స", "ta": "அவசர சிகிச்சை", "fr": "soins d’urgence"},
    "Pre/Post Hospitalization": {"hi": "अस्पताल में भर्ती होने से पहले और बाद के खर्च", "te": "ఆసుపత్రిలో చేరే ముందు, విడుదలైన తర్వాత అయ్యే ఖర్చులు", "ta": "மருத்துவமனையில் சேர்வதற்கு முன் மற்றும் வெளியேறிய பின் ஏற்படும் செலவுகள்", "fr": "frais avant et après hospitalisation"},
    "Life Protection": {"hi": "जीवन बीमा सुरक्षा", "te": "జీవిత బీమా రక్షణ", "ta": "ஆயுள் காப்பீட்டுப் பாதுகாப்பு", "fr": "protection vie"},
    "Medical Treatment": {"hi": "चिकित्सा उपचार", "te": "వైద్య చికిత్స", "ta": "மருத்துவ சிகிச்சை", "fr": "traitement médical"},
    "Spouse": {"hi": "जीवनसाथी", "te": "జీవిత భాగస్వామి", "ta": "வாழ்க்கைத் துணை", "fr": "conjoint"},
    "Premium Payment": {"hi": "प्रीमियम भुगतान", "te": "ప్రీమియం చెల్లింపు", "ta": "பிரீமியம் செலுத்துதல்", "fr": "paiement de prime"},
    "Claim Filed": {"hi": "दावा दर्ज किया गया", "te": "క్లెయిమ్ నమోదు", "ta": "கோரிக்கை பதிவு", "fr": "déclaration de sinistre"},
    "Coverage Update": {"hi": "बीमा सुरक्षा में बदलाव", "te": "బీమా రక్షణలో మార్పు", "ta": "காப்பீட்டுப் பாதுகாப்பில் மாற்றம்", "fr": "mise à jour des garanties"},
}

NOT_RECORDED = {
    "en": "not recorded", "hi": "दर्ज नहीं है", "te": "నమోదు కాలేదు",
    "ta": "பதிவு செய்யப்படவில்லை", "fr": "non renseigné",
}


def localize_term(value: str, language: str) -> str:
    return TERMS.get(value, {}).get(language, value)


MONTHS = {
    "en": "January February March April May June July August September October November December".split(),
    "hi": "जनवरी फ़रवरी मार्च अप्रैल मई जून जुलाई अगस्त सितंबर अक्टूबर नवंबर दिसंबर".split(),
    "te": "జనవరి ఫిబ్రవరి మార్చి ఏప్రిల్ మే జూన్ జూలై ఆగస్టు సెప్టెంబర్ అక్టోబర్ నవంబర్ డిసెంబర్".split(),
    "ta": "ஜனவரி பிப்ரவரி மார்ச் ஏப்ரல் மே ஜூன் ஜூலை ஆகஸ்ட் செப்டம்பர் அக்டோபர் நவம்பர் டிசம்பர்".split(),
    "fr": "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split(),
}


def localize_date(value: str, language: str) -> str:
    """Render the same recorded calendar date in natural, speech-friendly form."""
    try:
        recorded = date.fromisoformat(value)
    except (TypeError, ValueError):
        return value
    month = MONTHS.get(language, MONTHS["en"])[recorded.month - 1]
    if language in {"te", "ta"}:
        return f"{recorded.year} {month} {recorded.day}"
    return f"{recorded.day} {month} {recorded.year}"


def msg(language: str, key: str, **kwargs) -> str:
    text = MESSAGES.get(language, MESSAGES["en"]).get(key, MESSAGES["en"].get(key, ""))
    return text.format(**kwargs)
