import os
from uuid import UUID

from sentinel.modules.banking.client import (
    open_nova_client,
)
from sentinel.modules.banking.context_adapter import (
    NovaContextAdapter,
)
from sentinel.modules.banking.customer_context import (
    ScopedCustomerContext,
    deliver_transaction_context,
)

base = "http://127.0.0.1:8001"

tx_b = UUID(os.environ["NOVA_TEST_TX_B"])

sink = []

with open_nova_client(
    base_url=base,
    token=os.environ["NOVA_TOKEN_B"],
) as sdk:

    adapter = NovaContextAdapter(
        fetch_me=sdk.me,
        fetch_accounts=sdk.accounts,
        fetch_transaction=sdk.transaction,
    )

    scope = ScopedCustomerContext.bind(
        adapter,
        expected_customer_id=UUID(
            os.environ["NOVA_CUSTOMER_B"]
        ),
    )

    deliver_transaction_context(
        scope,
        {"transaction_id": tx_b},
        sink.append,
    )

    print(len(sink), sorted(sink[0]))