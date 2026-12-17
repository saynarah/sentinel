from datetime import UTC, datetime, timedelta
from decimal import Decimal
from random import Random
from uuid import UUID, uuid5

FIXTURE_VERSION = "nova-v1"

NAMESPACE = UUID("b4d43d31-9bc2-4f04-992d-f68edfb28236")

CENT = Decimal("0.01")
MAX_AMOUNT = Decimal("9999999999999999.99")


def money(value: str) -> Decimal:
    amount = Decimal(value)

    if not amount.is_finite():
        raise ValueError("Amount must be finite")

    if amount <= 0 or amount > MAX_AMOUNT:
        raise ValueError("Amount outside permitted range")

    if amount != amount.quantize(CENT):
        raise ValueError("Fractional cents are not allowed")

    return amount.quantize(CENT)


def stable_id(key: str) -> UUID:
    return uuid5(
        NAMESPACE,
        f"{FIXTURE_VERSION}:{key}",
    )


def transaction_row(
    key: str,
    account_id: UUID,
    amount: str,
    direction: str,
    category: str,
    channel: str,
    description: str,
    occurred_at: datetime,
    status: str = "POSTED",
) -> dict:
    posted_at = occurred_at + timedelta(minutes=1) if status == "POSTED" else None

    return {
        "id": stable_id(f"transaction:{key}"),
        "account_id": account_id,
        "amount": money(amount),
        "direction": direction,
        "status": status,
        "category": category,
        "channel": channel,
        "description": description,
        "occurred_at": occurred_at,
        "posted_at": posted_at,
    }


def build_fixture() -> tuple[list[dict], list[dict], list[dict]]:
    rng = Random(2201)

    profiles = [
        ("mariana", "Mariana Demo", "Fortaleza", "4200.00"),
        ("rafael", "Rafael Demo", "Recife", "3100.00"),
        ("camila", "Camila Demo", "São Paulo", "6500.00"),
        ("lucas", "Lucas Demo", "Curitiba", "5200.00"),
    ]

    customers = []
    accounts = []
    transactions = []

    for key, name, city, salary in profiles:
        customer_id = stable_id(f"customer:{key}")

        customers.append(
            {
                "id": customer_id,
                "display_name": name,
                "city": city,
            }
        )

        account_id = stable_id(f"account:{key}:checking")

        accounts.append(
            {
                "id": account_id,
                "customer_id": customer_id,
                "account_type": "CHECKING",
                "currency": "BRL",
            }
        )

        for month in (9, 10, 11):
            groceries = (
                "120.40"
                if key == "mariana" and month == 11
                else str(Decimal(rng.randint(8000, 25000)) / 100)
            )

            transport = str(Decimal(rng.randint(1500, 6000)) / 100)

            routine = [
                (
                    1,
                    salary,
                    "CREDIT",
                    "SALARY",
                    "TRANSFER",
                    "Monthly salary",
                ),
                (
                    5,
                    groceries,
                    "DEBIT",
                    "GROCERIES",
                    "CARD",
                    "Supermarket purchase",
                ),
                (
                    10,
                    transport,
                    "DEBIT",
                    "TRANSPORT",
                    "PIX",
                    "Transport payment",
                ),
                (
                    15,
                    "180.00",
                    "DEBIT",
                    "UTILITIES",
                    "BOLETO",
                    "Utility bill",
                ),
                (
                    20,
                    "65.00",
                    "DEBIT",
                    "DINING",
                    "CARD",
                    "Restaurant purchase",
                ),
            ]

            for day, amount, direction, category, channel, desc in routine:
                transactions.append(
                    transaction_row(
                        key=f"{key}:{month}:{day}",
                        account_id=account_id,
                        amount=amount,
                        direction=direction,
                        category=category,
                        channel=channel,
                        description=desc,
                        occurred_at=datetime(
                            2026,
                            month,
                            day,
                            12,
                            tzinfo=UTC,
                        ),
                    )
                )

    accounts.append(
        {
            "id": stable_id("account:mariana:savings"),
            "customer_id": stable_id("customer:mariana"),
            "account_type": "SAVINGS",
            "currency": "BRL",
        }
    )

    mariana = stable_id("account:mariana:checking")
    rafael = stable_id("account:rafael:checking")
    camila = stable_id("account:camila:checking")

    scenario_time = datetime(
        2026,
        11,
        25,
        14,
        tzinfo=UTC,
    )

    scenarios = [
        transaction_row(
            "extra-groceries",
            mariana,
            "205.00",
            "DEBIT",
            "GROCERIES",
            "CARD",
            "Supermarket purchase",
            scenario_time,
        ),
        transaction_row(
            "unusual-pix",
            camila,
            "2400.00",
            "DEBIT",
            "TRANSFER",
            "PIX",
            "Pix transfer",
            scenario_time,
        ),
        transaction_row(
            "ambiguous-a",
            mariana,
            "89.90",
            "DEBIT",
            "SHOPPING",
            "CARD",
            "Online purchase",
            scenario_time,
        ),
        transaction_row(
            "ambiguous-b",
            mariana,
            "89.90",
            "DEBIT",
            "SHOPPING",
            "CARD",
            "Online purchase",
            scenario_time,
        ),
        transaction_row(
            "cross-customer",
            rafael,
            "89.90",
            "DEBIT",
            "SHOPPING",
            "CARD",
            "Online purchase",
            scenario_time,
        ),
        transaction_row(
            "pending-groceries",
            mariana,
            "50.00",
            "DEBIT",
            "GROCERIES",
            "CARD",
            "Supermarket purchase",
            scenario_time,
            status="PENDING",
        ),
        transaction_row(
            "failed-groceries",
            mariana,
            "70.00",
            "DEBIT",
            "GROCERIES",
            "CARD",
            "Supermarket purchase",
            scenario_time,
            status="FAILED",
        ),
        transaction_row(
            "grocery-refund",
            mariana,
            "20.00",
            "CREDIT",
            "GROCERIES",
            "CARD",
            "Purchase refund",
            scenario_time,
        ),
        transaction_row(
            "month-boundary",
            mariana,
            "10.00",
            "DEBIT",
            "GROCERIES",
            "CARD",
            "Supermarket purchase",
            datetime(
                2026,
                12,
                1,
                2,
                29,
                tzinfo=UTC,
            ),
        ),
    ]

    transactions.extend(scenarios)

    return customers, accounts, transactions
