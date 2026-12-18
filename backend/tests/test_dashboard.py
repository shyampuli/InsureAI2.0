import pytest

pytestmark = [pytest.mark.functional, pytest.mark.api]




def test_dashboard_contains_customer_sections(client, headers):
    response = client.get("/api/customer/dashboard", headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body["kpis"]
    for key in ("policies", "claims", "payments", "premium_due", "coverage", "beneficiaries", "transactions"):
        assert key in body
        assert isinstance(body[key], list)
    assert body["customer"]["customer_number"] == "CUST1001"
