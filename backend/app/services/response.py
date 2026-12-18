from typing import Any

from app.services.llm import generate_grounded_response
from app.services.multiligual_response import msg


LANG_LABELS = {
    "en": {
        "policies": "Your policies", "policy": "Policy", "claims": "Claims",
        "claim": "Claim", "payments": "Premium payments", "payment": "Payment",
        "coverage": "Coverage", "beneficiaries": "Beneficiaries", "transactions": "Policy activity",
        "profile": "Your profile", "renewal": "Renewal", "no_policy": "No policies were found.",
        "no_claim": "No claims were found for your policies.", "no_payment": "No premium payment records were found.",
        "no_coverage": "No coverage information was found.", "no_beneficiary": "No beneficiary information was found.",
        "no_transactions": "No recent policy transactions were found.", "no_profile": "Your profile information was not found.",
        "based": "Based on your authenticated insurance records:", "active": "Active",
    },
    "hi": {
        "policies": "आपकी पॉलिसियां", "policy": "पॉलिसी", "claims": "क्लेम", "claim": "क्लेम",
        "payments": "प्रीमियम भुगतान", "payment": "भुगतान", "coverage": "कवरेज", "beneficiaries": "लाभार्थी",
        "transactions": "पॉलिसी गतिविधि", "profile": "आपकी प्रोफ़ाइल", "renewal": "नवीनीकरण",
        "no_policy": "कोई पॉलिसी नहीं मिली।", "no_claim": "आपकी पॉलिसियों के लिए कोई क्लेम नहीं मिला।",
        "no_payment": "कोई प्रीमियम भुगतान रिकॉर्ड नहीं मिला।", "no_coverage": "कोई कवरेज जानकारी नहीं मिली।",
        "no_beneficiary": "कोई लाभार्थी जानकारी नहीं मिली।", "no_transactions": "हाल की कोई पॉलिसी गतिविधि नहीं मिली।",
        "no_profile": "आपकी प्रोफ़ाइल जानकारी नहीं मिली।", "based": "आपके प्रमाणित बीमा रिकॉर्ड के आधार पर:", "active": "सक्रिय",
    },
    "te": {
        "policies": "మీ పాలసీలు", "policy": "పాలసీ", "claims": "క్లెయిమ్‌లు", "claim": "క్లెయిమ్",
        "payments": "ప్రీమియం చెల్లింపులు", "payment": "చెల్లింపు", "coverage": "కవరేజ్", "beneficiaries": "లబ్ధిదారులు",
        "transactions": "పాలసీ కార్యకలాపాలు", "profile": "మీ ప్రొఫైల్", "renewal": "పునరుద్ధరణ",
        "no_policy": "పాలసీలు ఏవీ కనుగొనబడలేదు.", "no_claim": "మీ పాలసీలకు క్లెయిమ్‌లు ఏవీ కనుగొనబడలేదు.",
        "no_payment": "ప్రీమియం చెల్లింపు రికార్డులు ఏవీ కనుగొనబడలేదు.", "no_coverage": "కవరేజ్ సమాచారం ఏదీ కనుగొనబడలేదు.",
        "no_beneficiary": "లబ్ధిదారుల సమాచారం ఏదీ కనుగొనబడలేదు.", "no_transactions": "ఇటీవలి పాలసీ కార్యకలాపాలు ఏవీ కనుగొనబడలేదు.",
        "no_profile": "మీ ప్రొఫైల్ సమాచారం కనుగొనబడలేదు.", "based": "మీ ధృవీకరించబడిన బీమా రికార్డుల ఆధారంగా:", "active": "యాక్టివ్",
    },
    "ta": {
        "policies": "உங்கள் பாலிசிகள்", "policy": "பாலிசி", "claims": "கோரிக்கைகள்", "claim": "கோரிக்கை",
        "payments": "பிரீமியம் கட்டணங்கள்", "payment": "கட்டணம்", "coverage": "கவரேஜ்", "beneficiaries": "பயனாளிகள்",
        "transactions": "பாலிசி செயல்பாடுகள்", "profile": "உங்கள் சுயவிவரம்", "renewal": "புதுப்பித்தல்",
        "no_policy": "பாலிசிகள் எதுவும் கிடைக்கவில்லை.", "no_claim": "உங்கள் பாலிசிகளுக்கான கோரிக்கைகள் எதுவும் கிடைக்கவில்லை.",
        "no_payment": "பிரீமியம் கட்டணப் பதிவுகள் எதுவும் கிடைக்கவில்லை.", "no_coverage": "கவரேஜ் தகவல் எதுவும் கிடைக்கவில்லை.",
        "no_beneficiary": "பயனாளி தகவல் எதுவும் கிடைக்கவில்லை.", "no_transactions": "சமீபத்திய பாலிசி செயல்பாடுகள் எதுவும் கிடைக்கவில்லை.",
        "no_profile": "உங்கள் சுயவிவரத் தகவல் கிடைக்கவில்லை.", "based": "உங்கள் அங்கீகரிக்கப்பட்ட காப்பீட்டு பதிவுகளின் அடிப்படையில்:", "active": "செயலில்",
    },
    "fr": {
        "policies": "Vos polices", "policy": "Police", "claims": "Réclamations", "claim": "Réclamation",
        "payments": "Paiements de prime", "payment": "Paiement", "coverage": "Couverture", "beneficiaries": "Bénéficiaires",
        "transactions": "Activité de la police", "profile": "Votre profil", "renewal": "Renouvellement",
        "no_policy": "Aucune police n'a été trouvée.", "no_claim": "Aucune réclamation n'a été trouvée pour vos polices.",
        "no_payment": "Aucun paiement de prime n'a été trouvé.", "no_coverage": "Aucune information de couverture n'a été trouvée.",
        "no_beneficiary": "Aucune information sur les bénéficiaires n'a été trouvée.", "no_transactions": "Aucune activité récente de police n'a été trouvée.",
        "no_profile": "Les informations de votre profil sont introuvables.", "based": "Selon vos dossiers d'assurance authentifiés :", "active": "Active",
    },
}


