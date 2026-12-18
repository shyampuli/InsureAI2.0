import sqlite3

import pytest

pytestmark = [pytest.mark.functional, pytest.mark.integration]

from sqlalchemy import func

from app.db.models import (
    Beneficiary,
    Claim,
    Coverage,
    Customer,
    Policy,
    PolicyTransaction,
    PremiumPayment,
)
from app.db.seed import seed_database
from app.db.session import SessionLocal
from app.security import verify_password




def test_all_required_tables_contain_demo_data():
    db = SessionLocal()
    try:
        expected_minimums = {
            Customer: 5,
            Policy: 10,
            Claim: 10,
            PremiumPayment: 30,
            Coverage: 20,
            Beneficiary: 10,
            PolicyTransaction: 20,
        }
        for model, minimum in expected_minimums.items():
            assert db.query(func.count(model.id)).scalar() >= minimum
    finally:
        db.close()


def test_primary_demo_customer_and_password_are_valid():
    db = SessionLocal()
    try:
        customer = db.query(Customer).filter_by(customer_number="CUST1001").one()
        assert customer.is_active is True
        assert verify_password("Demo@123", customer.password_hash)
        assert customer.password_hash != "Demo@123"
    finally:
        db.close()


def test_all_child_records_have_valid_parent_policy_or_customer():
    db = SessionLocal()
    try:
        assert db.query(Policy).filter(~Policy.customer_id.in_(db.query(Customer.id))).count() == 0
        assert db.query(Claim).filter(~Claim.policy_id.in_(db.query(Policy.id))).count() == 0
        assert db.query(PremiumPayment).filter(~PremiumPayment.policy_id.in_(db.query(Policy.id))).count() == 0
        assert db.query(Coverage).filter(~Coverage.policy_id.in_(db.query(Policy.id))).count() == 0
        assert db.query(Beneficiary).filter(~Beneficiary.policy_id.in_(db.query(Policy.id))).count() == 0
        assert db.query(PolicyTransaction).filter(~PolicyTransaction.policy_id.in_(db.query(Policy.id))).count() == 0
    finally:
        db.close()


def test_seed_is_idempotent_and_does_not_duplicate_records():
    db = SessionLocal()
    try:
        before = {
            "customers": db.query(Customer).count(),
            "policies": db.query(Policy).count(),
            "claims": db.query(Claim).count(),
            "payments": db.query(PremiumPayment).count(),
            "coverage": db.query(Coverage).count(),
            "beneficiaries": db.query(Beneficiary).count(),
            "transactions": db.query(PolicyTransaction).count(),
        }
    finally:
        db.close()

    seed_database()

    db = SessionLocal()
    try:
        after = {
            "customers": db.query(Customer).count(),
            "policies": db.query(Policy).count(),
            "claims": db.query(Claim).count(),
            "payments": db.query(PremiumPayment).count(),
            "coverage": db.query(Coverage).count(),
            "beneficiaries": db.query(Beneficiary).count(),
            "transactions": db.query(PolicyTransaction).count(),
        }
        assert after == before
    finally:
        db.close()


def test_sqlite_foreign_keys_are_enabled():
    db = SessionLocal()
    try:
        connection = db.connection().connection
        assert connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    finally:
        db.close()
