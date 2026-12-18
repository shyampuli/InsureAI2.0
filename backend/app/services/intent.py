import re
import unicodedata

from app.services.languages import normalize_language

INTENT_KEYWORDS = {
    "en": {
        "policy_summary": ["what policies do i have", "what policies", "my policies", "show policies", "list policies", "insurance policies", "show my insurance", "which insurance plans", "what insurance do i have"],
        "policy_details": ["policy number", "policy details", "policy information", "plan name", "sum insured", "tell me about my policy"],
        "latest_claim": ["latest claim", "recent claim", "last claim", "latest claim status", "status of my latest claim", "status of my claim", "recent claim status", "claim status"],
        "claim_history": ["all claims", "claim history", "my claims", "show claims", "claims history"],
        "premium_paid": ["premium paid", "how much premium have i paid", "how much premium did i pay", "premiums paid", "amount paid in premium", "total premium paid"],
        "premium_due": ["premium due", "premium pending", "how much premium is pending", "how much premium do i need to pay", "how much premium do i still have to pay", "how much premium is still due", "what premium do i still owe", "pending premium", "next premium", "when is my next premium due", "when is my premium due", "premium due date"],
        "payment_history": ["payment history", "premium payments", "payment records", "show my payments", "show my payment history", "payments"],
        "coverage": ["what does my insurance cover", "what does my policy cover", "what is covered under my policy", "show my coverage", "my policy coverage", "my insurance benefits", "coverage", "covered", "benefits", "what is covered"],
        "beneficiaries": ["beneficiary", "beneficiaries", "nominee", "nominees", "who are my beneficiaries", "who is my nominee"],
        "transactions": ["transactions", "transaction history", "recent transactions", "recent policy activity", "policy activity", "show my policy activity", "what transactions happened recently"],
        "renewal": ["renewal", "renew", "expire", "expiration", "expiry", "when does my policy expire", "when is my policy expiring"],
        "customer_profile": ["my profile", "my details", "my email", "my phone", "registered email", "customer details"],
    },
    "hi": {
        "policy_summary": ["मेरी पॉलिसी", "मेरी पॉलिसियां", "मेरी पॉलिसियाँ", "मेरे पास कौन सी पॉलिसी", "पॉलिसियां दिखाओ", "बीमा पॉलिसी", "मेरी बीमा योजनाएँ", "मेरी बीमा योजनाएं", "मेरे बीमा प्लान"],
        "policy_details": ["पॉलिसी नंबर", "पॉलिसी विवरण", "पॉलिसी की जानकारी", "बीमा राशि", "बीमा योजना की जानकारी"],
        "latest_claim": ["नवीनतम क्लेम", "नया क्लेम", "क्लेम की स्थिति", "मेरे क्लेम की स्थिति", "हाल के क्लेम की स्थिति", "क्लेम का स्टेटस", "दावे की स्थिति", "सबसे हाल का दावा", "बीमा दावे का स्टेटस"],
        "claim_history": ["सभी क्लेम", "क्लेम इतिहास", "मेरे क्लेम", "मेरे दावे", "दावों का इतिहास"],
        "premium_paid": ["प्रीमियम कितना भुगतान", "प्रीमियम भुगतान", "कितना प्रीमियम दिया", "मैंने कितना प्रीमियम दिया"],
        "premium_due": ["प्रीमियम कब देना है", "अगला प्रीमियम", "प्रीमियम की तारीख", "कितना प्रीमियम बाकी है", "प्रीमियम बकाया"],
        "payment_history": ["भुगतान इतिहास", "प्रीमियम भुगतान इतिहास", "मेरे भुगतान", "भुगतान का रिकॉर्ड", "किस्तों का रिकॉर्ड"],
        "coverage": ["मेरी पॉलिसी में क्या कवर है", "कवरेज", "क्या कवर है", "बीमा में क्या शामिल है", "मेरे बीमे में क्या शामिल है"],
        "beneficiaries": ["लाभार्थी", "नॉमिनी", "मेरे नॉमिनी", "बेनिफिशियरी", "नामांकित व्यक्ति"],
        "transactions": ["लेनदेन", "लेनदेन इतिहास", "मेरे लेनदेन", "पॉलिसी गतिविधि", "पॉलिसी के लेन देन"],
        "renewal": ["नवीनीकरण", "पॉलिसी कब समाप्त", "पॉलिसी की समाप्ति", "पॉलिसी कब खत्म", "पॉलिसी कब खत्म होगी"],
        "customer_profile": ["मेरी प्रोफाइल", "मेरी जानकारी", "मेरा ईमेल", "मेरा फोन"],
    },
    "te": {
        "policy_summary": ["నా పాలసీలు", "నాకు ఉన్న పాలసీలు", "నా ఇన్సూరెన్స్ పాలసీలు", "పాలసీలు చూపించు", "పాలసీలు ఏవి", "పాలసీస్ ఏంటి", "పాలసీస్ ఏమిటి", "నా పాలసీ ఏంటి"],
        "policy_details": ["పాలసీ నంబర్", "పాలసీ వివరాలు", "పాలసీ సమాచారం", "బీమా మొత్తం"],
        "latest_claim": ["నా తాజా క్లెయిమ్", "తాజా క్లెయిమ్", "క్లెయిమ్ స్థితి", "నా క్లెయిమ్ స్థితి", "క్లెయిమ్ స్టేటస్", "క్లెయిం స్టేటస్"],
        "claim_history": ["అన్ని క్లెయిమ్‌లు", "క్లెయిమ్ చరిత్ర", "నా క్లెయిమ్‌లు"],
        "premium_paid": ["నేను ఎంత ప్రీమియం చెల్లించాను", "ప్రీమియం చెల్లింపులు", "చెల్లించిన ప్రీమియం"],
        "premium_due": ["తదుపరి ప్రీమియం", "ప్రీమియం ఎప్పుడు చెల్లించాలి", "ప్రీమియం గడువు", "ఎంత ప్రీమియం బాకీ ఉంది", "నా premium ఎంత"],
        "payment_history": ["చెల్లింపు చరిత్ర", "ప్రీమియం చెల్లింపు చరిత్ర", "నా చెల్లింపులు"],
        "coverage": ["నా పాలసీలో ఏమి కవర్ అవుతుంది", "కవరేజ్", "ఏమి కవర్ అవుతుంది"],
        "beneficiaries": ["లబ్ధిదారు", "లబ్ధిదారుడు", "లబ్ధిదారులు", "నామినీ", "నా నామినీ"],
        "transactions": ["లావాదేవీలు", "లావాదేవీల చరిత్ర", "నా లావాదేవీలు", "పాలసీ కార్యకలాపాలు"],
        "renewal": ["పునరుద్ధరణ", "పాలసీ ఎప్పుడు ముగుస్తుంది", "పాలసీ గడువు"],
        "customer_profile": ["నా ప్రొఫైల్", "నా వివరాలు", "నా ఇమెయిల్", "నా ఫోన్"],
    },
    "ta": {
        "policy_summary": ["எனது பாலிசிகள்", "என் பாலிசிகள்", "என்னிடம் உள்ள பாலிசிகள்", "எனது காப்பீட்டு பாலிசிகள்", "பாலிசிகளை காட்டு", "என் காப்பீட்டுத் திட்டங்கள்", "என் காப்பீட்டுத்திட்டங்கள்", "எனது காப்பீட்டு திட்டங்கள்"],
        "policy_details": ["பாலிசி எண்", "பாலிசி விவரங்கள்", "பாலிசி தகவல்", "காப்பீட்டுத் திட்ட விவரங்கள்"],
        "latest_claim": ["எனது சமீபத்திய கோரிக்கை", "சமீபத்திய கிளைம்", "கோரிக்கையின் நிலை", "எனது கிளைம் நிலை", "கிளைம் நிலை", "கிளெய்ம் நிலை", "கிளைமின் நிலை", "இழப்பீட்டுக் கோரிக்கையின் நிலை"],
        "claim_history": ["அனைத்து கோரிக்கைகள்", "கோரிக்கை வரலாறு", "எனது கோரிக்கைகள்", "என் கிளைம்கள்"],
        "premium_paid": ["நான் எவ்வளவு பிரீமியம் செலுத்தினேன்", "பிரீமியம் செலுத்தியது", "செலுத்திய பிரீமியம்"],
        "premium_due": ["அடுத்த பிரீமியம்", "பிரீமியம் எப்போது செலுத்த வேண்டும்", "பிரீமியம் காலக்கெடு", "எவ்வளவு பிரீமியம் நிலுவையில் உள்ளது"],
        "payment_history": ["கட்டண வரலாறு", "பிரீமியம் கட்டண வரலாறு", "எனது கட்டணங்கள்", "என் கட்டணப் பதிவுகள்"],
        "coverage": ["எனது பாலிசியில் என்ன கவர் செய்யப்படுகிறது", "எனது பாலிசி என்ன கவர் செய்கிறது", "கவரேஜ்", "என்ன கவர் செய்யப்படுகிறது", "என் காப்பீடு எதை உள்ளடக்கும்"],
        "beneficiaries": ["பயனாளி", "பயனாளிகள்", "பயனாளர்கள்", "நாமினி", "வாரிசுதாரர்"],
        "transactions": ["பரிவர்த்தனைகள்", "பரிவர்த்தனை வரலாறு", "எனது பரிவர்த்தனைகள்", "பாலிசி செயல்பாடுகள்"],
        "renewal": ["புதுப்பித்தல்", "பாலிசி எப்போது முடியும்", "பாலிசி காலாவதி"],
        "customer_profile": ["எனது சுயவிவரம்", "எனது விவரங்கள்", "எனது மின்னஞ்சல்", "எனது தொலைபேசி"],
    },
    "fr": {
        "policy_summary": ["mes polices", "quelles polices", "mes assurances", "afficher mes polices", "mes contrats d’assurance", "quels contrats d’assurance", "quelles assurances ai-je"],
        "policy_details": ["numéro de police", "détails de la police", "informations sur la police", "détails de mon contrat", "numéro de contrat"],
        "latest_claim": ["dernière réclamation", "réclamation récente", "statut de ma réclamation", "statut de la dernière réclamation", "dernier sinistre", "statut de mon sinistre", "où en est mon dossier de sinistre"],
        "claim_history": ["toutes mes réclamations", "historique des réclamations", "mes réclamations", "mes sinistres", "historique des sinistres"],
        "premium_paid": ["prime payée", "primes payées", "combien de prime ai-je payé", "combien de prime ai-je déjà payé", "cotisations déjà réglées"],
        "premium_due": ["prochaine prime", "quand payer ma prime", "date d'échéance", "prime en attente", "combien de prime est en attente"],
        "payment_history": ["historique des paiements", "paiements de prime", "mes paiements", "historique de mes règlements"],
        "coverage": ["que couvre ma police", "couverture", "ce qui est couvert", "que couvre mon assurance", "mes garanties", "garanties de mon contrat"],
        "beneficiaries": ["bénéficiaire", "bénéficiaires", "nominee", "qui sont mes bénéficiaires"],
        "transactions": ["transactions", "historique des transactions", "activité récente de la police", "activité de ma police", "opérations sur mon contrat"],
        "renewal": ["renouvellement", "quand ma police expire", "expiration", "quand mon contrat prend fin"],
        "customer_profile": ["mon profil", "mes informations", "mon adresse e-mail", "mon téléphone"],
    },
}

