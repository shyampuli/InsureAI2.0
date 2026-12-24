from sqlalchemy import select, func
from sqlalchemy.orm import Session, contains_eager

from app.db.models import (
    Customer,
    Policy,
    Coverage,
    Claim,
    PremiumPayment,
    Beneficiary,
    PolicyTransaction,
)


class QueryEngine:

    def policy_summary(self, db: Session, customer_id: int):
        policies = db.scalars(
            select(Policy)
            .where(Policy.customer_id == customer_id)
            .order_by(Policy.end_date)
        ).all()

        return [
            {
                "policy_number": p.policy_number,
                "policy_type": p.policy_type,
                "plan_name": p.plan_name,
                "status": p.status,
                "start_date": str(p.start_date),
                "end_date": str(p.end_date),
                "premium_amount": p.premium_amount,
                "premium_frequency": p.premium_frequency,
                "sum_insured": p.sum_insured,
            }
            for p in policies
        ]

    def policy_details(self, db: Session, customer_id: int):
        return self.policy_summary(db, customer_id)

    def latest_claim(self, db: Session, customer_id: int):

        claim = db.scalar(
            select(Claim)
            .join(Policy)
            .options(contains_eager(Claim.policy).load_only(Policy.policy_number))
            .where(Policy.customer_id == customer_id)
            .order_by(Claim.filed_date.desc())
            .limit(1)
        )

        if not claim:
            return None

        return self._claim_dict(claim)

    def claim_history(self, db: Session, customer_id: int):

        claims = db.scalars(
            select(Claim)
            .join(Policy)
            .options(contains_eager(Claim.policy).load_only(Policy.policy_number))
            .where(Policy.customer_id == customer_id)
            .order_by(Claim.filed_date.desc())
        ).all()

        return [self._claim_dict(c) for c in claims]

    def premium_paid(self, db: Session, customer_id: int):

        total = db.scalar(
            select(func.coalesce(func.sum(PremiumPayment.amount), 0))
            .join(Policy)
            .where(
                Policy.customer_id == customer_id,
                PremiumPayment.payment_status == "Paid",
            )
        )

        return {
            "total_paid": float(total or 0)
        }

    def premium_due(self, db: Session, customer_id: int):

        payments = db.scalars(
            select(PremiumPayment)
            .join(Policy)
            .options(contains_eager(PremiumPayment.policy).load_only(Policy.policy_number))
            .where(
                Policy.customer_id == customer_id,
                PremiumPayment.payment_status == "Due",
            )
            .order_by(PremiumPayment.due_date)
        ).all()

        return [
            {
                "policy_number": p.policy.policy_number,
                "payment_reference": p.payment_reference,
                "due_date": str(p.due_date),
                "amount": p.amount,
                "status": p.payment_status,
            }
            for p in payments
        ]

    def payment_history(self, db: Session, customer_id: int):

        payments = db.scalars(
            select(PremiumPayment)
            .join(Policy)
            .options(contains_eager(PremiumPayment.policy).load_only(Policy.policy_number))
            .where(Policy.customer_id == customer_id)
            .order_by(PremiumPayment.due_date.desc())
        ).all()

        return [
            {
                "policy_number": p.policy.policy_number,
                "payment_reference": p.payment_reference,
                "due_date": str(p.due_date),
                "paid_date": str(p.paid_date) if p.paid_date else None,
                "amount": p.amount,
                "status": p.payment_status,
                "method": p.payment_method,
            }
            for p in payments
        ]

    def coverage(self, db: Session, customer_id: int):

        coverage = db.scalars(
            select(Coverage)
            .join(Policy)
            .options(contains_eager(Coverage.policy).load_only(Policy.policy_number))
            .where(Policy.customer_id == customer_id)
        ).all()

        return [
            {
                "policy_number": c.policy.policy_number,
                "coverage_name": c.coverage_name,
                "coverage_limit": c.coverage_limit,
                "deductible": c.deductible,
                "status": c.status,
            }
            for c in coverage
        ]

    def beneficiaries(self, db: Session, customer_id: int):

        beneficiaries = db.scalars(
            select(Beneficiary)
            .join(Policy)
            .options(contains_eager(Beneficiary.policy).load_only(Policy.policy_number))
            .where(Policy.customer_id == customer_id)
        ).all()

        return [
            {
                "policy_number": b.policy.policy_number,
                "name": b.name,
                "relationship": b.relationship,
                "allocation_percentage": b.allocation_percentage,
            }
            for b in beneficiaries
        ]

    def transactions(self, db: Session, customer_id: int):

        transactions = db.scalars(
            select(PolicyTransaction)
            .join(Policy)
            .options(contains_eager(PolicyTransaction.policy).load_only(Policy.policy_number))
            .where(Policy.customer_id == customer_id)
            .order_by(PolicyTransaction.transaction_date.desc())
        ).all()

        return [
            {
                "policy_number": t.policy.policy_number,
                "transaction_reference": t.transaction_reference,
                "transaction_type": t.transaction_type,
                "transaction_date": str(t.transaction_date),
                "amount": t.amount,
                "description": t.description,
            }
            for t in transactions
        ]

    def renewal(self, db: Session, customer_id: int):

        policies = db.scalars(
            select(Policy)
            .where(Policy.customer_id == customer_id)
            .order_by(Policy.end_date)
        ).all()

        return [
            {
                "policy_number": p.policy_number,
                "plan_name": p.plan_name,
                "end_date": str(p.end_date),
                "status": p.status,
            }
            for p in policies
        ]

    def customer_profile(self, db: Session, customer_id: int):

        customer = db.get(Customer, customer_id)

        if not customer:
            return None

        return {
            "customer_number": customer.customer_number,
            "full_name": customer.full_name,
            "email": customer.email,
            "phone": customer.phone,
            "city": customer.city,
            "state": customer.state,
        }

    def _claim_dict(self, claim):

        return {
            "claim_number": claim.claim_number,
            "claim_type": claim.claim_type,
            "policy_number": claim.policy.policy_number,
            "incident_date": str(claim.incident_date),
            "filed_date": str(claim.filed_date),
            "amount_claimed": claim.amount_claimed,
            "amount_approved": claim.amount_approved,
            "status": claim.status,
            "hospital_name": claim.hospital_name,
            "description": claim.description,
            "settlement_date": (
                str(claim.settlement_date)
                if claim.settlement_date
                else None
            ),
        }


query_engine = QueryEngine()