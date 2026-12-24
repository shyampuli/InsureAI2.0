import re
import unicodedata

from app.services.languages import normalize_language

INTENT_KEYWORDS = {
    "en": {
        "policy_summary": ["what policies do i have", "what policies", "my policies", "show policies", "list policies", "insurance policies", "show my insurance", "which insurance plans", "what insurance do i have", "which policy do i have", "what policy do i have"],
        "policy_details": ["policy number", "policy details", "policy information", "plan name", "sum insured", "tell me about my policy"],
        "latest_claim": ["latest claim", "recent claim", "last claim", "latest claim status", "status of my latest claim", "status of my claim", "recent claim status", "claim status", "my claim status", "most recent claim", "newest claim", "what happened to my claim", "how is my claim doing"],
        "claim_history": ["all claims", "claim history", "my claims", "show claims", "claims history"],
        "premium_paid": ["premium paid", "how much premium have i paid", "how much premium did i pay", "premiums paid", "amount paid in premium", "total premium paid"],
        "premium_due": ["premium due", "premium pending", "how much premium is pending", "how much premium do i need to pay", "how much premium do i still have to pay", "how much premium is still due", "what premium do i still owe", "pending premium", "next premium", "when is my next premium due", "when is my premium due", "premium due date"],
        "payment_history": ["payment history", "premium payments", "premium payment history", "payment records", "show my payments", "show my payment history", "payments"],
        "coverage": ["what does my insurance cover", "what does my policy cover", "what is covered under my policy", "show my coverage", "my policy coverage", "my insurance benefits", "coverage", "covered", "benefits", "what is covered"],
        "beneficiaries": ["beneficiary", "beneficiaries", "nominee", "nominees", "who are my beneficiaries", "who is my nominee"],
        "transactions": ["transactions", "transaction history", "recent transactions", "recent policy activity", "policy activity", "show my policy activity", "what transactions happened recently"],
        "renewal": ["renewal", "renew", "expire", "expiration", "expiry", "when does my policy expire", "when is my policy expiring"],
        "customer_profile": ["my profile", "my details", "my email", "my phone", "registered email", "customer details"],
    },
    "hi": {
        "policy_summary": ["मेरी पॉलिसी", "मेरी पॉलिसियां", "मेरी पॉलिसियाँ", "मेरे पास कौन सी पॉलिसी", "पॉलिसियां दिखाओ", "बीमा पॉलिसी", "मेरी बीमा योजनाएँ", "मेरी बीमा योजनाएं", "मेरे बीमा प्लान", "मेरा पॉलिसी क्या है", "मेरा पॉलिसी कौन सा है", "मेरा बीमा क्या है", "मेरी पालिसी क्या है", "मेरा पालिसी क्या है", "मेरा policy क्या है", "meri policy kya hai", "mera policy kya hai"],
        "policy_details": ["पॉलिसी नंबर", "पॉलिसी विवरण", "पॉलिसी की जानकारी", "बीमा राशि", "बीमा योजना की जानकारी"],
        "latest_claim": ["नवीनतम क्लेम", "नया क्लेम", "क्लेम की स्थिति", "मेरे क्लेम की स्थिति", "हाल के क्लेम की स्थिति", "क्लेम का स्टेटस", "दावे की स्थिति", "सबसे हाल का दावा", "बीमा दावे का स्टेटस", "लेटेस्ट क्लेम", "लेटेस्ट क्लेम का स्टेटस", "नवीनतम दावा", "ताज़ा दावा", "ताजा दावा", "आखिरी क्लेम", "पिछला क्लेम", "मेरे दावे का क्या हुआ"],
        "claim_history": ["सभी क्लेम", "क्लेम इतिहास", "मेरे क्लेम", "मेरे दावे", "दावों का इतिहास"],
        "premium_paid": ["प्रीमियम कितना भुगतान", "प्रीमियम भुगतान", "कितना प्रीमियम दिया", "मैंने कितना प्रीमियम दिया"],
        "premium_due": ["प्रीमियम कब देना है", "अगला प्रीमियम", "प्रीमियम की तारीख", "कितना प्रीमियम बाकी है", "प्रीमियम बकाया"],
        "payment_history": ["भुगतान इतिहास", "प्रीमियम भुगतान इतिहास", "मेरे भुगतान", "भुगतान का रिकॉर्ड", "किस्तों का रिकॉर्ड"],
        "coverage": ["मेरी पॉलिसी में क्या कवर है", "कवरेज", "क्या कवर है", "बीमा में क्या शामिल है", "मेरे बीमे में क्या शामिल है"],
        "beneficiaries": ["लाभार्थी", "लाभार्थियों", "नॉमिनी", "नामिनी", "मेरे नॉमिनी", "बेनिफिशियरी", "बेनिफिशियरीज़", "बेनिफिशियरीज", "बेनिफिशियरीस", "बेनिफिशियरीज़", "बेनिफिशरी", "बेनिफिशरीज़", "नामांकित व्यक्ति"],
        "transactions": ["लेनदेन", "लेनदेन इतिहास", "मेरे लेनदेन", "पॉलिसी गतिविधि", "पॉलिसी के लेन देन"],
        "renewal": ["नवीनीकरण", "पॉलिसी कब समाप्त", "पॉलिसी की समाप्ति", "पॉलिसी कब खत्म", "पॉलिसी कब खत्म होगी"],
        "customer_profile": ["मेरी प्रोफाइल", "मेरी जानकारी", "मेरा ईमेल", "मेरा फोन"],
    },
    "te": {
        "policy_summary": ["నా పాలసీలు", "నా పాలసీస్", "నాకు ఉన్న పాలసీలు", "నా ఇన్సూరెన్స్ పాలసీలు", "పాలసీలు చూపించు", "పాలసీలు ఏవి", "పాలసీస్ ఏంటి", "పాలసీస్ ఏమిటి", "నా పాలసీ ఏంటి", "నా పాలసీ ఏమిటి", "నా పాలసీ ఏది", "నా పాలసి ఏంటి", "నా policy ఏంటి"],
        "policy_details": ["పాలసీ నంబర్", "పాలసీ వివరాలు", "పాలసీ సమాచారం", "బీమా మొత్తం"],
        "latest_claim": ["నా తాజా క్లెయిమ్", "తాజా క్లెయిమ్", "క్లెయిమ్ స్థితి", "నా క్లెయిమ్ స్థితి", "క్లెయిమ్ స్టేటస్", "క్లెయిం స్టేటస్", "లేటెస్ట్ క్లెయిమ్", "లేటెస్ట్ క్లెయిం", "లేటెస్ట్ క్లైమ్", "చివరి క్లెయిమ్", "ఇటీవలి క్లెయిమ్", "నా క్లెయిమ్ ఏమైంది"],
        "claim_history": ["అన్ని క్లెయిమ్‌లు", "క్లెయిమ్ చరిత్ర", "నా క్లెయిమ్‌లు"],
        "premium_paid": ["నేను ఎంత ప్రీమియం చెల్లించాను", "ప్రీమియం చెల్లింపులు", "చెల్లించిన ప్రీమియం"],
        "premium_due": ["తదుపరి ప్రీమియం", "ప్రీమియం ఎప్పుడు చెల్లించాలి", "ప్రీమియం గడువు", "ఎంత ప్రీమియం బాకీ ఉంది", "నా premium ఎంత"],
        "payment_history": ["చెల్లింపు చరిత్ర", "ప్రీమియం చెల్లింపు చరిత్ర", "నా చెల్లింపులు"],
        "coverage": ["నా పాలసీలో ఏమి కవర్ అవుతుంది", "కవరేజ్", "ఏమి కవర్ అవుతుంది"],
        "beneficiaries": ["లబ్ధిదారు", "లబ్ధిదారుడు", "లబ్ధిదారులు", "నామినీ", "నా నామినీ", "నామిని", "బెనిఫిషియరీ", "బెనిఫిషియరీస్", "బెనిఫిషియరీలు", "బెనిఫిషరీ"],
        "transactions": ["లావాదేవీలు", "లావాదేవీల చరిత్ర", "నా లావాదేవీలు", "పాలసీ కార్యకలాపాలు"],
        "renewal": ["పునరుద్ధరణ", "పాలసీ ఎప్పుడు ముగుస్తుంది", "పాలసీ గడువు"],
        "customer_profile": ["నా ప్రొఫైల్", "నా వివరాలు", "నా ఇమెయిల్", "నా ఫోన్"],
    },
    "ta": {
        "policy_summary": ["எனது பாலிசிகள்", "என் பாலிசிகள்", "என்னிடம் உள்ள பாலிசிகள்", "எனது காப்பீட்டு பாலிசிகள்", "பாலிசிகளை காட்டு", "என் காப்பீட்டுத் திட்டங்கள்", "என் காப்பீட்டுத்திட்டங்கள்", "எனது காப்பீட்டு திட்டங்கள்", "எனது பாலிசி என்ன", "என் பாலிசி என்ன", "என் காப்பீடு என்ன", "என் policy என்ன"],
        "policy_details": ["பாலிசி எண்", "பாலிசி விவரங்கள்", "பாலிசி தகவல்", "காப்பீட்டுத் திட்ட விவரங்கள்"],
        "latest_claim": ["எனது சமீபத்திய கோரிக்கை", "சமீபத்திய கிளைம்", "கோரிக்கையின் நிலை", "எனது கிளைம் நிலை", "கிளைம் நிலை", "கிளெய்ம் நிலை", "கிளைமின் நிலை", "இழப்பீட்டுக் கோரிக்கையின் நிலை", "லேட்டஸ்ட் கிளைம்", "லேட்டஸ்ட் கிளெய்ம்", "லேட்டஸ்ட் கிளேம்", "சமீபத்திய காப்பீட்டுக் கோரிக்கை", "கடைசி கோரிக்கை", "கடைசி கிளைம்", "என் கோரிக்கை என்ன ஆனது"],
        "claim_history": ["அனைத்து கோரிக்கைகள்", "கோரிக்கை வரலாறு", "எனது கோரிக்கைகள்", "என் கிளைம்கள்"],
        "premium_paid": ["நான் எவ்வளவு பிரீமியம் செலுத்தினேன்", "பிரீமியம் செலுத்தியது", "செலுத்திய பிரீமியம்"],
        "premium_due": ["அடுத்த பிரீமியம்", "பிரீமியம் எப்போது செலுத்த வேண்டும்", "பிரீமியம் காலக்கெடு", "எவ்வளவு பிரீமியம் நிலுவையில் உள்ளது"],
        "payment_history": ["கட்டண வரலாறு", "பிரீமியம் கட்டண வரலாறு", "எனது கட்டணங்கள்", "என் கட்டணப் பதிவுகள்"],
        "coverage": ["எனது பாலிசியில் என்ன கவர் செய்யப்படுகிறது", "எனது பாலிசி என்ன கவர் செய்கிறது", "கவரேஜ்", "என்ன கவர் செய்யப்படுகிறது", "என் காப்பீடு எதை உள்ளடக்கும்"],
        "beneficiaries": ["பயனாளி", "பயனாளிகள்", "பயனாளர்கள்", "நாமினி", "நாமினிகள்", "வாரிசுதாரர்", "பெனிஃபிஷியரி", "பெனிபிஷியரி", "பெனிஃபிஷியரீஸ்", "பெனிபிஷியரீஸ்"],
        "transactions": ["பரிவர்த்தனைகள்", "பரிவர்த்தனை வரலாறு", "எனது பரிவர்த்தனைகள்", "பாலிசி செயல்பாடுகள்"],
        "renewal": ["புதுப்பித்தல்", "பாலிசி எப்போது முடியும்", "பாலிசி காலாவதி"],
        "customer_profile": ["எனது சுயவிவரம்", "எனது விவரங்கள்", "எனது மின்னஞ்சல்", "எனது தொலைபேசி"],
    },
    "fr": {
        "policy_summary": ["mes polices", "quelles polices", "mes assurances", "afficher mes polices", "mes contrats d’assurance", "quels contrats d’assurance", "quelles assurances ai-je", "quelle est ma police", "quelle police ai-je", "quel est mon contrat", "quelle est mon assurance"],
        "policy_details": ["numéro de police", "détails de la police", "informations sur la police", "détails de mon contrat", "numéro de contrat"],
        "latest_claim": ["dernière réclamation", "réclamation récente", "statut de ma réclamation", "statut de la dernière réclamation", "dernier sinistre", "statut de mon sinistre", "où en est mon dossier de sinistre", "derniere reclamation", "dernier dossier de sinistre", "dernière demande d’indemnisation", "déclaration de sinistre la plus récente", "sinistre le plus récent", "où en est ma réclamation"],
        "claim_history": ["toutes mes réclamations", "historique des réclamations", "mes réclamations", "mes sinistres", "historique des sinistres"],
        "premium_paid": ["prime payée", "primes payées", "combien de prime ai-je payé", "combien de prime ai-je déjà payé", "cotisations déjà réglées"],
        "premium_due": ["prochaine prime", "quand payer ma prime", "date d'échéance", "prime en attente", "montant de prime à payer", "combien de prime est en attente"],
        "payment_history": ["historique des paiements", "paiements de prime", "mes paiements", "historique de mes règlements"],
        "coverage": ["que couvre ma police", "couverture", "ce qui est couvert", "que couvre mon assurance", "mes garanties", "garanties de mon contrat"],
        "beneficiaries": ["bénéficiaire", "bénéficiaires", "beneficiaire", "beneficiaires", "nominee", "qui sont mes bénéficiaires", "ayant droit", "ayants droit"],
        "transactions": ["transactions", "historique des transactions", "activité récente de la police", "activité de ma police", "opérations sur mon contrat"],
        "renewal": ["renouvellement", "quand ma police expire", "expiration", "quand mon contrat prend fin"],
        "customer_profile": ["mon profil", "mes informations", "mon adresse e-mail", "mon téléphone"],
    },
}

