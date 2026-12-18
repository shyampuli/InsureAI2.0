import pytest

pytestmark = [pytest.mark.functional, pytest.mark.api]




def test_valid_login(client):
    response = client.post("/api/auth/login", json={"customer_number": "CUST1001", "password": "Demo@123"})
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["customer"]["customer_number"] == "CUST1001"
    assert "password_hash" not in body


def test_invalid_password_fails(client):
    response = client.post("/api/auth/login", json={"customer_number": "CUST1001", "password": "wrong"})
    assert response.status_code == 401


def test_showcase_customer_can_sign_in_and_view_separate_records(client, headers):
    response = client.post(
        "/api/auth/login",
        json={"customer_number": "CUST1006", "password": "Showcase@2026"},
    )
    assert response.status_code == 200
    login = response.json()
    assert login["customer"]["customer_number"] == "CUST1006"

    dashboard = client.get(
        "/api/customer/dashboard",
        headers={"Authorization": f"Bearer {login['access_token']}"},
    )
    original = client.get("/api/customer/dashboard", headers=headers)
    assert dashboard.status_code == original.status_code == 200
    records = dashboard.json()
    assert {policy["policy_number"] for policy in records["policies"]} == {
        "HLT-2026-1006", "LIF-2026-2006",
    }
    assert not any(policy in original.text for policy in ("HLT-2026-1006", "LIF-2026-2006"))
    assert records["claims"] and records["premium_due"]


def test_invalid_customer_fails(client):
    response = client.post("/api/auth/login", json={"customer_number": "UNKNOWN", "password": "Demo@123"})
    assert response.status_code == 401


def test_protected_endpoint_rejects_unauthenticated(client):
    response = client.get("/api/customer/dashboard")
    assert response.status_code in {401, 403}
