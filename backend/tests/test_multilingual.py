import pytest

pytestmark = [pytest.mark.functional, pytest.mark.unit]


from app.services.intent import detect_intent, detect_language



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
