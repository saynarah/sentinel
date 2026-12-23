import os
from uuid import UUID

from sentinel.modules.banking.client import open_nova_client

with open_nova_client(
    "http://127.0.0.1:8001",
    os.environ["NOVA_TOKEN_A"],
) as client:
    print(client.me().id == UUID(os.environ["NOVA_CUSTOMER_A"]))

    print(len(client.accounts()))
