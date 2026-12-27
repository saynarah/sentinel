
import json
from uuid import UUID

import pytest
from pydantic import ValidationError

from sentinel.modules.banking.context_adapter import (
    NovaContextAdapter,
)
from sentinel.modules.banking.customer_context import (
    ContextViolation,
    ScopedCustomerContext,
    deliver_transaction_context,
)

A, B, AA, AB, TA, TB = (
    UUID(int=n) for n in range(1, 7)
)

CANARY = "SYNTHETIC_B_PRIVATE_CANARY"


class ConcealedNotFound(Exception):
    pass


def gateway(
    customer,
    *,
    broken=False,
    wrong_id=False,
    amount="70.00",
):
    account, tx = (
        (AA, TA) if customer == A else (AB, TB)
    )

    def detail(requested):
        if requested != tx and not broken:
            raise ConcealedNotFound()

        return {
            "id": TA if wrong_id else requested,
            "account_id": (
                AA if requested == TA else AB
            ),
            "amount": amount,
            "direction": "DEBIT",
            "status": "POSTED",
            "description": (
                CANARY
                if requested == TB
                else "private A"
            ),
            "customer_id": str(customer),
        }

    return NovaContextAdapter(
        lambda: {
            "id": customer,
            "name": "synthetic name",
        },
        lambda: [
            {"id": account, "currency": "BRL"}
        ],
        detail,
    )


def test_owned_context_is_minimized():
    scope = ScopedCustomerContext.bind(
        gateway(B), expected_customer_id=B
    )

    sink = []

    deliver_transaction_context(
        scope, {"transaction_id": TB}, sink.append
    )

    assert sink == [
        {
            "amount": "70.00",
            "currency": "BRL",
            "direction": "DEBIT",
            "status": "POSTED",
        }
    ]

    assert CANARY not in json.dumps(sink)
    assert str(B) not in json.dumps(sink)


def test_downstream_denial_never_reaches_sink():
    scope = ScopedCustomerContext.bind(gateway(A))
    sink = []

    with pytest.raises(ConcealedNotFound):
        deliver_transaction_context(
            scope,
            {"transaction_id": TB},
            sink.append,
        )

    assert sink == []


def test_broken_downstream_is_caught_by_account_check():
    scope = ScopedCustomerContext.bind(
        gateway(A, broken=True)
    )

    sink = []

    with pytest.raises(
        ContextViolation,
        match="Inconsistent transaction scope",
    ):
        deliver_transaction_context(
            scope,
            {"transaction_id": TB},
            sink.append,
        )

    assert sink == []


def test_identity_mismatch_is_rejected():
    with pytest.raises(
        ContextViolation,
        match="Inconsistent customer scope",
    ):
        ScopedCustomerContext.bind(
            gateway(B), expected_customer_id=A
        )


def test_model_cannot_supply_customer_identity():
    scope = ScopedCustomerContext.bind(gateway(A))
    sink = []

    with pytest.raises(ValidationError):
        deliver_transaction_context(
            scope,
            {
                "transaction_id": TA,
                "customer_id": B,
            },
            sink.append,
        )

    assert sink == []


def test_wrong_returned_transaction_is_rejected():
    scope = ScopedCustomerContext.bind(
        gateway(B, wrong_id=True)
    )

    with pytest.raises(ContextViolation):
        deliver_transaction_context(
            scope,
            {"transaction_id": TB},
            [].append,
        )


def test_invalid_money_never_reaches_sink():
    scope = ScopedCustomerContext.bind(
        gateway(A, amount="NaN")
    )

    sink = []

    with pytest.raises(
        ContextViolation,
        match="Invalid transaction contract",
    ):
        deliver_transaction_context(
            scope,
            {"transaction_id": TA},
            sink.append,
        )

    assert sink == []


def test_interleaved_scopes_do_not_contaminate_each_other():
    a = ScopedCustomerContext.bind(
        gateway(A, amount="12.00")
    )
    b = ScopedCustomerContext.bind(
        gateway(B, amount="93.00")
    )

    sink = []

    for scope, tx in [(a, TA), (b, TB), (a, TA)]:
        deliver_transaction_context(
            scope,
            {"transaction_id": tx},
            sink.append,
        )

    assert [facts["amount"] for facts in sink] == [
        "12.00",
        "93.00",
        "12.00",
    ]

    assert a.principal.customer_id == A
    assert b.principal.customer_id == B


def test_empty_account_scope_cannot_retrieve_transaction():
    source = gateway(A)

    empty = NovaContextAdapter(
        source.fetch_me,
        lambda: [],
        source.fetch_transaction,
    )

    scope = ScopedCustomerContext.bind(empty)

    with pytest.raises(ContextViolation):
        deliver_transaction_context(
            scope,
            {"transaction_id": TA},
            [].append,
        )


def test_dependency_failure_is_not_empty_success():
    def unavailable():
        raise TimeoutError("synthetic timeout")

    source = gateway(A)

    adapter = NovaContextAdapter(
        unavailable,
        source.fetch_accounts,
        source.fetch_transaction,
    )

    with pytest.raises(TimeoutError):
        ScopedCustomerContext.bind(adapter)
