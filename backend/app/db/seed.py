from datetime import date

from sqlalchemy import func

from app.db.session import Base, engine, SessionLocal
from app.db.models import (
    Customer, Policy, Coverage, Claim, PremiumPayment,
    Beneficiary, PolicyTransaction,
)
from app.security import hash_password


DEMO_PASSWORD = "Demo@123"
SHOWCASE_CUSTOMER = "CUST1006"
SHOWCASE_PASSWORD = "Showcase@2026"


def seed_database(force: bool = False, *, add_showcase: bool = False):
    """Create the schema and seed demo data without wiping existing data.

    The previous implementation used drop_all(), which made the seed command
    destructive. This implementation is intentionally idempotent: an existing
    populated database is preserved, while a missing/empty database is created
    and populated. Use add_showcase to insert the showcase customer into an
    existing demo database.
    """
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        customer_count = db.query(func.count(Customer.id)).scalar() or 0
        existing_database = customer_count > 0 and not force
        if existing_database and (
            not add_showcase or db.query(Customer.id).filter_by(customer_number=SHOWCASE_CUSTOMER).first()
        ):
            print(f"Database already contains {customer_count} customers; preserving existing data.")
            return

        if force:
            Base.metadata.drop_all(bind=engine)
            Base.metadata.create_all(bind=engine)

        customer_data = [
            ("CUST1001", "Arjun Reddy", "arjun.reddy@example.com", "+91-9876543210", "Madhapur", "500081"),
            ("CUST1002", "Priya Sharma", "priya.sharma@example.com", "+91-9876543211", "Banjara Hills", "500034"),
            ("CUST1003", "Rahul Verma", "rahul.verma@example.com", "+91-9876543212", "Kukatpally", "500072"),
            ("CUST1004", "Sneha Rao", "sneha.rao@example.com", "+91-9876543213", "Gachibowli", "500032"),
            ("CUST1005", "Vikram Singh", "vikram.singh@example.com", "+91-9876543214", "Secunderabad", "500003"),
            (SHOWCASE_CUSTOMER, "Meera Kapoor", "meera.kapoor@example.com", "+91-9876543215", "Kondapur", "500084"),
        ]

        customers = []
        for index, (number, name, email, phone, address, postal_code) in enumerate(customer_data, start=1):
            if existing_database and number != SHOWCASE_CUSTOMER:
                continue
            password = SHOWCASE_PASSWORD if number == SHOWCASE_CUSTOMER else DEMO_PASSWORD
            customer = Customer(
                customer_number=number,
                full_name=name,
                email=email,
                phone=phone,
                date_of_birth=date(1989 + index, 5, 14),
                address=address,
                city="Hyderabad",
                state="Telangana",
                postal_code=postal_code,
                password_hash=hash_password(password),
                is_active=True,
            )
            db.add(customer)
            customers.append((index, customer))

        db.flush()

        for index, customer in customers:
            health = Policy(
                customer_id=customer.id,
                policy_number=f"HLT-2026-{1000 + index}",
                policy_type="Health Insurance",
                plan_name="HealthSecure Plus",
                status="Active",
                start_date=date(2025, 1, 1),
                end_date=date(2027, 1, 1),
                premium_amount=18500 + index * 500,
                premium_frequency="Annual",
                sum_insured=1000000,
            )
            life = Policy(
                customer_id=customer.id,
                policy_number=f"LIF-2026-{2000 + index}",
                policy_type="Life Insurance",
                plan_name="LifeShield Premium",
                status="Active",
                start_date=date(2024, 7, 1),
                end_date=date(2044, 7, 1),
                premium_amount=24000 + index * 750,
                premium_frequency="Annual",
                sum_insured=2500000,
            )
            db.add_all([health, life])
            db.flush()

            db.add_all([
                Coverage(policy_id=health.id, coverage_name="Hospitalization", coverage_limit=1000000, deductible=10000, status="Active"),
                Coverage(policy_id=health.id, coverage_name="Emergency Treatment", coverage_limit=250000, deductible=5000, status="Active"),
                Coverage(policy_id=health.id, coverage_name="Pre/Post Hospitalization", coverage_limit=100000, deductible=0, status="Active"),
                Coverage(policy_id=life.id, coverage_name="Life Protection", coverage_limit=2500000, deductible=0, status="Active"),
            ])

            db.add_all([
                Beneficiary(policy_id=health.id, name=f"Anita {customer.full_name.split()[0]}", relationship="Spouse", allocation_percentage=100),
                Beneficiary(policy_id=life.id, name=f"Anita {customer.full_name.split()[0]}", relationship="Spouse", allocation_percentage=100),
            ])

            quarterly = health.premium_amount / 4
            for month in (1, 4, 7, 10):
                payment_date = date(2026, month, 5)
                db.add(PremiumPayment(
                    policy_id=health.id,
                    payment_reference=f"PAY-H-{index}-{month}",
                    due_date=payment_date,
                    paid_date=payment_date,
                    amount=quarterly,
                    payment_status="Paid",
                    payment_method="UPI",
                ))
            db.add(PremiumPayment(
                policy_id=health.id,
                payment_reference=f"PAY-H-{index}-NEXT",
                due_date=date(2027, 1, 5),
                paid_date=None,
                amount=quarterly,
                payment_status="Due",
                payment_method=None,
            ))
            db.add(PremiumPayment(
                policy_id=life.id,
                payment_reference=f"PAY-L-{index}-2026",
                due_date=date(2026, 7, 5),
                paid_date=date(2026, 7, 5),
                amount=life.premium_amount,
                payment_status="Paid",
                payment_method="Bank Transfer",
            ))

            db.add_all([
                Claim(
                    policy_id=health.id,
                    claim_number=f"CLM-2026-{3000 + index}",
                    claim_type="Hospitalization",
                    incident_date=date(2026, 8, 10),
                    filed_date=date(2026, 8, 12),
                    amount_claimed=125000,
                    amount_approved=100000,
                    status="Approved",
                    hospital_name="Apollo Hospitals Hyderabad",
                    description="Hospitalization treatment claim",
                    settlement_date=date(2026, 8, 25),
                ),
                Claim(
                    policy_id=health.id,
                    claim_number=f"CLM-2026-{4000 + index}",
                    claim_type="Medical Treatment",
                    incident_date=date(2026, 11, 2),
                    filed_date=date(2026, 11, 4),
                    amount_claimed=75000,
                    amount_approved=None,
                    status="Under Review",
                    hospital_name="KIMS Hospitals",
                    description="Medical treatment reimbursement claim",
                    settlement_date=None,
                ),
            ])

            db.add_all([
                PolicyTransaction(
                    policy_id=health.id,
                    transaction_reference=f"TXN-H-{index}-001",
                    transaction_type="Premium Payment",
                    transaction_date=date(2026, 1, 5),
                    amount=quarterly,
                    description="Quarterly health premium payment",
                ),
                PolicyTransaction(
                    policy_id=health.id,
                    transaction_reference=f"TXN-H-{index}-002",
                    transaction_type="Claim Filed",
                    transaction_date=date(2026, 11, 4),
                    amount=75000,
                    description="Medical claim submitted",
                ),
                PolicyTransaction(
                    policy_id=health.id,
                    transaction_reference=f"TXN-H-{index}-003",
                    transaction_type="Coverage Update",
                    transaction_date=date(2026, 6, 15),
                    amount=0,
                    description="Coverage review completed",
                ),
                PolicyTransaction(
                    policy_id=life.id,
                    transaction_reference=f"TXN-L-{index}-001",
                    transaction_type="Premium Payment",
                    transaction_date=date(2026, 7, 5),
                    amount=life.premium_amount,
                    description="Annual life insurance premium",
                ),
            ])

        db.commit()
        if existing_database:
            print(f"Added showcase customer {SHOWCASE_CUSTOMER}.")
        else:
            print("Database created and seeded successfully.")
            print(f"Demo credentials: CUST1001 / {DEMO_PASSWORD}")
            print(f"Customers: CUST1001-{SHOWCASE_CUSTOMER}")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