# Require both an insurance premium and a due/payment cue when the words are
# separated or reordered in the transcript.
PREMIUM_TERMS = (
    "premium", "premiums", "प्रीमियम", "किस्त", "ప్రీమియం",
    "பிரீமியம்", "தவணை", "prime", "primes", "cotisation", "cotisations",
)
PREMIUM_DUE_CUES = (
    "due", "pending", "do i owe", "need to pay",
    "बाकी", "बकाया", "देना है", "बची है", "चुकानी है",
    "డ్యూ", "బాకీ", "చెల్లించాలి",
    "நிலுவையில்", "செலுத்த வேண்டும்", "கட்ட வேண்டும்",
    "dois-je payer", "à payer", "en attente", "reste à payer", "à régler",
)


def _normalize_for_matching(text: str) -> str:
    text = unicodedata.normalize("NFC", text).casefold()
    text = text.replace("\u200c", "").replace("\u200d", "")
    text = "".join(" " if unicodedata.category(char).startswith("P") else char for char in text)
    return " ".join(text.split())


def _bounded_phrase(text: str) -> str:
    return f" {_normalize_for_matching(text)} "


_INTENT_PHRASES = {
    language: {
        intent: tuple(_bounded_phrase(phrase) for phrase in phrases)
        for intent, phrases in intents.items()
    }
    for language, intents in INTENT_KEYWORDS.items()
}
_PREMIUM_TERMS = tuple(map(_bounded_phrase, PREMIUM_TERMS))
_PREMIUM_DUE_CUES = tuple(map(_bounded_phrase, PREMIUM_DUE_CUES))
_POLICY_SUMMARY_FALLBACKS = tuple(map(_bounded_phrase, ("show me my policy", "show my policy")))
_FRENCH_MARKERS = tuple(map(_bounded_phrase, (
    "réclamation", "couverture", "paiement", "mes", "mon", "ma", "dois-je",
    "contrat d’assurance", "contrats d’assurance", "cotisation", "sinistre",
)))


