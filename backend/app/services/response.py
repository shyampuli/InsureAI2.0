import re
import unicodedata
from decimal import Decimal
from typing import Any

from app.services.llm import generate_grounded_response
from app.services.multiligual_response import localize_date, localize_term, msg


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
    # Retain any recorded fractional amount while keeping the existing integer format.
    amount = Decimal(str(value or 0))
    formatted = format(amount, ",f")
    if "." in formatted:
        formatted = formatted.rstrip("0").rstrip(".")
    return "₹" + formatted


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
            status = localize_term(p["status"], language)
            policy_type = localize_term(p["policy_type"], language)
            frequency = localize_term(p["premium_frequency"], language)
            templates = {
                "en": f'Your policy {p["policy_number"]} is {p["status"]}. It is the {p["plan_name"]} {p["policy_type"]} plan with a sum insured of {_money(p["sum_insured"])} and a {p["premium_frequency"].lower()} premium of {_money(p["premium_amount"])}.',
                "hi": f'आपकी {policy_type} पॉलिसी ({p["policy_number"]}) {status} है। {p["plan_name"]} योजना की बीमित राशि {_money(p["sum_insured"])} और {frequency} प्रीमियम {_money(p["premium_amount"])} है।',
                "te": f'మీ {policy_type} పాలసీ ({p["policy_number"]}) {status}. {p["plan_name"]} పథకంలో బీమా మొత్తం {_money(p["sum_insured"])}; {frequency} ప్రీమియం {_money(p["premium_amount"])}.',
                "ta": f'உங்கள் {policy_type} பாலிசி ({p["policy_number"]}) {status}. {p["plan_name"]} திட்டத்தின் காப்பீட்டுத் தொகை {_money(p["sum_insured"])}; {frequency} பிரீமியம் {_money(p["premium_amount"])}.',
                "fr": f'Votre police {p["policy_number"]} est {status}. Le contrat {p["plan_name"]} ({policy_type}) prévoit un capital assuré de {_money(p["sum_insured"])} et une prime {frequency} de {_money(p["premium_amount"])}.',
            }
            return templates[language]
        policies = "; ".join(
            f'{localize_term(p["policy_type"], language)} ({p["policy_number"]}, {localize_term(p["status"], language)})'
            for p in data
        )
        templates = {
            "en": f'You have {len(data)} policies: {policies}.',
            "hi": f'आपके पास {len(data)} पॉलिसियाँ हैं: {policies}।',
            "te": f'మీకు {len(data)} పాలసీలు ఉన్నాయి: {policies}.',
            "ta": f'உங்களிடம் {len(data)} பாலிசிகள் உள்ளன: {policies}.',
            "fr": f'Vous avez {len(data)} contrats : {policies}.',
        }
        return templates[language]

    if intent == "latest_claim":
        if not data: return L(language)["no_claim"]
        amount = _money(data["amount_claimed"])
        approved = _money(data["amount_approved"]) if data.get("amount_approved") is not None else None
        status = localize_term(data["status"], language)
        templates = {
            "en": f'Your latest claim ({data["claim_number"]}) is currently {status.lower()}. You claimed {amount}' + (f' and the approved amount is {approved}.' if approved else '; no approved amount has been recorded.'),
            "hi": f'आपका नवीनतम दावा ({data["claim_number"]}) {status} है। दावे की राशि {amount} है' + (f' और स्वीकृत राशि {approved} है।' if approved else ', अभी स्वीकृत राशि दर्ज नहीं है।'),
            "te": f'మీ తాజా క్లెయిమ్ ({data["claim_number"]}) ప్రస్తుతం {status}. మీరు కోరిన మొత్తం {amount}' + (f'; ఆమోదించిన మొత్తం {approved}.' if approved else '; ఆమోదించిన మొత్తం ఇంకా నమోదు కాలేదు.'),
            "ta": f'உங்கள் சமீபத்திய காப்பீட்டுக் கோரிக்கை ({data["claim_number"]}) {status}. நீங்கள் கோரிய தொகை {amount}' + (f'; ஒப்புதல் அளிக்கப்பட்ட தொகை {approved}.' if approved else '; ஒப்புதல் அளிக்கப்பட்ட தொகை இன்னும் பதிவு செய்யப்படவில்லை.'),
            "fr": f'Votre dernière déclaration de sinistre ({data["claim_number"]}) est {status}. Le montant réclamé est de {amount}' + (f' et le montant approuvé est de {approved}.' if approved else ' et aucun montant approuvé n’est renseigné.'),
        }
        return templates[language]

    if intent == "claim_history":
        if not data: return L(language)["no_claim"]
        status = localize_term(data[0]["status"], language)
        templates = {
            "en": f'I found {len(data)} claims. Your most recent is {data[0]["claim_number"]}, currently {data[0]["status"]}.',
            "hi": f'आपके {len(data)} दावे दर्ज हैं। सबसे नया दावा ({data[0]["claim_number"]}) {status} है।',
            "te": f'మీ పేరుతో {len(data)} క్లెయిమ్‌లు నమోదయ్యాయి. తాజా క్లెయిమ్ ({data[0]["claim_number"]}) {status}.',
            "ta": f'உங்கள் பெயரில் {len(data)} கோரிக்கைகள் பதிவாகியுள்ளன. சமீபத்திய கோரிக்கை ({data[0]["claim_number"]}) {status}.',
            "fr": f'Vous avez {len(data)} déclarations de sinistre. La plus récente ({data[0]["claim_number"]}) est {status}.',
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
        due_date = localize_date(p["due_date"], language)
        return {
            "en": f'Your next recorded premium payment is {_money(p["amount"])} for {p["policy_number"]}, due on {due_date}.',
            "hi": f'आपकी पॉलिसी ({p["policy_number"]}) का अगला प्रीमियम {_money(p["amount"])} है, जिसका भुगतान {due_date} तक करना है।',
            "te": f'మీ పాలసీ ({p["policy_number"]})కి తదుపరి ప్రీమియం {_money(p["amount"])} {due_date} నాటికి చెల్లించాలి.',
            "ta": f'உங்கள் பாலிசிக்கு ({p["policy_number"]}) அடுத்த பிரீமியம் {_money(p["amount"])}; அதை {due_date} ஆம் தேதிக்குள் செலுத்த வேண்டும்.',
            "fr": f'La prochaine prime de votre contrat ({p["policy_number"]}) s’élève à {_money(p["amount"])} et doit être réglée au plus tard le {due_date}.',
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
        policies = {}
        for c in data:
            policies.setdefault(c["policy_number"], []).append(
                f'{localize_term(c["coverage_name"], language)} ({_money(c["coverage_limit"])})'
            )
        benefits = "; ".join(f'{number}: {", ".join(items)}' for number, items in policies.items())
        return {
            "en": f'Your recorded benefits and their individual limits are {benefits}.',
            "hi": f'आपकी बीमा सुविधाएँ और उनकी अलग-अलग सीमाएँ इस प्रकार हैं: {benefits}।',
            "te": f'మీ బీమాలో నమోదైన సదుపాయాలు, వాటి గరిష్ఠ పరిమితులు ఇవి: {benefits}.',
            "ta": f'உங்கள் காப்பீட்டில் பதிவாகியுள்ள பாதுகாப்புகளும் அவற்றின் தனித்தனி வரம்புகளும்: {benefits}.',
            "fr": f'Vos garanties enregistrées et leurs plafonds respectifs sont les suivants : {benefits}.',
        }[language]

    if intent == "beneficiaries":
        if not data: return L(language)["no_beneficiary"]
        b = data[0]
        relationship = localize_term(b["relationship"], language)
        names = ", ".join(dict.fromkeys(
            f'{item["name"]} ({localize_term(item["relationship"], language)})' for item in data
        ))
        return {
            "en": f'You have {len(data)} beneficiary record(s). The listed beneficiary is {b["name"]} ({b["relationship"]}) with an allocation of {b["allocation_percentage"]:.0f}%.' if len(data) == 1 else f'Your registered beneficiaries are {names}, across {len(data)} beneficiary records.',
            "hi": f'आपके लाभार्थी {b["name"]} ({relationship}) हैं और उनका हिस्सा {b["allocation_percentage"]:.0f}% है।' if len(data) == 1 else f'आपकी पॉलिसियों में पंजीकृत लाभार्थी {names} हैं। कुल {len(data)} लाभार्थी प्रविष्टियाँ दर्ज हैं।',
            "te": f'మీ లబ్ధిదారు {b["name"]} ({relationship}). వారికి కేటాయించిన వాటా {b["allocation_percentage"]:.0f}%.' if len(data) == 1 else f'మీ పాలసీలలో నమోదైన లబ్ధిదారులు {names}. మొత్తం {len(data)} లబ్ధిదారుల వివరాలు నమోదయ్యాయి.',
            "ta": f'உங்கள் பயனாளி {b["name"]} ({relationship}). அவருக்கு ஒதுக்கப்பட்ட பங்கு {b["allocation_percentage"]:.0f}%.' if len(data) == 1 else f'உங்கள் பாலிசிகளில் பதிவான பயனாளிகள் {names}. மொத்தம் {len(data)} பயனாளிப் பதிவுகள் உள்ளன.',
            "fr": f'Votre bénéficiaire est {b["name"]} ({relationship}), avec une part de {b["allocation_percentage"]:.0f} %.' if len(data) == 1 else f'Vos bénéficiaires enregistrés sont {names}. Vos contrats comportent {len(data)} inscriptions de bénéficiaires.',
        }[language]

    if intent == "transactions":
        if not data: return L(language)["no_transactions"]
        t = data[0]
        transaction_type = localize_term(t["transaction_type"], language)
        transaction_date = localize_date(t["transaction_date"], language)
        return {
            "en": f'Your records show {len(data)} recent policy transactions. The latest was {transaction_type} on {transaction_date}.',
            "hi": f'आपकी पॉलिसियों में {len(data)} हाल की गतिविधियाँ दर्ज हैं। सबसे हाल की प्रविष्टि ({transaction_type}) {transaction_date} की है।',
            "te": f'మీ పాలసీలకు సంబంధించి {len(data)} ఇటీవలి కార్యకలాపాలు నమోదయ్యాయి. తాజా కార్యకలాపం {transaction_type}, తేదీ {transaction_date}.',
            "ta": f'உங்கள் பாலிசிகளில் {len(data)} சமீபத்திய செயல்பாடுகள் பதிவாகியுள்ளன. சமீபத்தியது {transaction_type}, தேதி {transaction_date}.',
            "fr": f'Vos contrats présentent {len(data)} opérations récentes. La dernière ({transaction_type}) date du {transaction_date}.',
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


_SCRIPTS = {"en": "LATIN", "fr": "LATIN", "hi": "DEVANAGARI", "te": "TELUGU", "ta": "TAMIL"}
_AMOUNT_NUMBER = r"\d+(?:[, \u00a0\u202f]\d{2,3}(?!\d))*(?:\.\d+)?"
_CURRENCY_AMOUNT = re.compile(
    rf"₹\s*({_AMOUNT_NUMBER})"
    rf"|({_AMOUNT_NUMBER})\s*(?:₹|rupees?|roupies?|रुपये|रुपए|रु\.|రూపాయలు|రూపాయల|రూ\.|ரூபாய்|ரூ\.)",
    re.IGNORECASE,
)


def _currency_values(text: str) -> set[Decimal]:
    return {Decimal(re.sub(r"[, \u00a0\u202f]", "", left or right))
            for left, right in _CURRENCY_AMOUNT.findall(text)}


def _approved_literals(structured: dict) -> set[str]:
    """Only actual identifiers and proper names may use a different script."""
    fields = {"policy_number", "claim_number", "plan_name", "hospital_name", "reference"}
    if structured.get("intent") == "beneficiaries":
        fields.add("name")
    if structured.get("intent") == "customer_profile":
        fields.add("value")
    return {value for item in structured.get("items", []) for key, value in item.items()
            if key in fields and isinstance(value, str) and value not in ("", "—")}


def _is_plausibly_in_language(text: str, language: str, approved_literals=()) -> bool:
    if not text or text.lstrip().startswith(("{", "[")) or "\ufffd" in text:
        return False
    if re.search(r"```|\*\*|</?think>|(?:^|\n)\s*(?:[-*]\s|\d+\.\s)", text, re.I):
        return False
    if language == "te" and re.search(r"మీరు\s+(?:HLT|LIF)-\d{4}-\d+\s*(?:నించి|నుంచి|నుండి)", text):
        return False
    prose = unicodedata.normalize("NFC", text)
    for literal in sorted(approved_literals, key=len, reverse=True):
        prose = re.sub(r"(?<![A-Za-z])" + re.escape(literal) + r"(?![A-Za-z])", " ", prose)
    if re.search(r"\b[a-z]+_[a-z_]+\b", prose, re.I):
        return False
    if len(re.findall(r"[.!?।]+(?:\s|$)", prose)) > 3:
        return False
    letters = [ch for ch in prose if ch.isalpha() or unicodedata.category(ch).startswith("M")]
    script = _SCRIPTS.get(language, "LATIN")
    if not letters or any(not unicodedata.name(ch, "").startswith(script) for ch in letters):
        return False
    if language == "fr":
        if re.search(r"\b(?:under review|pending|approved|rejected|paid|settled|health insurance|life insurance|hospitalization|emergency treatment|annual|monthly|coverage|claim)\b", prose, re.I):
            return False
        markers = {"votre", "vos", "la", "le", "les", "une", "des", "est", "selon", "réclamation", "vous", "contrat", "prime", "au", "du"}
        return bool(markers.intersection(re.findall(r"[^\W\d_]+", prose.casefold()))) or any(ch in prose for ch in "àâçéèêëîïôùûüÿœ")
    return True


def _has_grounded_answer(answer: str, structured: dict, intent: str, language: str) -> bool:
    if not _is_plausibly_in_language(answer, language, _approved_literals(structured)):
        return False
    amounts = _currency_values(answer)
    if not amounts.issubset(_currency_values(str(structured))):
        return False
    items = structured.get("items", [])
    if intent == "premium_due" and items:
        return any(item["policy_number"] in answer and (item["due_date"] in answer or localize_date(item["due_date"], language).casefold() in answer.casefold())
                   and _currency_values(item["amount"]).issubset(amounts) for item in items)
    if intent == "premium_paid":
        return _currency_values(structured.get("metric", "")).issubset(amounts)
    if intent == "latest_claim" and items:
        status = localize_term(items[0]["status"], language).casefold().replace("’", "'")
        claim_prose = answer.casefold().replace("’", "'")
        # A claim record contains no premium amount or premium payment due.
        premium_terms = ("premium", "prime", "प्रीमियम", "ప్రీమియం", "பிரீமியம்")
        return (items[0]["claim_number"] in answer and status in claim_prose
                and not any(term in claim_prose for term in premium_terms))
    if intent == "policy_summary" and items:
        return all(item["policy_number"] in answer for item in items)
    if intent == "coverage" and items:
        return bool(amounts)
    if intent == "beneficiaries" and items:
        return any(item["name"] in answer for item in items)
    if intent == "transactions" and items:
        prose = answer.casefold()
        if any(alias in prose for alias in ("extentivity", "एक्सटेंटिविटी", "एक्सटेंटीविटी")):
            return False
        return any(localize_term(item["type"], language).casefold() in prose
                   and (localize_date(item["date"], language).casefold() in prose or item["date"] in answer)
                   for item in items)
    return True

def generate_response(question: str, intent: str, data: Any, language: str, response_mode: str = "text") -> dict:
    structured = _structured(intent, data, language)
    reference = _fallback(intent, data, language) if intent in {"policy_summary", "latest_claim", "premium_due", "coverage", "transactions"} else None
    generated = None if intent == "unknown" else generate_grounded_response(question, intent, structured, language, reference, response_mode)
    answer = generated if generated and _has_grounded_answer(generated, structured, intent, language) else reference or _fallback(intent, data, language)
    answer = " ".join(answer.split())
    return {"answer": answer, "structured": structured}
