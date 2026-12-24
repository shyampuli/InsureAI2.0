import pytest

from app.services.intent import detect_intent, detect_language
from tests.multilingual_cases import COLLOQUIAL_QUERIES, POLICY_VOICE_QUERIES

pytestmark = [pytest.mark.functional, pytest.mark.unit]


@pytest.mark.parametrize(
    ("question", "language", "intent"),
    [
        ("What are my policies?", "en", "policy_summary"),
        ("What policies do I have?", "en", "policy_summary"),
        ("How much premium is due?", "en", "premium_due"),
        ("When is my premium due?", "en", "premium_due"),
        ("What is my latest claim?", "en", "latest_claim"),
        ("What is my coverage?", "en", "coverage"),
        ("Who is my beneficiary?", "en", "beneficiaries"),
        ("What are my recent policy transactions?", "en", "transactions"),
        ("Show me my policy.", "en", "policy_summary"),
        ("Show me my policy details.", "en", "policy_details"),
        ("Show me my policy number.", "en", "policy_details"),
        ("నా పాలసీస్ ఏంటి?", "te", "policy_summary"),
        ("నాకు ఉన్న పాలసీలు ఏవి?", "te", "policy_summary"),
        ("నా పాలసీ వివరాలు చెప్పు", "te", "policy_details"),
        ("నా ప్రీమియం డ్యూ ఎంత?", "te", "premium_due"),
        ("నా ప్రీమియం ఎంత చెల్లించాలి?", "te", "premium_due"),
        ("నా క్లెయిమ్ స్టేటస్ ఏంటి?", "te", "latest_claim"),
        ("నా కవరేజ్ ఎంత?", "te", "coverage"),
        ("నా లబ్ధిదారుడు ఎవరు?", "te", "beneficiaries"),
        ("मेरी पॉलिसियां कौन सी हैं?", "hi", "policy_summary"),
        ("मेरा प्रीमियम कितना बाकी है?", "hi", "premium_due"),
        ("मेरे क्लेम का स्टेटस क्या है?", "hi", "latest_claim"),
        ("मेरी कवरेज कितनी है?", "hi", "coverage"),
        ("मेरी बेनिफिशियरी कौन है?", "hi", "beneficiaries"),
        ("मुझे मेरी बीमा योजनाएँ दिखाइए।", "hi", "policy_summary"),
        ("मेरी किस्त कितनी बची है?", "hi", "premium_due"),
        ("मेरे बीमा दावे की स्थिति क्या है?", "hi", "latest_claim"),
        ("मेरे भुगतान का रिकॉर्ड दिखाओ।", "hi", "payment_history"),
        ("எனது பாலிசிகள் என்ன?", "ta", "policy_summary"),
        ("எனது பிரீமியம் எவ்வளவு நிலுவையில் உள்ளது?", "ta", "premium_due"),
        ("எனது கிளைம் நிலை என்ன?", "ta", "latest_claim"),
        ("எனது கவரேஜ் என்ன?", "ta", "coverage"),
        ("என் காப்பீட்டுத் திட்டங்கள் என்ன?", "ta", "policy_summary"),
        ("என் காப்பீட்டுத்திட்டங்கள் என்ன?", "ta", "policy_summary"),
        ("நான் எவ்வளவு பிரீமியம் கட்ட வேண்டும்?", "ta", "premium_due"),
        ("என் கிளெய்ம் நிலை என்ன?", "ta", "latest_claim"),
        ("என் கட்டணப் பதிவுகள் என்ன?", "ta", "payment_history"),
        ("Quelles sont mes polices ?", "fr", "policy_summary"),
        ("Combien de prime dois-je payer ?", "fr", "premium_due"),
        ("Combien de prime ai-je payé ?", "fr", "premium_paid"),
        ("Quel est le statut de ma re\u0301clamation ?", "fr", "latest_claim"),
        ("Quelle est ma couverture ?", "fr", "coverage"),
        ("Quels sont mes contrats d’assurance ?", "fr", "policy_summary"),
        ("Quel est le montant de ma cotisation à régler ?", "fr", "premium_due"),
        ("Où en est mon dossier de sinistre ?", "fr", "latest_claim"),
        ("Montrez-moi mes garanties.", "fr", "coverage"),
        ("Quels sont les détails de mon contrat ?", "fr", "policy_details"),
        ("నా POLICY — DETAILS చెప్పు", "te", "policy_details"),
        ("నా premium ఎంత?", "te", "premium_due"),
        ("నా claim status ఏంటి?", "te", "latest_claim"),
        ("meri policy details kya hai", "hi", "policy_details"),
        ("mera premium due kitna hai", "hi", "premium_due"),
    ],
)
def test_multilingual_intent_phrases(question, language, intent):
    assert detect_intent(question, language) == intent