def detect_language(text: str, requested_language: str | None = None) -> str:
    if requested_language:
        normalized = normalize_language(requested_language)
        if normalized in INTENT_KEYWORDS:
            return normalized
    if re.search(r"[\u0C00-\u0C7F]", text):
        return "te"
    if re.search(r"[\u0B80-\u0BFF]", text):
        return "ta"
    if re.search(r"[\u0900-\u097F]", text):
        return "hi"
    normalized = _bounded_phrase(text)
    if any(marker in normalized for marker in _FRENCH_MARKERS):
        return "fr"
    return "en"


def detect_intent(text: str, language: str | None = None) -> str:
    language = detect_language(text, language)
    normalized = _bounded_phrase(text)

    # Score rather than first-match so a phrase such as "latest claim status"
    # does not accidentally get routed to a broad "claim" intent.
    best_intent = "unknown"
    best_score = 0
    for lang in dict.fromkeys((language, *_INTENT_PHRASES)):
        for intent, phrases in _INTENT_PHRASES[lang].items():
            score = max((len(phrase) for phrase in phrases if phrase in normalized), default=0)
            if score > best_score:
                best_score = score
                best_intent = intent
    if (
        best_intent == "unknown"
        and any(term in normalized for term in _PREMIUM_TERMS)
        and any(cue in normalized for cue in _PREMIUM_DUE_CUES)
    ):
        return "premium_due"
    if best_intent == "unknown" and any(phrase in normalized for phrase in _POLICY_SUMMARY_FALLBACKS):
        return "policy_summary"
    return best_intent
