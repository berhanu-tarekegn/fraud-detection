"""Create lending platform tables and seed sample data.

Revision ID: 004
Revises: 003
Create Date: 2024-05-01
"""
from __future__ import annotations

import random
from datetime import datetime, timedelta

from alembic import op
import sqlalchemy as sa

revision = "004"
down_revision = "003"
branch_labels = None
depends_on = None


def _create_customer_tables():
    op.create_table(
        "Customer",
        sa.Column("id", sa.String(length=50), primary_key=True),
        sa.Column("age", sa.Integer(), nullable=True),
        sa.Column("birth_date", sa.DateTime(), nullable=True),
        sa.Column("loanstatus", sa.String(length=50), nullable=True),
        sa.Column("full_name", sa.String(length=100), nullable=True),
        sa.Column("gender", sa.String(length=10), nullable=True),
        sa.Column("NID", sa.String(length=50), nullable=True, unique=True),
        sa.Column("loan_product_id", sa.String(length=50), nullable=True),
        sa.Column("phone", sa.String(length=20), nullable=True),
        sa.Column("tin_number", sa.String(length=50),
                  nullable=True, unique=True),
    )

    op.create_table(
        "CustomerBusiness",
        sa.Column("id", sa.String(length=50), primary_key=True),
        sa.Column("annual_income", sa.Float(), nullable=True),
        sa.Column("annual_profit", sa.Float(), nullable=True),
        sa.Column("business_name", sa.String(length=100), nullable=True),
        sa.Column("business_registered_date", sa.DateTime(), nullable=True),
        sa.Column("current_capital", sa.Float(), nullable=True),
        sa.Column("customer_id", sa.String(length=50), nullable=False),
        sa.Column("initial_capital", sa.Float(), nullable=True),
        sa.Column("license_number", sa.String(
            length=50), nullable=True, unique=True),
        sa.Column("tin", sa.String(length=50), nullable=True),
        sa.ForeignKeyConstraint(["customer_id"], ["Customer.id"]),
    )

    op.create_table(
        "CustomerLoan",
        sa.Column("id", sa.String(length=50), primary_key=True),
        sa.Column("approved_amount", sa.Float(), nullable=True),
        sa.Column("customer_id", sa.String(length=50), nullable=False),
        sa.Column("disbursement_date", sa.DateTime(), nullable=True),
        sa.Column("duration", sa.String(length=50), nullable=True),
        sa.Column("loan_approval_date", sa.DateTime(), nullable=True),
        sa.Column("maturity_date", sa.DateTime(), nullable=True),
        sa.Column("monthly_repayment_amount", sa.Float(), nullable=True),
        sa.Column("principal", sa.Float(), nullable=True),
        sa.Column("status", sa.String(length=50), nullable=True),
        sa.Column("total_paid_amount", sa.Float(), nullable=True),
        sa.Column("credit_score", sa.Float(), nullable=True),
        sa.ForeignKeyConstraint(["customer_id"], ["Customer.id"]),
    )

    op.create_table(
        "LoanPayment",
        sa.Column("id", sa.String(length=50), primary_key=True),
        sa.Column("repayment_date", sa.DateTime(), nullable=True),
        sa.Column("loan_id", sa.String(length=50), nullable=False),
        sa.Column("paid_amount", sa.Float(), nullable=True),
        sa.Column("payment_id", sa.String(length=50), nullable=True),
        sa.Column("principal_amount", sa.Float(), nullable=True),
        sa.Column("repayment_status", sa.Boolean(), nullable=True),
        sa.ForeignKeyConstraint(["loan_id"], ["CustomerLoan.id"]),
    )

    op.create_table(
        "CustomerAddress",
        sa.Column("id", sa.String(length=50), primary_key=True),
        sa.Column("city", sa.String(length=50), nullable=True),
        sa.Column("customer_id", sa.String(length=50), nullable=False),
        sa.Column("region", sa.String(length=50), nullable=True),
        sa.Column("subcity_zone", sa.String(length=50), nullable=True),
        sa.Column("woreda", sa.String(length=50), nullable=True),
        sa.ForeignKeyConstraint(["customer_id"], ["Customer.id"]),
    )

    op.create_table(
        "BlackListedCustomer",
        sa.Column("id", sa.String(length=50), primary_key=True),
        sa.Column("full_name", sa.String(length=100), nullable=False),
        sa.Column("phone", sa.String(length=20), nullable=False),
        sa.Column("reason", sa.String(length=200), nullable=False),
        sa.Column("tin", sa.String(length=50), nullable=True),
        sa.Column("NID", sa.String(length=50), nullable=True),
    )