def test_french_dictation_language_inference():
    assert detect_language("Quel est le montant de la cotisation à régler ?") == "fr"


@pytest.mark.parametrize("question", ["నా పాలసీస్ ఏంటి?", "నా ప్రీమియం డ్యూ ఎంత?"])
def test_telugu_language_detection_respects_explicit_output_language(question):
    assert detect_language(question) == "te"
    assert detect_language(question, "te-IN") == "te"
    assert detect_language(question, "en") == "en"
    assert detect_intent(question, "en") == detect_intent(question)


@pytest.mark.parametrize(
    "question",
    [
        "ఈ రోజు వాతావరణం ఎలా ఉంది?",
        "రేపు అసైన్‌మెంట్ డ్యూ ఏంటి?",
        "What is a prime number?",
        "Soccer match resumption times",
        "What is an undercover operation?",
    ],
)
def test_unrelated_questions_remain_unknown(question):
    assert detect_intent(question) == "unknown"


@pytest.mark.parametrize(("question", "language", "intent"), [
    ("What is my premium due?", "en", "premium_due"),
    ("मेरा प्रीमियम कितना बाकी है?", "hi", "premium_due"),
    ("నా పాలసీస్ ఏంటి?", "te", "policy_summary"),
    ("నా ప్రీమియం డ్యూ ఎంత?", "te", "premium_due"),
    ("எனது பிரீமியம் எவ்வளவு நிலுவையில் உள்ளது?", "ta", "premium_due"),
    ("Quel est mon montant de prime à payer ?", "fr", "premium_due"),
])
def test_latency_demo_intents(question, language, intent):
    assert detect_intent(question, language) == intent


@pytest.mark.parametrize("question,expected", [
    ("నా latest క్లెయిమ్ ఏంటి?", "latest_claim"),
    ("నా లేటెస్ట్ claim ఏంటి?", "latest_claim"),
    ("मेरा latest दावा क्या है?", "latest_claim"),
    ("என் latest கோரிக்கை என்ன?", "latest_claim"),
    ("latest weather report", "unknown"),
    ("How do I file a claim?", "unknown"),
    ("నా లేటెస్ట్ సినిమా ఏంటి?", "unknown"),
    ("Show my claim history", "claim_history"),
    ("నా క్లెయిమ్‌లు", "claim_history"),
])
def test_claim_recency_requires_a_claim_term(question, expected):
    assert detect_intent(question) == expected


@pytest.mark.parametrize("question,expected", [
    ("मेरा पॉलिसी क्या है?", "policy_summary"),
    ("What is my policy number?", "policy_details"),
    ("मेरा पॉलिसी नंबर क्या है?", "policy_details"),
    ("என் பாலிசி எண் என்ன?", "policy_details"),
    ("What is my policy coverage?", "coverage"),
    ("What is my premium due?", "premium_due"),
    ("What is the government policy?", "unknown"),
])
def test_singular_policy_questions_preserve_specific_intents(question, expected):
    assert detect_intent(question) == expected


@pytest.mark.parametrize("question,language,expected", COLLOQUIAL_QUERIES)
def test_compositional_intent_matrix(question, language, expected):
    assert detect_intent(question, language) == expected


@pytest.mark.parametrize("question,expected", [
    ("मेरा प्रीमियम ड्यू क्या है?", "premium_due"),
    ("मेरा प्रीमियम डीयू कब है?", "premium_due"),
    ("मेरा प्रीमियम लियो क्या है?", "premium_due"),
    ("मेरा premium कितना है?", "premium_due"),
    ("mera premium kitna hai?", "premium_due"),
    ("मेरी पॉलिसी का प्रीमियम लियो क्या है?", "premium_due"),
    ("प्रीमियम भुगतान कितना बाकी है?", "premium_due"),
    ("मेरे प्रीमियम भुगतान का रिकॉर्ड दिखाओ", "payment_history"),
    ("Show my claims", "claim_history"),
    ("What is my latest claim status?", "latest_claim"),
    ("मेरा लियो क्या है?", "unknown"),
    ("What is a prime number?", "unknown"),
    ("When is my homework due?", "unknown"),
    ("How do I file a claim?", "unknown"),
])
def test_contextual_premium_and_unrelated_queries(question, expected):
    assert detect_intent(question) == expected


@pytest.mark.parametrize("question,language,expected", POLICY_VOICE_QUERIES)
def test_voice_policy_activity_and_plural_transcripts(question, language, expected):
    assert detect_intent(question, language) == expected


@pytest.mark.parametrize("question", ["What is extentivity?", "एक्टिविटी क्या है?", "What is today's school activity?"])
def test_activity_without_policy_context_remains_unknown(question):
    assert detect_intent(question) == "unknown"