def L(language: str):
    return LANG_LABELS.get(language, LANG_LABELS["en"])


def _money(value) -> str:
    return f"₹{float(value or 0):,.0f}"


def _structured(intent: str, data: Any, language: str) -> dict:
    labels = L(language)
    base = {"intent": intent, "language": language, "title": labels.get(intent, labels["policy"]), "kind": "text", "items": []}

    if intent in {"policy_summary", "policy_details"}:
        if not data:
            return {**base, "kind": "empty", "title": labels["policies"], "message": labels["no_policy"]}
        base.update({
            "kind": "policy_list", "title": labels["policies"],
            "items": [{
                "policy_number": p["policy_number"], "policy_type": p["policy_type"], "plan_name": p["plan_name"],
                "status": p["status"], "premium": _money(p["premium_amount"]), "frequency": p["premium_frequency"],
                "sum_insured": _money(p["sum_insured"]), "start_date": p["start_date"], "end_date": p["end_date"],
            } for p in data]
        })
        return base

    if intent in {"latest_claim", "claim_history"}:
        claims = [data] if isinstance(data, dict) else (data or [])
        if not claims:
            return {**base, "kind": "empty", "title": labels["claims"], "message": labels["no_claim"]}
        base.update({
            "kind": "claim_list", "title": labels["claims"],
            "items": [{
                "claim_number": c["claim_number"], "claim_type": c["claim_type"], "policy_number": c["policy_number"],
                "status": c["status"], "incident_date": c["incident_date"], "filed_date": c["filed_date"],
                "amount_claimed": _money(c["amount_claimed"]),
                "amount_approved": _money(c["amount_approved"]) if c.get("amount_approved") is not None else "Pending",
                "hospital_name": c.get("hospital_name") or "—", "settlement_date": c.get("settlement_date") or "—",
            } for c in claims]
        })
        return base

    if intent == "premium_paid":
        amount = float((data or {}).get("total_paid", 0))
        metric_labels = {"en": "Total paid", "hi": "कुल भुगतान", "te": "మొత్తం చెల్లింపు", "ta": "மொத்த கட்டணம்", "fr": "Total payé"}
        return {**base, "kind": "metric", "title": labels["payments"], "metric": _money(amount), "label": metric_labels.get(language, "Total paid")}

    if intent in {"premium_due", "payment_history"}:
        if not data:
            return {**base, "kind": "empty", "title": labels["payments"], "message": labels["no_payment"]}
        base.update({
            "kind": "payment_list", "title": labels["payments"],
            "items": [{
                "policy_number": p["policy_number"], "reference": p["payment_reference"], "due_date": p["due_date"],
                "paid_date": p.get("paid_date") or "—", "amount": _money(p["amount"]), "status": p["status"],
                "method": p.get("method") or "—",
            } for p in data]
        })
        return base

    if intent == "coverage":
        if not data:
            return {**base, "kind": "empty", "title": labels["coverage"], "message": labels["no_coverage"]}
        base.update({
            "kind": "coverage_list", "title": labels["coverage"],
            "items": [{
                "policy_number": c["policy_number"], "name": c["coverage_name"], "limit": _money(c["coverage_limit"]),
                "deductible": _money(c["deductible"]), "status": c["status"],
            } for c in data]
        })
        return base

    if intent == "beneficiaries":
        if not data:
            return {**base, "kind": "empty", "title": labels["beneficiaries"], "message": labels["no_beneficiary"]}
        base.update({
            "kind": "beneficiary_list", "title": labels["beneficiaries"],
            "items": [{"name": b["name"], "relationship": b["relationship"], "allocation": f'{b["allocation_percentage"]:.0f}%', "policy_number": b["policy_number"]} for b in data]
        })
        return base

    if intent == "transactions":
        if not data:
            return {**base, "kind": "empty", "title": labels["transactions"], "message": labels["no_transactions"]}
        base.update({
            "kind": "transaction_list", "title": labels["transactions"],
            "items": [{"date": t["transaction_date"], "type": t["transaction_type"], "reference": t["transaction_reference"], "amount": _money(t["amount"]), "description": t["description"], "policy_number": t["policy_number"]} for t in data[:12]]
        })
        return base

    if intent == "renewal":
        if not data:
            return {**base, "kind": "empty", "title": labels["renewal"], "message": labels["no_policy"]}
        base.update({"kind": "renewal_list", "title": labels["renewal"], "items": data})
        return base

    if intent == "customer_profile":
        if not data:
            return {**base, "kind": "empty", "title": labels["profile"], "message": labels["no_profile"]}
        return {**base, "kind": "profile", "title": labels["profile"], "items": [
            {"label": "Name", "value": data["full_name"]}, {"label": "Email", "value": data["email"]},
            {"label": "Phone", "value": data["phone"]}, {"label": "Location", "value": f'{data["city"]}, {data["state"]}'},
        ]}

    return {**base, "kind": "help", "title": "InsureAI", "message": msg(language, "unknown")}