def _seed_customer_tables():
    conn = op.get_bind()
    metadata = sa.MetaData()

    customer_table = sa.Table(
        "Customer",
        metadata,
        sa.Column("id", sa.String(50)),
        sa.Column("age", sa.Integer),
        sa.Column("birth_date", sa.DateTime),
        sa.Column("loanstatus", sa.String(50)),
        sa.Column("full_name", sa.String(100)),
        sa.Column("gender", sa.String(10)),
        sa.Column("NID", sa.String(50)),
        sa.Column("loan_product_id", sa.String(50)),
        sa.Column("phone", sa.String(20)),
        sa.Column("tin_number", sa.String(50)),
    )

    business_table = sa.Table(
        "CustomerBusiness",
        metadata,
        sa.Column("id", sa.String(50)),
        sa.Column("annual_income", sa.Float),
        sa.Column("annual_profit", sa.Float),
        sa.Column("business_name", sa.String(100)),
        sa.Column("business_registered_date", sa.DateTime),
        sa.Column("current_capital", sa.Float),
        sa.Column("customer_id", sa.String(50)),
        sa.Column("initial_capital", sa.Float),
        sa.Column("license_number", sa.String(50)),
        sa.Column("tin", sa.String(50)),
    )

    loan_table = sa.Table(
        "CustomerLoan",
        metadata,
        sa.Column("id", sa.String(50)),
        sa.Column("approved_amount", sa.Float),
        sa.Column("customer_id", sa.String(50)),
        sa.Column("disbursement_date", sa.DateTime),
        sa.Column("duration", sa.String(50)),
        sa.Column("loan_approval_date", sa.DateTime),
        sa.Column("maturity_date", sa.DateTime),
        sa.Column("monthly_repayment_amount", sa.Float),
        sa.Column("principal", sa.Float),
        sa.Column("status", sa.String(50)),
        sa.Column("total_paid_amount", sa.Float),
        sa.Column("credit_score", sa.Float),
    )

    payment_table = sa.Table(
        "LoanPayment",
        metadata,
        sa.Column("id", sa.String(50)),
        sa.Column("repayment_date", sa.DateTime),
        sa.Column("loan_id", sa.String(50)),
        sa.Column("paid_amount", sa.Float),
        sa.Column("payment_id", sa.String(50)),
        sa.Column("principal_amount", sa.Float),
        sa.Column("repayment_status", sa.Boolean),
    )

    address_table = sa.Table(
        "CustomerAddress",
        metadata,
        sa.Column("id", sa.String(50)),
        sa.Column("city", sa.String(50)),
        sa.Column("customer_id", sa.String(50)),
        sa.Column("region", sa.String(50)),
        sa.Column("subcity_zone", sa.String(50)),
        sa.Column("woreda", sa.String(50)),
    )

    blacklist_table = sa.Table(
        "BlackListedCustomer",
        metadata,
        sa.Column("id", sa.String(50)),
        sa.Column("full_name", sa.String(100)),
        sa.Column("phone", sa.String(20)),
        sa.Column("reason", sa.String(200)),
        sa.Column("tin", sa.String(50)),
        sa.Column("NID", sa.String(50)),
    )

    random.seed(42)
    genders = ["Male", "Female"]
    first_names = ["Abebe", "Kebede", "Lulit", "Selam",
                   "Marta", "Henok", "Blen", "Sisay", "Yonas", "Hana"]
    last_names = ["Bekele", "Tadesse", "Haile", "Gebremedhin",
                  "Abate", "Degu", "Merga", "Kidane", "Endale", "Fekadu"]
    cities = ["Addis Ababa", "Dire Dawa", "Mekele",
              "Gondar", "Bahir Dar", "Hawassa", "Jimma", "Adama"]
    regions = ["Addis Ababa", "Oromia", "Amhara",
               "Tigray", "SNNPR", "Somali", "Afar"]
    subcities = ["Bole", "Kirkos", "Arada",
                 "Lideta", "Yeka", "Gulele", "Nifas Silk"]
    woredas = [f"Woreda {i}" for i in range(1, 15)]
    loan_statuses = ["active", "pending", "approved", "closed"]
    loan_products = ["PL-001", "PL-002", "PL-003", "PL-004"]

    customers = []
    addresses = []
    businesses = []
    loans = []
    payments = []

    now = datetime.utcnow()

    for idx in range(1, 51):
        gender = random.choice(genders)
        full_name = f"{random.choice(first_names)} {random.choice(last_names)}"
        age = random.randint(22, 65)
        birth_date = now - timedelta(days=age * 365 + random.randint(0, 365))
        customer_id = f"CUST{idx:04d}"

        customers.append(
            {
                "id": customer_id,
                "age": age,
                "birth_date": birth_date,
                "loanstatus": random.choice(["active", "inactive", "pending"]),
                "full_name": full_name,
                "gender": gender,
                "NID": f"ET{idx:09d}",
                "loan_product_id": random.choice(loan_products),
                "phone": f"09{random.randint(10000000, 99999999)}",
                "tin_number": f"TIN{idx:09d}",
            }
        )

        addresses.append(
            {
                "id": f"ADDR{idx:04d}",
                "city": random.choice(cities),
                "customer_id": customer_id,
                "region": random.choice(regions),
                "subcity_zone": random.choice(subcities),
                "woreda": random.choice(woredas),
            }
        )

        # Businesses per customer
        for biz_idx in range(random.randint(1, 3)):
            initial_capital = random.randint(50_000, 500_000)
            annual_income = initial_capital * random.uniform(1.5, 4.0)
            annual_profit = annual_income * random.uniform(0.15, 0.35)
            businesses.append(
                {
                    "id": f"BUS{idx:04d}{biz_idx}",
                    "annual_income": round(annual_income, 2),
                    "annual_profit": round(annual_profit, 2),
                    "business_name": f"{random.choice(last_names)} Trading PLC",
                    "business_registered_date": now - timedelta(days=random.randint(400, 4000)),
                    "current_capital": round(initial_capital + annual_profit, 2),
                    "customer_id": customer_id,
                    "initial_capital": float(initial_capital),
                    "license_number": f"LIC{idx:04d}{biz_idx}",
                    "tin": f"TINB{idx:04d}{biz_idx}",
                }
            )

        # Loans per customer
        for loan_idx in range(random.randint(1, 2)):
            approval_date = now - timedelta(days=random.randint(60, 600))
            duration_months = random.choice([12, 18, 24, 36])
            disbursement_date = approval_date + timedelta(days=7)
            maturity_date = disbursement_date + \
                timedelta(days=duration_months * 30)
            principal = random.randint(50_000, 500_000)
            approved_amount = principal * random.uniform(1.0, 1.2)
            monthly = approved_amount / duration_months
            loan_id = f"LOAN{idx:04d}{loan_idx}"

            loans.append(
                {
                    "id": loan_id,
                    "approved_amount": round(approved_amount, 2),
                    "customer_id": customer_id,
                    "disbursement_date": disbursement_date,
                    "duration": f"{duration_months} months",
                    "loan_approval_date": approval_date,
                    "maturity_date": maturity_date,
                    "monthly_repayment_amount": round(monthly, 2),
                    "principal": float(principal),
                    "status": random.choice(loan_statuses),
                    "total_paid_amount": round(monthly * random.randint(1, duration_months), 2),
                    "credit_score": round(random.uniform(550, 820), 2),
                }
            )

            # Payments per loan
            for pay_idx in range(random.randint(2, 5)):
                payments.append(
                    {
                        "id": f"PAY{idx:04d}{loan_idx}{pay_idx}",
                        "repayment_date": disbursement_date + timedelta(days=30 * (pay_idx + 1)),
                        "loan_id": loan_id,
                        "paid_amount": round(monthly, 2),
                        "payment_id": f"PMT{idx:04d}{loan_idx}{pay_idx}",
                        "principal_amount": round(principal / duration_months, 2),
                        "repayment_status": random.choice([True, False]),
                    }
                )

    blacklist_entries = [
        {
            "id": f"BLK{i:03d}",
            "full_name": f"{random.choice(first_names)} {random.choice(last_names)}",
            "phone": f"09{random.randint(10000000, 99999999)}",
            "reason": random.choice(
                [
                    "Loan default",
                    "Fraudulent documents",
                    "Multiple unpaid loans",
                    "Regulatory violation",
                ]
            ),
            "tin": f"TINBLK{i:05d}",
            "NID": f"ETBLK{i:09d}",
        }
        for i in range(1, 11)
    ]

    if customers:
        conn.execute(customer_table.insert(), customers)
    if addresses:
        conn.execute(address_table.insert(), addresses)
    if businesses:
        conn.execute(business_table.insert(), businesses)
    if loans:
        conn.execute(loan_table.insert(), loans)
    if payments:
        conn.execute(payment_table.insert(), payments)
    if blacklist_entries:
        conn.execute(blacklist_table.insert(), blacklist_entries)


def upgrade():
    _create_customer_tables()
    _seed_customer_tables()


def downgrade():
    op.drop_table("BlackListedCustomer")
    op.drop_table("CustomerAddress")
    op.drop_table("LoanPayment")
    op.drop_table("CustomerLoan")
    op.drop_table("CustomerBusiness")
    op.drop_table("Customer")