# Require both an insurance premium and a due/payment cue when the words are
# separated or reordered in the transcript.
PREMIUM_TERMS = (
    "premium", "premiums", "प्रीमियम", "प्रेमियम", "प्रीमियम्स", "किस्त", "किश्त", "प्रीमीअम", "kist",
    "ప్రీమియం", "ప్రీమియము", "ప్రీమియమ్స్", "பிரீமியம்", "ப்ரீமியம்", "பிரிமியம்", "தவணை",
)
PREMIUM_DUE_CUES = (
    "due", "pending", "overdue", "outstanding", "do i owe", "need to pay", "have to pay", "upcoming", "next",
    # Speech recognition can render the English word "due" in several ways.
    # These aliases are only considered alongside a premium or payment term.
    "ड्यू", "डू", "द्यू", "डीयू", "डियू", "लियो", "देय", "बाकी", "बकाया", "देना है", "बची है", "चुकानी है", "भुगतान करना है", "अगला", "बाकि", "baki", "bakaya", "dena hai",
    "డ్యూ", "డూ", "దే", "బాకీ", "బకాయి", "చెల్లించాలి", "చెల్లించాల్సిన", "తదుపరి", "గడువు",
    "டியூ", "ட்யூ", "நிலுவை", "நிலுவையில்", "செலுத்த வேண்டும்", "செலுத்த வேண்டிய", "கட்ட வேண்டும்", "அடுத்த", "காலக்கெடு",
    "dois-je payer", "à payer", "a payer", "en attente", "en retard", "reste à payer", "à régler", "a regler", "dû", "prochaine", "échéance", "echeance",
)

