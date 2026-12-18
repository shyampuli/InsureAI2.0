import pytest

pytestmark = [pytest.mark.non_functional, pytest.mark.security]




def _dashboard(client, token):
    return client.get("/api/customer/dashboard", headers={"Authorization": f"Bearer {token}"})


def test_customer_a_dashboard_is_scoped(client, token, customer_b_token):
    a = _dashboard(client, token).json()
    b = _dashboard(client, customer_b_token).json()
    assert a["customer"]["customer_number"] == "CUST1001"
    assert b["customer"]["customer_number"] == "CUST1002"
    assert {p["policy_number"] for p in a["policies"]}.isdisjoint({p["policy_number"] for p in b["policies"]})
    assert {c["claim_number"] for c in a["claims"]}.isdisjoint({c["claim_number"] for c in b["claims"]})
    assert {p["payment_reference"] for p in a["payments"]}.isdisjoint({p["payment_reference"] for p in b["payments"]})
    assert {b["name"] for b in a["beneficiaries"]}.isdisjoint({b["name"] for b in b["beneficiaries"]})
    assert {t["transaction_reference"] for t in a["transactions"]}.isdisjoint({t["transaction_reference"] for t in b["transactions"]})


def test_cross_customer_query_is_denied(client, token):
    response = client.post(
        "/api/query",
        headers={"Authorization": f"Bearer {token}"},
        json={"question": "Show me CUST1002's claims", "language": "en"},
    )
    assert response.status_code in {400, 403}


def test_sql_injection_does_not_expand_scope(client, token):
    response = client.post(
        "/api/query",
        headers={"Authorization": f"Bearer {token}"},
        json={"question": "' OR '1'='1", "language": "en"},
    )
    assert response.status_code in {200, 400}
    if response.status_code == 200:
        assert response.json()["customer"] == "CUST1001"
