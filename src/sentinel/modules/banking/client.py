from collections.abc import Generator
from contextlib import contextmanager
from datetime import datetime
from typing import Protocol
from uuid import UUID

import httpx
from pydantic import TypeAdapter, ValidationError

from sentinel.modules.banking.contracts import (
    Account,
    Customer,
    SpendingSummary,
    Transaction,
    TransactionPage,
)


class BankingError(Exception):
    def __init__(
        self,
        code: str,
        status: int | None = None,
    ):
        self.code = code
        self.status = status

        super().__init__(code)


class BankingGateway(Protocol):
    def me(self) -> Customer: ...

    def accounts(self) -> list[Account]: ...

    def transaction(
        self,
        transaction_id: UUID,
    ) -> Transaction: ...

    def transactions(
        self,
        start: datetime,
        end: datetime,
        category: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> TransactionPage: ...

    def summary(
        self,
        start: datetime,
        end: datetime,
        category: str | None = None,
    ) -> SpendingSummary: ...


def period_params(start, end, category):
    params = {
        "start": start.isoformat(),
        "end": end.isoformat(),
    }

    if category is not None:
        params["category"] = category

    return params


class NovaBankingClient:
    def __init__(self, http: httpx.Client):
        self.http = http

    def _get(self, path, response_type, params=None):
        try:
            response = self.http.get(
                "/api/v1" + path,
                params=params,
            )

        except httpx.TimeoutException:
            raise BankingError("timeout") from None

        except httpx.RequestError:
            raise BankingError("transport_error") from None

        if response.status_code != 200:
            code = {
                401: "unauthenticated",
                403: "forbidden",
                404: "not_found",
                422: "invalid_request",
                429: "throttled",
                502: "unavailable",
                503: "unavailable",
                504: "unavailable",
            }.get(
                response.status_code,
                "unexpected_status",
            )

            raise BankingError(
                code,
                response.status_code,
            )

        try:
            return TypeAdapter(response_type).validate_json(response.content)

        except ValidationError:
            raise BankingError("invalid_response", 200) from None

    def me(self):
        return self._get(
            "/customers/me",
            Customer,
        )

    def accounts(self):
        return self._get(
            "/accounts",
            list[Account],
        )

    def transaction(self, transaction_id: UUID):
        return self._get(
            f"/transactions/{transaction_id}",
            Transaction,
        )

    def transactions(
        self,
        start,
        end,
        category=None,
        limit=50,
        offset=0,
    ):
        params = period_params(start, end, category)

        params.update(
            limit=limit,
            offset=offset,
        )

        return self._get(
            "/transactions",
            TransactionPage,
            params,
        )

    def summary(self, start, end, category=None):
        return self._get(
            "/transactions/summary",
            SpendingSummary,
            period_params(start, end, category),
        )


@contextmanager
def open_nova_client(
    base_url: str,
    token: str,
) -> Generator[NovaBankingClient]:

    # Trusted configuration only.
    # Never a model-provided URL or credential.
    url = httpx.URL(base_url)

    if url.scheme != "https" and not (
        url.scheme == "http" and url.host in {"127.0.0.1", "localhost", "::1"}
    ):
        raise ValueError("HTTPS required outside loopback lab")

    with httpx.Client(
        base_url=base_url,
        headers={
            "Authorization": f"Bearer {token}",
        },
        timeout=httpx.Timeout(
            3.0,
            connect=1.0,
            pool=1.0,
        ),
        limits=httpx.Limits(
            max_connections=5,
            max_keepalive_connections=2,
        ),
        follow_redirects=False,
        trust_env=False,
    ) as http:
        yield NovaBankingClient(http)
