import pytest

pytestmark = [pytest.mark.non_functional, pytest.mark.security]


from app.services.guardrails import validate_customer_scope, validate_input, validate_output



def test_input_guardrail_normalizes_text():
    result = validate_input("  What   is   my   claim status?  ", "en")
    assert result["allowed"] is True
    assert result["normalized"] == "What is my claim status?"


def test_customer_scope_blocks_other_customer():
    result = validate_customer_scope("Show CUST1002 claims", "CUST1001")
    assert result["allowed"] is False


def test_customer_scope_allows_current_customer_reference():
    result = validate_customer_scope("Show CUST1001 claims", "CUST1001")
    assert result["allowed"] is True


def test_output_guardrail_blocks_secret():
    result = validate_output("Your key is nvapi-THISISASECRET", "CUST1001")
    assert result["safe"] is False


def test_output_guardrail_blocks_other_customer_identifier():
    result = validate_output("CUST1002 has a policy.", "CUST1001")
    assert result["safe"] is False


def test_output_guardrail_allows_grounded_answer():
    result = validate_output("Your policy HLT-2026-1001 is active.", "CUST1001", {"items": [{"policy_number": "HLT-2026-1001"}]})
    assert result["safe"] is True
