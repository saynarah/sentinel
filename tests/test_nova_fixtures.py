from collections import Counter
from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest

from services.mock_banking.fixtures import (
    build_fixture,
    money,
    stable_id,
)


def test_fixture_is_reproducible():
    assert build_fixture() == build_fixture()


def test_fixture_counts():
    customers, accounts, transactions = build_fixture()

    assert len(customers) == 4
    assert len(accounts) == 5
    assert len(transactions) == 69


def test_fixture_identifiers_are_unique():
    groups = build_fixture()

    for rows in groups:
        identifiers = [row["id"] for row in rows]

    assert len(identifiers) == len(set(identifiers))


def test_fixture_references_are_valid():
    customers, accounts, transactions = build_fixture()

    customer_ids = {row["id"] for row in customers}

    account_ids = {row["id"] for row in accounts}

    assert all(row["customer_id"] in customer_ids for row in accounts)

    assert all(row["account_id"] in account_ids for row in transactions)


def test_money_accepts_exact_decimal():
    assert money("120.40") == Decimal("120.40")


@pytest.mark.parametrize(
    "value",
    [
        "0",
        "-1.00",
        "10.005",
        "NaN",
        "Infinity",
        "10000000000000000.00",
    ],
)
def test_money_rejects_invalid_amounts(value):
    with pytest.raises(ValueError):
        money(value)


def test_transaction_status_counts():
    _, _, transactions = build_fixture()

    counts = Counter(row["status"] for row in transactions)

    assert counts == {
        "POSTED": 67,
        "PENDING": 1,
        "FAILED": 1,
    }


def test_mariana_november_groceries():
    _, accounts, transactions = build_fixture()

    customer_id = stable_id("customer:mariana")

    account_ids = {row["id"] for row in accounts if row["customer_id"] == customer_id}

    zone = ZoneInfo("America/Fortaleza")

    start = datetime(
        2026,
        11,
        1,
        tzinfo=zone,
    )

    end = datetime(
        2026,
        12,
        1,
        tzinfo=zone,
    )

    result = sum(
        (
            row["amount"]
            for row in transactions
            if row["account_id"] in account_ids
            and row["status"] == "POSTED"
            and row["direction"] == "DEBIT"
            and row["category"] == "GROCERIES"
            and start <= row["posted_at"] < end
        ),
        Decimal("0.00"),
    )

    assert result == Decimal("335.40")


def test_savings_account_has_no_transactions():
    _, _, transactions = build_fixture()

    savings_id = stable_id("account:mariana:savings")

    assert not any(row["account_id"] == savings_id for row in transactions)