# Component matching handles different word order, code-mixed speech and known
# transcription spellings without sending a classification request to the LLM.
# Keep ambiguous words paired with an insurance concept or personal context.
_COMPONENT_TERMS = {
    "premium": PREMIUM_TERMS,
    "french_premium": ("prime", "primes", "cotisation", "cotisations"),
    "due": PREMIUM_DUE_CUES,
    "paid": (
        "paid", "already paid", "have paid", "payment made", "total paid",
        "चुकाया", "चुकाए", "भरा", "भरी", "दिया", "दिए", "भुगतान किया", "भुगतान कर चुका", "पे किया", "पे कर चुका", "भर चुका", "जमा किया", "paid kitna", "bhar chuka", "chukaya",
        "చెల్లించాను", "చెల్లించిన", "చెల్లించా", "కట్టాను", "కట్టిన", "పెయిడ్",
        "செலுத்தினேன்", "செலுத்திய", "கட்டினேன்", "கட்டிய", "பேடு", "பெய்டு",
        "payé", "payée", "paye", "payee", "payés", "réglé", "réglée", "versé", "déjà payé",
    ),
    "history": (
        "history", "records", "all", "list", "इतिहास", "हिस्ट्री", "रिकॉर्ड", "सभी", "सारे", "purane", "history dikhao",
        "చరిత్ర", "హిస్టరీ", "రికార్డులు", "అన్ని", "అన్నీ", "జాబితా",
        "வரலாறு", "ஹிஸ்டரி", "பதிவுகள்", "அனைத்து", "அனைத்தும்", "பட்டியல்",
        "historique", "toutes", "tous", "liste", "relevé", "releve",
    ),
    "payment": (
        "payment", "payments", "भुगतान", "पेमेंट", "पेमेंट्स", "पेमेंट हिस्ट्री", "bhugtan",
        "చెల్లింపు", "చెల్లింపులు", "పేమెంట్", "పేమెంట్స్",
        "கட்டணம்", "கட்டணங்கள்", "செலுத்துதல்", "பேமெண்ட்", "பேமெண்ட்ஸ்", "paiement", "paiements", "règlement", "règlements", "reglement", "reglements",
    ),
    "policy": (
        "policy", "policies", "insurance plan", "insurance plans", "insurance contract", "insurance contracts", "पॉलिसी", "पॉलिसियां", "पॉलिसियाँ", "पॉलिसियों", "पॉलिसीज़", "पॉलिसीज", "पॉलिसीस", "पालिसी", "पालिसीज़", "पालिसीज", "बीमा योजना", "बीमा योजनाएं", "बीमा प्लान",
        "పాలసీ", "పాలసి", "పాలసీలు", "పాలసీస్", "పాలసీకి", "పాలసీలో", "బీమా పథకం",
        "பாலிசி", "பாலிசிகள்", "பாலிசீஸ்", "பாலிசிக்கு", "பாலிசியின்", "காப்பீட்டுத் திட்டம்", "காப்பீடு", "police", "polices", "contrat", "contrats", "assurance", "assurances",
    ),
    "details": (
        "details", "detail", "number", "information", "plan name", "sum insured", "नंबर", "नम्बर", "संख्या", "डिटेल", "डिटेल्स", "विवरण", "जानकारी", "बीमा राशि", "number batao",
        "నంబర్", "సంఖ్య", "వివరాలు", "సమాచారం", "డీటెయిల్స్", "డీటేల్స్", "బీమా మొత్తం",
        "எண்", "எண்ணை", "விவரம்", "விவரங்கள்", "தகவல்", "டீடெய்ல்ஸ்", "காப்பீட்டுத் தொகை",
        "numéro", "numero", "détails", "details", "informations", "capital assuré", "capital assure",
    ),
    "coverage": (
        "coverage", "cover", "covered", "benefits", "deductible", "कवरेज", "कवर", "बीमा सुरक्षा", "बीमा सुविधाएँ", "कवरेंज", "कटौती",
        "కవరేజ్", "కవరేజీ", "కవర్", "బీమా రక్షణ", "బీమా సదుపాయాలు", "మినహాయింపు",
        "கவரேஜ்", "கவர்", "காப்பீட்டுப் பாதுகாப்பு", "பாதுகாப்புகள்", "காப்பீட்டுப் பயன்கள்", "couverture", "couvre", "garantie", "garanties", "franchise", "franchises",
    ),
    "beneficiary": (
        "nominee", "nominees", "beneficiary", "beneficiaries", "नॉमिनी", "नामिनी", "नॉमिनीज़", "लाभार्थी", "लाभार्थियों", "बेनिफिशियरी", "बेनिफिशियरीज़", "बेनिफिशियरीज", "बेनिफिशरी", "labharthi", "nomini",
        "నామినీ", "నామిని", "నామినీలు", "లబ్ధిదారులు", "లబ్ధిదారు", "బెనిఫిషియరీ", "బెనిఫిషియరీస్", "బెనిఫిషియరీలు",
        "நாமினி", "நாமினிகள்", "பயனாளி", "பயனாளிகள்", "பயனாளர்கள்", "பெனிபிஷியரி", "பெனிஃபிஷியரி", "பெனிபிஷியரீஸ்", "bénéficiaire", "bénéficiaires", "beneficiaire", "beneficiaires", "ayant droit", "ayants droit",
    ),
    "transaction": (
        "transaction", "transactions", "policy activity", "लेनदेन", "लेन देन", "ट्रांजैक्शन", "ट्रांजेक्शन", "ट्रांजैक्शंस", "पॉलिसी गतिविधि",
        "లావాదేవీ", "లావాదేవీలు", "ట్రాన్సాక్షన్", "ట్రాన్సాక్షన్స్", "పాలసీ కార్యకలాపాలు",
        "பரிவர்த்தனை", "பரிவர்த்தனைகள்", "ட்ரான்ஸாக்ஷன்", "டிரான்சாக்ஷன்", "பாலிசி செயல்பாடுகள்", "opération", "opérations", "operations", "activité", "activite",
    ),
    # Activity is an ambiguous standalone word. Match these spellings,
    # including observed STT errors, only in conjunction with a policy term.
    "policy_activity": (
        "activity", "activities", "extentivity", "exten tivity", "actvity", "activty",
        "एक्टिविटी", "ऐक्टिविटी", "एक्टिविटीज", "एक्टिविटीज़", "एक्टिविटीज़", "एक्सटेंटिविटी", "एक्सटेंटीविटी", "एक्सटिविटी", "एक्टिविटीस", "गतिविधि", "गतिविधियाँ",
        "యాక్టివిటీ", "యాక్టివిటీస్", "ఎక్టివిటీ", "యాక్టివిటి", "కార్యకలాపం", "కార్యకలాపాలు",
        "ஆக்டிவிட்டி", "ஆக்டிவிட்டீஸ்", "ஆக்டிவிட்டிஸ்", "செயல்பாடு", "செயல்பாடுகள்",
        "activité", "activités", "activite", "activites", "mouvements",
    ),
    "renewal": (
        "renew", "renewal", "expiry", "expiration", "expire", "expires", "valid till", "valid until", "end date", "नवीनीकरण", "रिन्यू", "रिन्यूअल", "एक्सपायरी", "एक्सपायर", "समाप्त", "खत्म", "वैधता",
        "పునరుద్ధరణ", "రెన్యువల్", "రిన్యూ", "ఎక్స్పైరీ", "ఎక్స్‌పైరీ", "ముగుస్తుంది", "గడువు", "முடிவடையும்", "புதுப்பித்தல்", "ரினியூவல்", "எக்ஸ்பைரி", "காலாவதி", "காலாவதியாகும்", "renouvellement", "expire", "expiration", "fin du contrat", "validité", "validite", "échéance", "echeance",
    ),
    "profile": (
        "profile", "email", "phone", "mobile number", "customer details", "प्रोफाइल", "प्रोफ़ाइल", "ईमेल", "मोबाइल नंबर", "फोन नंबर", "प्रोफाइल डिटेल्स",
        "ప్రొఫైల్", "ప్రొఫైలు", "ఇమెయిల్", "ఫోన్", "మొబైల్ నంబర్", "సுயவிவரம்", "புரொஃபைல்", "ப்ரொஃபைல்", "மின்னஞ்சல்", "தொலைபேசி எண்", "மொபைல் எண்", "profil", "courriel", "adresse e-mail", "téléphone", "telephone",
    ),
    "personal": (
        "my", "mine", "मेरे", "मेरा", "मेरी", "mera", "meri", "mere", "अपनी", "अपना", "నా", "నాకు", "నా యొక్క", "என்", "எனது", "என்னுடைய", "எனக்கு", "என்னிடம்", "mon", "ma", "mes", "moi", "ai-je",
    ),
    "inquiry": (
        "what", "which", "how much", "when", "show", "list", "tell me", "कितना", "कितनी", "कब", "क्या", "कौन", "बताओ", "दिखाओ", "kitna", "kitni", "kya hai", "batao",
        "ఏంటి", "ఏమిటి", "ఏది", "ఏ", "ఎంత", "ఎప్పుడు", "ఎవరు", "చెప్పు", "చెప్పండి", "చూపించు", "చూపించండి", "என்ன", "எவ்வளவு", "எப்போது", "யார்", "எது", "எந்த", "சொல்லுங்கள்", "காட்டு", "quel", "quelle", "quels", "quelles", "combien", "quand", "qui", "montrez", "afficher",
    ),
    "claim_action": ("file", "submit", "make a claim", "how to", "दर्ज करें", "कैसे करें", "कैसे करूं", "ఎలా చేయాలి", "ఎలా దాఖలు", "எப்படி பதிவு", "comment déclarer", "comment faire"),
}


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
_CLAIM_TERMS = tuple(map(_bounded_phrase, (
    "claim", "claims", "क्लेम", "दावा", "दावे", "दावों", "क्लेम्स", "daava", "క్లెయిమ్", "క్లెయిం", "క్లైమ్", "క్లైం", "క్లెయమ్", "క్లెయిమ్లు",
    "கிளைம்", "கிளெய்ம்", "கிளேம்", "கிளைம்கள்", "கிளெய்ம்கள்", "கோரிக்கை", "கோரிக்கைகள்", "கோரிக்கையின்", "காப்பீட்டுக் கோரிக்கை",
    "réclamation", "reclamation", "réclamations", "reclamations", "sinistre", "sinistres", "demande d’indemnisation",
)))
_CLAIM_RECENCY_OR_STATUS = tuple(map(_bounded_phrase, (
    "latest", "recent", "last", "newest", "status", "लेटेस्ट", "नवीनतम", "हालिया", "ताज़ा", "ताजा", "पिछला", "आखिरी", "स्थिति", "स्टेटस",
    "లేటెస్ట్", "లేటెస్టు", "తాజా", "ఇటీవలి", "చివరి", "స్థితి", "స్టేటస్",
    "லேட்டஸ்ட்", "சமீபத்திய", "கடைசி", "நிலை", "ஸ்டேட்டஸ்",
    "dernière", "derniere", "dernier", "récent", "récente", "recent", "recente", "statut", "état", "etat",
)))
_POLICY_SUMMARY_FALLBACKS = tuple(map(_bounded_phrase, (
    "show me my policy", "show my policy", "what is my policy", "what is my insurance policy",
)))
_FRENCH_MARKERS = tuple(map(_bounded_phrase, (
    "réclamation", "couverture", "paiement", "mes", "mon", "ma", "dois-je",
    "contrat d’assurance", "contrats d’assurance", "cotisation", "sinistre", "derniere reclamation",
)))
_COMPONENT_PHRASES = {name: tuple(map(_bounded_phrase, terms)) for name, terms in _COMPONENT_TERMS.items()}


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


