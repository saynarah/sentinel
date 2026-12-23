import os
from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

import pytest

from sentinel.modules.banking.client import (
    BankingError,
    open_nova_client,
)

pytestmark = pytest.mark.skipif(
    os.environ.get("NOVA_RUN_LIVE_TESTS") != "1",
    reason="local Nova live test opt-in",
)


def test_live_scope_and_metrics():
    start = datetime.fromisoformat(os.environ["NOVA_TEST_START"])

    end = datetime.fromisoformat(os.environ["NOVA_TEST_END"])

    tx_b = UUID(os.environ["NOVA_TEST_TX_B"])

    base = "http://127.0.0.1:8001"

    with (
        open_nova_client(base, os.environ["NOVA_TOKEN_A"]) as a,
        open_nova_client(base, os.environ["NOVA_TOKEN_B"]) as b,
    ):
        assert a.me().id == UUID(os.environ["NOVA_CUSTOMER_A"])

        assert b.me().id == UUID(os.environ["NOVA_CUSTOMER_B"])

        assert a.me().id != b.me().id

        # Positive control: B owns the selected transaction.
        own_b = b.transaction(tx_b)

        assert own_b.id == tx_b

        assert own_b.account_id in {item.id for item in b.accounts()}

        # Cross-customer and nonexistent-resource negatives.
        for target in (tx_b, uuid4()):
            with pytest.raises(
                BankingError,
                match="not_found",
            ) as failure:
                a.transaction(target)

            assert failure.value.status == 404

        account_ids = {item.id for item in a.accounts()}

        assert account_ids

        # Traverse A's posted transactions.
        items = []
        offset = 0

        for _ in range(100):
            page = a.transactions(
                start,
                end,
                limit=2,
                offset=offset,
            )

            items.extend(page.items)

            if page.next_offset is None:
                break

            assert page.next_offset > offset
            offset = page.next_offset

        else:
            pytest.fail("pagination did not terminate")

        assert len(items) > 2, "choose populated fixture window for A"

        assert len({item.id for item in items}) == len(items)

        assert all(
            item.account_id in account_ids
            and item.status == "POSTED"
            and item.posted_at is not None
            and start <= item.posted_at < end
            for item in items
        )

        order = [(item.posted_at, item.id) for item in items]

        assert order == sorted(
            order,
            reverse=True,
        )

        # Independently reconcile page and summary totals.
        debits = sum(
            (item.amount for item in items if item.direction == "DEBIT"),
            Decimal(0),
        )

        credits = [item for item in items if item.direction == "CREDIT"]

        value = a.summary(start, end)

        assert value.posted_count == len(items)

        assert value.gross_posted_spending == debits

        assert value.net_posted_movement == (
            sum(
                (item.amount for item in credits),
                Decimal(0),
            )
            - debits
        )

        if any(item.is_refund is None for item in credits):
            assert value.refund_adjusted_spending is None

        else:
            refunds = sum(
                (item.amount for item in credits if item.is_refund),
                Decimal(0),
            )

            assert value.refund_adjusted_spending == debits - refunds
