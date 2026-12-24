import pytest

pytestmark = [pytest.mark.functional, pytest.mark.unit]


from app.services.intent import detect_intent, detect_language
from app.services.response import _approved_literals, _currency_values, _is_plausibly_in_language
from app.services.multiligual_response import localize_date
from tests.multilingual_cases import COLLOQUIAL_QUERIES, POLICY_VOICE_QUERIES, REPRESENTATIVE_QUERIES



def test_supported_multilingual_intents():
    cases = [
        ("मेरी पॉलिसी कौन सी हैं?", "hi", "policy_summary"),
        ("నా తాజా క్లెయిమ్ స్థితి ఏమిటి?", "te", "latest_claim"),
        ("எனது பாலிசி என்ன கவர் செய்கிறது?", "ta", "coverage"),
        ("Quel est le statut de ma réclamation ?", "fr", "latest_claim"),
    ]
    for text, language, expected in cases:
        assert detect_language(text, language) == language
        assert detect_intent(text, language) == expected


def test_multilingual_api_answers(client, headers):
    cases = [
        ("मेरी पॉलिसी कौन सी हैं?", "hi"),
        ("నా తాజా క్లెయిమ్ స్థితి ఏమిటి?", "te"),
        ("எனது பாலிசி என்ன கவர் செய்கிறது?", "ta"),
        ("Quel est le statut de ma réclamation ?", "fr"),
    ]
    for question, language in cases:
        response = client.post("/api/query", headers=headers, json={"question": question, "language": language})
        assert response.status_code == 200
        assert response.json()["language"] == language
        assert response.json()["answer"]