def _component_intent(normalized: str, language: str, best_intent: str) -> str:
    matches = {name for name, phrases in _COMPONENT_PHRASES.items()
               if any(phrase in normalized for phrase in phrases)}
    claim = any(term in normalized for term in _CLAIM_TERMS)
    claim_status = any(cue in normalized for cue in _CLAIM_RECENCY_OR_STATUS)
    premium = "premium" in matches or ("french_premium" in matches and (
        language == "fr" or any(marker in normalized for marker in _FRENCH_MARKERS)
    ))
    personal = "personal" in matches
    inquiry = "inquiry" in matches
    history = "history" in matches
    policy = "policy" in matches

    # Contextual cues can refine a broad phrase match. History and personal
    # information requests retain explicit matches when another topic is mentioned.
    if best_intent in {"unknown", "policy_summary", "premium_paid", "payment_history"} and (premium or "payment" in matches):
        if history:
            return "payment_history"
        if "due" in matches and "paid" not in matches:
            return "premium_due"
        if premium and "paid" in matches and "due" not in matches:
            return "premium_paid"
        if premium and personal and inquiry and best_intent in {"unknown", "policy_summary"}:
            return "premium_due"
    if claim and best_intent in {"unknown", "policy_summary", "claim_history"}:
        if history:
            return "claim_history"
        if claim_status or (best_intent != "claim_history" and personal and inquiry and "claim_action" not in matches):
            return "latest_claim"
    if best_intent in {"unknown", "policy_summary"}:
        if "beneficiary" in matches and (personal or inquiry or policy):
            return "beneficiaries"
        if ("transaction" in matches and (personal or inquiry or policy)) or (policy and "policy_activity" in matches):
            return "transactions"
        if "renewal" in matches and policy:
            return "renewal"
        if "coverage" in matches and (personal or policy):
            return "coverage"
        if "profile" in matches and personal:
            return "customer_profile"
        if policy and "details" in matches and (personal or inquiry):
            return "policy_details"
        if "payment" in matches and personal and inquiry:
            return "payment_history"
        if policy and personal and inquiry:
            return "policy_summary"
    return best_intent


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
    best_intent = _component_intent(normalized, language, best_intent)
    if best_intent == "unknown" and any(phrase in normalized for phrase in _POLICY_SUMMARY_FALLBACKS):
        return "policy_summary"
    return best_intent
