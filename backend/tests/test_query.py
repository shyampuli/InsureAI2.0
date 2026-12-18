import pytest

pytestmark = [pytest.mark.functional, pytest.mark.integration]




@pytest.mark.parametrize("question,intent", [
    ("What policies do I have?", "policy_summary"),
    ("What is the status of my latest claim?", "latest_claim"),
    ("How much premium have I paid?", "premium_paid"),
    ("When is my next premium due?", "premium_due"),
    ("Show my payment history", "payment_history"),
    ("What does my policy cover?", "coverage"),
    ("Who are my beneficiaries?", "beneficiaries"),
    ("Show my recent policy transactions", "transactions"),
    ("When does my policy expire?", "renewal"),
    ("Show my profile", "customer_profile"),
])
def test_supported_query_intents(client, headers, question, intent):
    response = client.post("/api/query", headers=headers, json={"question": question, "language": "en"})
    assert response.status_code == 200
    body = response.json()
    assert body["intent"] == intent
    assert body["answer"]
    assert body["request_id"].startswith("REQ-")
    assert "password_hash" not in body["answer"]


def test_unknown_query_is_safe(client, headers):
    response = client.post("/api/query", headers=headers, json={"question": "What can you help me with?", "language": "en"})
    assert response.status_code == 200
    assert response.json()["answer"]


def test_empty_query_validation(client, headers):
    response = client.post("/api/query", headers=headers, json={"question": "", "language": "en"})
    assert response.status_code == 422


def test_very_long_query_validation(client, headers):
    response = client.post("/api/query", headers=headers, json={"question": "x" * 1001, "language": "en"})
    assert response.status_code == 422