@pytest.mark.parametrize(
    ("question", "language", "expected_language", "intent", "section", "kind"),
    [
        ("నా పాలసీస్ ఏంటి?", {"language": "te"}, "te", "policy_summary", "policies", "policy_list"),
        ("నా ప్రీమియం డ్యూ ఎంత?", {}, "te", "premium_due", "premium_due", "payment_list"),
        ("Show me my policy.", {"language": "en"}, "en", "policy_summary", "policies", "policy_list"),
        ("What do I owe for my insurance premium?", {"language": "en"}, "en", "premium_due", "premium_due", "payment_list"),
        ("मुझे मेरी बीमा योजनाएँ दिखाइए।", {"language": "hi"}, "hi", "policy_summary", "policies", "policy_list"),
        ("मेरी किस्त कितनी बची है?", {"language": "hi"}, "hi", "premium_due", "premium_due", "payment_list"),
        ("என் காப்பீட்டுத்திட்டங்கள் என்ன?", {"language": "ta"}, "ta", "policy_summary", "policies", "policy_list"),
        ("நான் எவ்வளவு பிரீமியம் கட்ட வேண்டும்?", {"language": "ta"}, "ta", "premium_due", "premium_due", "payment_list"),
        ("Quels sont mes contrats d’assurance ?", {"language": "fr"}, "fr", "policy_summary", "policies", "policy_list"),
        ("Quel est le montant de ma cotisation à régler ?", {"language": "fr"}, "fr", "premium_due", "premium_due", "payment_list"),
    ],
)
def test_multilingual_queries_return_customer_records(
    client, headers, customer_b_token, question, language, expected_language, intent, section, kind
):
    own_dashboard = client.get("/api/customer/dashboard", headers=headers)
    other_dashboard = client.get(
        "/api/customer/dashboard", headers={"Authorization": f"Bearer {customer_b_token}"}
    )
    assert own_dashboard.status_code == other_dashboard.status_code == 200
    own_records = own_dashboard.json()[section]
    other_policies = {item["policy_number"] for item in other_dashboard.json()["policies"]}

    response = client.post(
        "/api/query", headers=headers, json={"question": question, "response_mode": "audio", **language}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["customer"] == "CUST1001"
    assert body["intent"] == intent
    assert body["language"] == expected_language
    assert body["structured"]["language"] == expected_language
    assert body["structured"]["kind"] == kind
    items = body["structured"]["items"]
    assert items
    assert [item["policy_number"] for item in items] == [record["policy_number"] for record in own_records]
    assert all(policy not in response.text for policy in other_policies)

    if intent == "premium_due":
        for item, record in zip(items, own_records, strict=True):
            assert item["reference"] == record["payment_reference"]
            assert item["amount"] == f'₹{record["amount"]:,.0f}'
            assert item["status"] == "Due"
        assert items[0]["amount"] in body["answer"]
    else:
        assert all(item["policy_number"] in body["answer"] for item in items)


@pytest.mark.parametrize("question,language,intent", REPRESENTATIVE_QUERIES)
def test_representative_query_has_native_grounded_fallback(client, headers, monkeypatch, question, language, intent):
    from unittest.mock import Mock

    # A malformed model answer must never trigger a second generation request.
    generate = Mock(return_value="₹999,999,999 فعال Under Review")
    monkeypatch.setattr("app.services.response.generate_grounded_response", generate)
    response = client.post("/api/query", headers=headers, json={"question": question, "language": language})
    assert response.status_code == 200
    body = response.json()
    assert body["intent"] == intent
    assert body["language"] == language
    structured = body["structured"]
    answer = body["answer"]
    assert structured["items"]
    assert "999,999,999" not in answer
    assert _is_plausibly_in_language(answer, language, _approved_literals(structured))
    assert _currency_values(answer).issubset(_currency_values(str(structured)))
    if intent == "policy_summary":
        assert all(item["policy_number"] in answer for item in structured["items"])
    elif intent == "latest_claim":
        assert structured["items"][0]["claim_number"] in answer
        if language != "en":
            assert "Under Review" not in answer
    elif intent == "premium_due":
        payment = structured["items"][0]
        assert payment["amount"] in answer and localize_date(payment["due_date"], language) in answer
    elif intent == "coverage":
        assert all(item["limit"] in answer for item in structured["items"])
    generate.assert_called_once()


@pytest.mark.parametrize("question,language", [
    ("What is my latest claim?", "en"),
    ("What is my most recent claim?", "en"),
    ("मेरा लेटेस्ट क्लेम क्या है?", "hi"),
    ("मेरा नवीनतम बीमा दावा क्या है?", "hi"),
    ("నా లేటెస్ట్ క్లెయిమ్ ఏంటి?", "te"),
    ("నా లేటెస్టు క్లైం ఏంటి?", "te"),
    ("నా క్లెయిమ్ లేటెస్ట్ స్టేటస్ ఏంటి?", "te"),
    ("என் லேட்டஸ்ட் கிளெய்ம் என்ன?", "ta"),
    ("எனது சமீபத்திய காப்பீட்டுக் கோரிக்கை என்ன?", "ta"),
    ("Quelle est ma dernière demande d’indemnisation ?", "fr"),
    ("Derniere reclamation ?", "fr"),
])
def test_latest_claim_colloquial_queries_return_own_latest_claim(client, headers, question, language):
    dashboard = client.get("/api/customer/dashboard", headers=headers).json()
    latest = max(dashboard["claims"], key=lambda claim: claim["filed_date"])
    response = client.post("/api/query", headers=headers, json={"question": question})
    assert response.status_code == 200
    body = response.json()
    assert body["intent"] == "latest_claim"
    assert body["language"] == language
    assert len(body["structured"]["items"]) == 1
    claim = body["structured"]["items"][0]
    assert claim["claim_number"] == latest["claim_number"]
    assert claim["status"] == latest["status"]
    assert claim["claim_number"] in body["answer"]


@pytest.mark.parametrize("question,language", [
    ("What is my policy?", "en"),
    ("मेरा पॉलिसी क्या है?", "hi"),
    ("मेरी पॉलिसी क्या है?", "hi"),
    ("मेरा policy क्या है?", "hi"),
    ("mera policy kya hai?", "hi"),
    ("నా పాలసీ ఏమిటి?", "te"),
    ("என் பாலிசி என்ன?", "ta"),
    ("Quelle est ma police ?", "fr"),
])
def test_colloquial_policy_query_returns_customer_policies(client, headers, question, language):
    dashboard = client.get("/api/customer/dashboard", headers=headers).json()
    response = client.post("/api/query", headers=headers, json={"question": question, "language": language})
    assert response.status_code == 200
    body = response.json()
    assert body["intent"] == "policy_summary"
    assert body["language"] == language
    items = body["structured"]["items"]
    assert items
    assert [item["policy_number"] for item in items] == [policy["policy_number"] for policy in dashboard["policies"]]
    assert all(item["policy_number"] in body["answer"] for item in items)


@pytest.mark.parametrize("question,language", [
    ("Who are my beneficiaries?", "en"),
    ("मेरा बेनिफिशियरीज़ कौन है?", "hi"),
    ("मेरे बेनिफिशियरीज कौन हैं?", "hi"),
    ("నా బెనిఫిషియరీస్ ఎవరు?", "te"),
    ("என் பெனிஃபிஷியரீஸ் யார்?", "ta"),
    ("Qui sont mes beneficiaires ?", "fr"),
])
def test_colloquial_beneficiary_queries_return_names(client, headers, question, language):
    dashboard = client.get("/api/customer/dashboard", headers=headers).json()
    response = client.post("/api/query", headers=headers, json={"question": question, "language": language})
    assert response.status_code == 200
    body = response.json()
    assert body["intent"] == "beneficiaries"
    assert body["language"] == language
    items = body["structured"]["items"]
    assert items
    assert [item["name"] for item in items] == [record["name"] for record in dashboard["beneficiaries"]]
    assert all(item["name"] in body["answer"] for item in items)


@pytest.mark.parametrize("question,language,intent", COLLOQUIAL_QUERIES)
def test_colloquial_insurance_api_matrix(client, headers, question, language, intent):
    response = client.post("/api/query", headers=headers, json={"question": question, "language": language})
    assert response.status_code == 200
    body = response.json()
    assert body["customer"] == "CUST1001"
    assert body["intent"] == intent
    assert body["language"] == language
    assert body["structured"]["kind"] not in {"empty", "help"}
    assert body["answer"]
    if intent == "premium_due":
        payment = body["structured"]["items"][0]
        assert payment["amount"] in body["answer"]
        assert localize_date(payment["due_date"], language) in body["answer"]


@pytest.mark.parametrize("question,language,intent", POLICY_VOICE_QUERIES)
def test_voice_policy_queries_return_the_requested_records(client, headers, question, language, intent):
    dashboard = client.get("/api/customer/dashboard", headers=headers).json()
    response = client.post("/api/query", headers=headers, json={"question": question, "language": language, "response_mode": "audio"})
    assert response.status_code == 200
    body = response.json()
    assert body["intent"] == intent
    assert body["language"] == language
    structured = body["structured"]
    if intent == "transactions":
        assert structured["kind"] == "transaction_list"
        assert [item["reference"] for item in structured["items"]] == [record["transaction_reference"] for record in dashboard["transactions"][:12]]
        assert localize_date(structured["items"][0]["date"], language) in body["answer"]
    else:
        assert structured["kind"] == "policy_list"
        assert [item["policy_number"] for item in structured["items"]] == [record["policy_number"] for record in dashboard["policies"]]
    assert body["answer"]