def _fallback(intent: str, data: Any, language: str) -> str:
    if intent == "unknown":
        return msg(language, "unknown")
    if intent in {"policy_summary", "policy_details"}:
        if not data:
            return L(language)["no_policy"]
        if len(data) == 1:
            p = data[0]
            templates = {
                "en": f'Your policy {p["policy_number"]} is {p["status"]}. It is the {p["plan_name"]} {p["policy_type"]} plan with a sum insured of {_money(p["sum_insured"])} and a {p["premium_frequency"].lower()} premium of {_money(p["premium_amount"])}.',
                "hi": f'आपकी पॉलिसी {p["policy_number"]} की स्थिति {p["status"]} है। यह {p["plan_name"]} {p["policy_type"]} योजना है, जिसकी बीमा राशि {_money(p["sum_insured"])} और {p["premium_frequency"].lower()} प्रीमियम {_money(p["premium_amount"])} है।',
                "te": f'మీ పాలసీ {p["policy_number"]} స్థితి {p["status"]}. ఇది {p["plan_name"]} {p["policy_type"]} ప్లాన్. బీమా మొత్తం {_money(p["sum_insured"])} మరియు {p["premium_frequency"]} ప్రీమియం {_money(p["premium_amount"])}.',
                "ta": f'உங்கள் பாலிசி {p["policy_number"]} நிலை {p["status"]}. இது {p["plan_name"]} {p["policy_type"]} திட்டம். காப்பீட்டு தொகை {_money(p["sum_insured"])} மற்றும் {p["premium_frequency"]} பிரீமியம் {_money(p["premium_amount"])}.',
                "fr": f'Votre police {p["policy_number"]} est {p["status"]}. Il s’agit du plan {p["plan_name"]} ({p["policy_type"]}), avec un capital assuré de {_money(p["sum_insured"])} et une prime {p["premium_frequency"].lower()} de {_money(p["premium_amount"])}.',
            }
            return templates[language]
        templates = {
            "en": f'You have {len(data)} policies: ' + "; ".join(f'{p["policy_number"]} ({p["status"]})' for p in data) + ".",
            "hi": f'आपके पास {len(data)} पॉलिसियां हैं: ' + "; ".join(f'{p["policy_number"]} ({p["status"]})' for p in data) + "।",
            "te": f'మీ వద్ద {len(data)} పాలసీలు ఉన్నాయి: ' + "; ".join(f'{p["policy_number"]} ({p["status"]})' for p in data) + ".",
            "ta": f'உங்களிடம் {len(data)} பாலிசிகள் உள்ளன: ' + "; ".join(f'{p["policy_number"]} ({p["status"]})' for p in data) + ".",
            "fr": f'Vous avez {len(data)} polices : ' + "; ".join(f'{p["policy_number"]} ({p["status"]})' for p in data) + ".",
        }
        return templates[language]

    if intent == "latest_claim":
        if not data: return L(language)["no_claim"]
        amount = _money(data["amount_claimed"])
        approved = _money(data["amount_approved"]) if data.get("amount_approved") is not None else None
        templates = {
            "en": f'Your latest claim {data["claim_number"]} is currently {data["status"]}. The claimed amount is {amount}' + (f' and the approved amount is {approved}.' if approved else ' and approval is still pending.'),
            "hi": f'आपका नवीनतम क्लेम {data["claim_number"]} वर्तमान में {data["status"]} है। क्लेम राशि {amount}' + (f' है और स्वीकृत राशि {approved} है।' if approved else ' है और स्वीकृति अभी लंबित है।'),
            "te": f'మీ తాజా క్లెయిమ్ {data["claim_number"]} ప్రస్తుతం {data["status"]}లో ఉంది. క్లెయిమ్ మొత్తం {amount}' + (f' మరియు ఆమోదించిన మొత్తం {approved}.' if approved else ' మరియు ఆమోదం ఇంకా పెండింగ్‌లో ఉంది.'),
            "ta": f'உங்கள் சமீபத்திய கோரிக்கை {data["claim_number"]} தற்போது {data["status"]}. கோரிக்கை தொகை {amount}' + (f' மற்றும் அங்கீகரிக்கப்பட்ட தொகை {approved}.' if approved else ' மற்றும் அங்கீகாரம் இன்னும் நிலுவையில் உள்ளது.'),
            "fr": f'Votre dernière réclamation {data["claim_number"]} est actuellement {data["status"]}. Le montant réclamé est de {amount}' + (f' et le montant approuvé est de {approved}.' if approved else ' et l’approbation est encore en attente.'),
        }
        return templates[language]

    if intent == "claim_history":
        if not data: return L(language)["no_claim"]
        templates = {
            "en": f'I found {len(data)} claims. Your most recent is {data[0]["claim_number"]}, currently {data[0]["status"]}.',
            "hi": f'मुझे {len(data)} क्लेम मिले। आपका नवीनतम क्लेम {data[0]["claim_number"]} है और इसकी स्थिति {data[0]["status"]} है।',
            "te": f'నాకు {len(data)} క్లెయిమ్‌లు కనుగొనబడ్డాయి. మీ తాజా క్లెయిమ్ {data[0]["claim_number"]}, ప్రస్తుతం {data[0]["status"]}.',
            "ta": f'{len(data)} கோரிக்கைகள் கிடைத்துள்ளன. உங்கள் சமீபத்திய கோரிக்கை {data[0]["claim_number"]}; அதன் நிலை {data[0]["status"]}.',
            "fr": f'J’ai trouvé {len(data)} réclamations. La plus récente est {data[0]["claim_number"]}, actuellement {data[0]["status"]}.',
        }
        return templates[language]

    if intent == "premium_paid":
        amount = _money((data or {}).get("total_paid", 0))
        return {
            "en": f'You have paid {amount} in premiums.',
            "hi": f'आपने कुल {amount} प्रीमियम का भुगतान किया है।',
            "te": f'మీరు మొత్తం {amount} ప్రీమియం చెల్లించారు.',
            "ta": f'நீங்கள் மொத்தம் {amount} பிரீமியம் செலுத்தியுள்ளீர்கள்.',
            "fr": f'Vous avez payé un total de {amount} de primes.',
        }[language]

    if intent == "premium_due":
        if not data: return L(language)["no_payment"]
        p = data[0]
        return {
            "en": f'Your next recorded premium payment is {_money(p["amount"])} for {p["policy_number"]}, due on {p["due_date"]}.',
            "hi": f'आपका अगला दर्ज प्रीमियम भुगतान {p["policy_number"]} के लिए {_money(p["amount"])} है, जिसकी देय तारीख {p["due_date"]} है।',
            "te": f'మీ తదుపరి నమోదైన ప్రీమియం చెల్లింపు {p["policy_number"]} కోసం {_money(p["amount"])}. గడువు తేదీ {p["due_date"]}.',
            "ta": f'உங்கள் அடுத்த பதிவு செய்யப்பட்ட பிரீமியம் கட்டணம் {p["policy_number"]}க்கு {_money(p["amount"])}. காலக்கெடு {p["due_date"]}.',
            "fr": f'Votre prochain paiement de prime enregistré est de {_money(p["amount"])} pour la police {p["policy_number"]}, à payer le {p["due_date"]}.',
        }[language]

    if intent == "payment_history":
        if not data: return L(language)["no_payment"]
        paid = sum(1 for p in data if p["status"] == "Paid")
        return {
            "en": f'I found {len(data)} premium payment records, including {paid} paid payment(s).',
            "hi": f'मुझे {len(data)} प्रीमियम भुगतान रिकॉर्ड मिले, जिनमें {paid} भुगतान किए जा चुके हैं।',
            "te": f'నాకు {len(data)} ప్రీమియం చెల్లింపు రికార్డులు కనుగొనబడ్డాయి. వాటిలో {paid} చెల్లింపులు పూర్తయ్యాయి.',
            "ta": f'{len(data)} பிரீமியம் கட்டணப் பதிவுகள் கிடைத்துள்ளன; அவற்றில் {paid} கட்டணங்கள் செலுத்தப்பட்டுள்ளன.',
            "fr": f'J’ai trouvé {len(data)} paiements de prime, dont {paid} ont été payés.',
        }[language]

    if intent == "coverage":
        if not data: return L(language)["no_coverage"]
        highest = _money(max(c["coverage_limit"] for c in data))
        return {
            "en": f'Your records show {len(data)} coverage items. The highest listed coverage limit is {highest}.',
            "hi": f'आपके रिकॉर्ड में {len(data)} कवरेज आइटम हैं। सबसे अधिक दर्ज कवरेज सीमा {highest} है।',
            "te": f'మీ రికార్డుల్లో {len(data)} కవరేజ్ అంశాలు ఉన్నాయి. అత్యధికంగా నమోదైన కవరేజ్ పరిమితి {highest}.',
            "ta": f'உங்கள் பதிவுகளில் {len(data)} கவரேஜ் உருப்படிகள் உள்ளன. அதிகபட்சமாக குறிப்பிடப்பட்ட கவரேஜ் வரம்பு {highest}.',
            "fr": f'Vos dossiers indiquent {len(data)} éléments de couverture. La limite de couverture la plus élevée indiquée est de {highest}.',
        }[language]

    if intent == "beneficiaries":
        if not data: return L(language)["no_beneficiary"]
        b = data[0]
        return {
            "en": f'You have {len(data)} beneficiary record(s). The listed beneficiary is {b["name"]} ({b["relationship"]}) with an allocation of {b["allocation_percentage"]:.0f}%.' if len(data) == 1 else f'You have {len(data)} beneficiary records across your policies.',
            "hi": f'आपके पास {len(data)} लाभार्थी रिकॉर्ड हैं। सूचीबद्ध लाभार्थी {b["name"]} ({b["relationship"]}) हैं और उनका आवंटन {b["allocation_percentage"]:.0f}% है।' if len(data) == 1 else f'आपकी पॉलिसियों में {len(data)} लाभार्थी रिकॉर्ड हैं।',
            "te": f'మీ వద్ద {len(data)} లబ్ధిదారు రికార్డులు ఉన్నాయి. నమోదైన లబ్ధిదారు {b["name"]} ({b["relationship"]}), కేటాయింపు {b["allocation_percentage"]:.0f}%. ' if len(data) == 1 else f'మీ పాలసీలలో {len(data)} లబ్ధిదారు రికార్డులు ఉన్నాయి.',
            "ta": f'உங்களிடம் {len(data)} பயனாளி பதிவுகள் உள்ளன. பட்டியலிடப்பட்ட பயனாளி {b["name"]} ({b["relationship"]}); ஒதுக்கீடு {b["allocation_percentage"]:.0f}%. ' if len(data) == 1 else f'உங்கள் பாலிசிகளில் {len(data)} பயனாளி பதிவுகள் உள்ளன.',
            "fr": f'Vous avez {len(data)} bénéficiaire(s). Le bénéficiaire indiqué est {b["name"]} ({b["relationship"]}) avec une allocation de {b["allocation_percentage"]:.0f} %.' if len(data) == 1 else f'Vous avez {len(data)} bénéficiaires enregistrés sur vos polices.',
        }[language]

    if intent == "transactions":
        if not data: return L(language)["no_transactions"]
        t = data[0]
        return {
            "en": f'I found {len(data)} recent policy transactions. The latest was {t["transaction_type"]} on {t["transaction_date"]}.',
            "hi": f'मुझे {len(data)} हाल की पॉलिसी गतिविधियां मिलीं। सबसे हाल की गतिविधि {t["transaction_type"]} थी, दिनांक {t["transaction_date"]}।',
            "te": f'నాకు {len(data)} ఇటీవలి పాలసీ కార్యకలాపాలు కనుగొనబడ్డాయి. తాజా కార్యకలాపం {t["transaction_type"]}, తేదీ {t["transaction_date"]}.',
            "ta": f'{len(data)} சமீபத்திய பாலிசி செயல்பாடுகள் கிடைத்துள்ளன. சமீபத்தியது {t["transaction_type"]}, தேதி {t["transaction_date"]}.',
            "fr": f'J’ai trouvé {len(data)} transactions récentes. La plus récente était {t["transaction_type"]} le {t["transaction_date"]}.',
        }[language]

    if intent == "renewal":
        if not data: return L(language)["no_policy"]
        p = data[0]
        return {
            "en": f'Your next policy expiry in the records is {p["policy_number"]} on {p["end_date"]}.',
            "hi": f'रिकॉर्ड में आपकी अगली पॉलिसी समाप्ति {p["policy_number"]} की {p["end_date"]} को है।',
            "te": f'రికార్డుల్లో మీ తదుపరి పాలసీ గడువు {p["policy_number"]}కు {p["end_date"]}న ఉంది.',
            "ta": f'பதிவுகளின்படி உங்கள் அடுத்த பாலிசி காலாவதி {p["policy_number"]}க்கு {p["end_date"]} அன்று உள்ளது.',
            "fr": f'La prochaine échéance de police indiquée dans vos dossiers est {p["policy_number"]}, le {p["end_date"]}.',
        }[language]

    if intent == "customer_profile":
        if not data: return L(language)["no_profile"]
        return {
            "en": f'Your registered email is {data["email"]} and your phone number is {data["phone"]}.',
            "hi": f'आपके खाते में पंजीकृत ईमेल {data["email"]} और फोन नंबर {data["phone"]} है।',
            "te": f'మీ ఖాతాలో నమోదైన ఇమెయిల్ {data["email"]} మరియు ఫోన్ నంబర్ {data["phone"]}.',
            "ta": f'உங்கள் கணக்கில் பதிவு செய்யப்பட்ட மின்னஞ்சல் {data["email"]}; தொலைபேசி எண் {data["phone"]}.',
            "fr": f'Votre adresse e-mail enregistrée est {data["email"]} et votre numéro de téléphone est {data["phone"]}.',
        }[language]

    return msg(language, "unknown")


def _is_plausibly_in_language(text: str, language: str) -> bool:
    if not text or text.lstrip().startswith(("{", "[")):
        return False
    if language == "hi":
        return any("\u0900" <= ch <= "\u097F" for ch in text)
    if language == "te":
        return any("\u0C00" <= ch <= "\u0C7F" for ch in text)
    if language == "ta":
        return any("\u0B80" <= ch <= "\u0BFF" for ch in text)
    if language == "fr":
        markers = [" votre ", " vos ", " la ", " le ", " les ", " une ", " des ", " est ", " selon ", " réclamation "]
        lower = f" {text.lower()} "
        return any(marker in lower for marker in markers) or any(ch in text for ch in "àâçéèêëîïôùûüÿœ")
    return True

def generate_response(question: str, intent: str, data: Any, language: str) -> dict:
    structured = _structured(intent, data, language)
    generated = generate_grounded_response(question, intent, structured, language)
    answer = generated if _is_plausibly_in_language(generated, language) else _fallback(intent, data, language)
    return {"answer": answer, "structured": structured}
