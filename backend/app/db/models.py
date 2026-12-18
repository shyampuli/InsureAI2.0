from datetime import date, datetime, timezone

from sqlalchemy import Boolean, Column, Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship as orm_relationship

from app.db.session import Base


class Customer(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    customer_number = Column(String(50), unique=True, index=True, nullable=False)
    full_name = Column(String(150), nullable=False)
    email = Column(String(150), nullable=False)
    phone = Column(String(30))
    date_of_birth = Column(Date)
    address = Column(String(300))
    city = Column(String(100))
    state = Column(String(100))
    postal_code = Column(String(20))
    password_hash = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    policies = orm_relationship("Policy", back_populates="customer", cascade="all, delete-orphan")


class Policy(Base):
    __tablename__ = "policies"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    policy_number = Column(String(50), unique=True, index=True, nullable=False)
    policy_type = Column(String(50), nullable=False)
    plan_name = Column(String(150), nullable=False)
    status = Column(String(30), default="Active")
    start_date = Column(Date)
    end_date = Column(Date)
    premium_amount = Column(Float)
    premium_frequency = Column(String(30))
    sum_insured = Column(Float)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    customer = orm_relationship("Customer", back_populates="policies")
    coverage = orm_relationship("Coverage", back_populates="policy", cascade="all, delete-orphan")
    claims = orm_relationship("Claim", back_populates="policy", cascade="all, delete-orphan")
    premium_payments = orm_relationship("PremiumPayment", back_populates="policy", cascade="all, delete-orphan")
    beneficiaries = orm_relationship("Beneficiary", back_populates="policy", cascade="all, delete-orphan")
    transactions = orm_relationship("PolicyTransaction", back_populates="policy", cascade="all, delete-orphan")


class Coverage(Base):
    __tablename__ = "coverage"

    id = Column(Integer, primary_key=True, index=True)
    policy_id = Column(Integer, ForeignKey("policies.id"), nullable=False)
    coverage_name = Column(String(150), nullable=False)
    coverage_limit = Column(Float)
    deductible = Column(Float)
    status = Column(String(30), default="Active")

    policy = orm_relationship("Policy", back_populates="coverage")


class Claim(Base):
    __tablename__ = "claims"

    id = Column(Integer, primary_key=True, index=True)
    policy_id = Column(Integer, ForeignKey("policies.id"), nullable=False)
    claim_number = Column(String(50), unique=True, index=True, nullable=False)
    claim_type = Column(String(100))
    incident_date = Column(Date)
    filed_date = Column(Date)
    amount_claimed = Column(Float)
    amount_approved = Column(Float, nullable=True)
    status = Column(String(50))
    hospital_name = Column(String(200))
    description = Column(Text)
    settlement_date = Column(Date, nullable=True)

    policy = orm_relationship("Policy", back_populates="claims")


class PremiumPayment(Base):
    __tablename__ = "premium_payments"

    id = Column(Integer, primary_key=True, index=True)
    policy_id = Column(Integer, ForeignKey("policies.id"), nullable=False)
    payment_reference = Column(String(80), unique=True, index=True)
    due_date = Column(Date)
    paid_date = Column(Date, nullable=True)
    amount = Column(Float)
    payment_status = Column(String(50))
    payment_method = Column(String(50), nullable=True)

    policy = orm_relationship("Policy", back_populates="premium_payments")


class Beneficiary(Base):
    __tablename__ = "beneficiaries"

    id = Column(Integer, primary_key=True, index=True)
    policy_id = Column(Integer, ForeignKey("policies.id"), nullable=False)
    name = Column(String(150))
    relationship = Column(String(80))
    allocation_percentage = Column(Float)

    policy = orm_relationship("Policy", back_populates="beneficiaries")


class PolicyTransaction(Base):
    __tablename__ = "policy_transactions"

    id = Column(Integer, primary_key=True, index=True)
    policy_id = Column(Integer, ForeignKey("policies.id"), nullable=False)
    transaction_reference = Column(String(80), unique=True, index=True)
    transaction_type = Column(String(100))
    transaction_date = Column(Date)
    amount = Column(Float)
    description = Column(Text)

    policy = orm_relationship("Policy", back_populates="transactions")
