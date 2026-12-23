from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

import httpx
import pytest
from fastapi.testclient import TestClient

from sentinel.modules.banking.client import (
    BankingError,
    NovaBankingClient,
)
from services.mock_banking.read_api import build_app

A, B, ACCOUNT, TX = (UUID(int=i) for i in range(1, 5))

START = datetime(2026, 1, 1, tzinfo=UTC)
END = datetime(2026, 2, 1, tzinfo=UTC)

TOKENS = {
    "a" * 32: A,
    "b" * 32: B,
}


class FakeRepository:
    def customer(self, customer_id):
        return {"id": customer_id}

    def accounts(self, customer_id):
        return [{"id": ACCOUNT, "currency": "BRL"}] if customer_id == A else []

    def transaction(self, customer_id, transaction_id):
        if customer_id != A or transaction_id != TX:
            return None

        return dict(
            id=TX,
            account_id=ACCOUNT,
            currency="BRL",
            amount=Decimal("80.00"),
            direction="DEBIT",
            status="POSTED",
            category="groceries",
            posted_at=START,
            is_refund=False,
        )

    def transactions(
        self,
        customer_id,
        start,
        end,
        category,
        limit,
        offset,
    ):
        row = self.transaction(customer_id, TX)

        return [row] if row is not None and offset == 0 else []

    def totals(self, customer_id, start, end, category):
        assert customer_id == A

        return dict(
            debits=Decimal("120.00"),
            credits=Decimal("2015.00"),
            refunds=Decimal("15.00"),
            unknown_refunds=0,
            posted_count=4,
        )


@pytest.fixture
def http():
    with TestClient(build_app(TOKENS, lambda: FakeRepository())) as client:
        yield client


def test_auth_and_scope(http):
    assert http.get("/api/v1/accounts").status_code == 401

    http.headers["Authorization"] = "Bearer " + "b" * 32

    assert http.get("/api/v1/accounts").json() == []

    response = http.get(f"/api/v1/transactions/{TX}")

    assert response.status_code == 404
    assert response.json()["code"] == "not_found"
    assert response.headers["Cache-Control"] == "no-store"

    http.headers["Authorization"] = "Bearer " + "a" * 32

    assert NovaBankingClient(http).transaction(TX).amount == Decimal("80.00")


def test_summary_and_period(http):
    http.headers["Authorization"] = "Bearer " + "a" * 32

    sdk = NovaBankingClient(http)

    value = sdk.summary(START, END)

    assert value.gross_posted_spending == Decimal("120.00")

    assert value.refund_adjusted_spending == Decimal("105.00")

    assert value.net_posted_movement == Decimal("1895.00")

    raw = http.get(
        "/api/v1/transactions/summary",
        params={
            "start": START.isoformat(),
            "end": END.isoformat(),
        },
    )

    assert isinstance(
        raw.json()["gross_posted_spending"],
        str,
    )

    with pytest.raises(
        BankingError,
        match="invalid_request",
    ):
        sdk.summary(END, START)


def test_unknown_refunds():
    from services.mock_banking.read_service import (
        BankingService,
    )

    class UnknownRefundRepository(FakeRepository):
        def totals(self, *args):
            return {
                **super().totals(*args),
                "unknown_refunds": 1,
            }

    value = BankingService(UnknownRefundRepository()).summary(A, START, END, None)

    assert value.refund_adjusted_spending is None
    assert value.eligible_posted_refunds is None

    assert value.net_posted_movement == Decimal("1895.00")


@pytest.mark.parametrize(
    "status,code",
    [
        (403, "forbidden"),
        (503, "unavailable"),
        (429, "throttled"),
        (302, "unexpected_status"),
    ],
)
def test_sdk_status(status, code):
    transport = httpx.MockTransport(lambda request: httpx.Response(status))

    with httpx.Client(
        transport=transport,
        base_url="http://testserver",
    ) as client:
        with pytest.raises(BankingError, match=code):
            NovaBankingClient(client).me()


def test_timeout():
    def fail(request):
        raise httpx.ReadTimeout(
            "simulated",
            request=request,
        )

    with httpx.Client(
        transport=httpx.MockTransport(fail),
        base_url="http://testserver",
    ) as client:
        with pytest.raises(
            BankingError,
            match="timeout",
        ):
            NovaBankingClient(client).me()


def test_numeric_money_rejected(http):
    http.headers["Authorization"] = "Bearer " + "a" * 32

    payload = http.get(f"/api/v1/transactions/{TX}").json()

    # Simulate an incompatible corporate API change.
    payload["amount"] = 80.0

    transport = httpx.MockTransport(
        lambda request: httpx.Response(
            200,
            json=payload,
        )
    )

    with httpx.Client(
        transport=transport,
        base_url="http://testserver",
    ) as client:
        with pytest.raises(
            BankingError,
            match="invalid_response",
        ):
            NovaBankingClient(client).transaction(TX)
