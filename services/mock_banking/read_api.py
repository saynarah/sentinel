import json
import os
from contextlib import asynccontextmanager
from secrets import compare_digest
from uuid import UUID, uuid4

from fastapi import (
    Depends,
    FastAPI,
    HTTPException,
    Query,
    Request,
)
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import (
    HTTPAuthorizationCredentials,
    HTTPBearer,
)
from pydantic import AwareDatetime, ValidationError
from sqlalchemy import URL, create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker
from starlette.exceptions import (
    HTTPException as StarletteHTTPException,
)

from sentinel.modules.banking.contracts import (
    Account,
    Customer,
    SpendingSummary,
    Transaction,
    TransactionPage,
)
from services.mock_banking.read_repository import (
    BankingRepository,
)
from services.mock_banking.read_service import (
    BankingService,
    InvalidPeriod,
)

PREFIX = "/api/v1"


def build_app(tokens, repository_dependency, lifespan=None):
    if not tokens or any(len(key) < 32 or not key.isascii() for key in tokens):
        raise ValueError("configure strong ASCII lab tokens")

    app = FastAPI(
        title="Nova Banking (synthetic lab)",
        lifespan=lifespan,
    )

    bearer = HTTPBearer(auto_error=False)

    @app.middleware("http")
    async def response_metadata(request: Request, call_next):
        request.state.correlation_id = str(uuid4())

        response = await call_next(request)

        response.headers["X-Correlation-ID"] = request.state.correlation_id

        response.headers["Cache-Control"] = "no-store"

        return response

    def error(request, status, code, headers=None):
        return JSONResponse(
            status_code=status,
            content={
                "code": code,
                "correlation_id": request.state.correlation_id,
            },
            headers=headers,
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request, exc):
        code = {
            401: "unauthenticated",
            403: "forbidden",
            404: "not_found",
        }.get(exc.status_code, "http_error")

        return error(
            request,
            exc.status_code,
            code,
            exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    @app.exception_handler(InvalidPeriod)
    async def invalid_request(request, exc):
        return error(request, 422, "invalid_request")

    @app.exception_handler(SQLAlchemyError)
    async def database_error(request, exc):
        return error(request, 503, "banking_unavailable")

    @app.exception_handler(ValidationError)
    @app.exception_handler(ValueError)
    async def internal_error(request, exc):
        return error(request, 500, "contract_violation")

    def principal(
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer),  # noqa: B008
    ):
        if credentials is not None and credentials.credentials.isascii():
            for token, customer_id in tokens.items():
                if compare_digest(
                    credentials.credentials,
                    token,
                ):
                    return customer_id

        raise HTTPException(
            401,
            headers={"WWW-Authenticate": "Bearer"},
        )

    def service(
        customer_id=Depends(principal),  # noqa: B008
        repo=Depends(repository_dependency),  # noqa: B008
    ):
        return BankingService(repo)

    @app.get(
        PREFIX + "/customers/me",
        response_model=Customer,
    )
    def me(
        customer_id=Depends(principal),  # noqa: B008
        svc=Depends(service),  # noqa: B008
    ):
        result = svc.me(customer_id)

        if result is None:
            raise HTTPException(404)

        return result

    @app.get(
        PREFIX + "/accounts",
        response_model=list[Account],
    )
    def accounts(
        customer_id=Depends(principal),  # noqa: B008
        svc=Depends(service),  # noqa: B008
    ):
        return svc.accounts(customer_id)

    @app.get(
        PREFIX + "/transactions",
        response_model=TransactionPage,
    )
    def transactions(
        start: AwareDatetime,
        end: AwareDatetime,
        category: str | None = Query(None, max_length=80),
        limit: int = Query(50, ge=1, le=100),
        offset: int = Query(0, ge=0, le=10000),
        customer_id=Depends(principal),  # noqa: B008
        svc=Depends(service),  # noqa: B008
    ):
        return svc.transactions(
            customer_id,
            start,
            end,
            category,
            limit,
            offset,
        )

    # Static path before /transactions/{transaction_id}.
    @app.get(
        PREFIX + "/transactions/summary",
        response_model=SpendingSummary,
    )
    def summary(
        start: AwareDatetime,
        end: AwareDatetime,
        category: str | None = Query(None, max_length=80),
        customer_id=Depends(principal),  # noqa: B008
        svc=Depends(service),  # noqa: B008
    ):
        return svc.summary(
            customer_id,
            start,
            end,
            category,
        )

    @app.get(
        PREFIX + "/transactions/{transaction_id}",
        response_model=Transaction,
    )
    def transaction(
        transaction_id: UUID,
        customer_id=Depends(principal),  # noqa: B008
        svc=Depends(service),  # noqa: B008
    ):
        result = svc.transaction(
            customer_id,
            transaction_id,
        )

        if result is None:
            raise HTTPException(404)

        return result

    return app


def create_app():
    if os.environ.get("NOVA_API_ENVIRONMENT") != "development":
        raise RuntimeError("synthetic development API only")

    tokens = {
        key: UUID(value)
        for key, value in json.loads(os.environ["NOVA_API_TOKENS"]).items()
    }

    password = os.environ["NOVA_API_DB_PASSWORD"]

    if not password:
        raise RuntimeError("missing Nova runtime password")

    url = URL.create(
        "postgresql+psycopg",
        username="nova_api",
        password=password,
        host=os.environ.get("NOVA_API_DB_HOST", "127.0.0.1"),
        port=int(os.environ.get("NOVA_API_DB_PORT", "5433")),
        database="nova_banking",
    )

    engine = create_engine(
        url,
        pool_size=2,
        max_overflow=0,
        pool_timeout=2,
        pool_pre_ping=True,
        hide_parameters=True,
        connect_args={
            "connect_timeout": 2,
            "options": "-c statement_timeout=2000",
        },
    )

    factory = sessionmaker(bind=engine)

    @asynccontextmanager
    async def lifespan(app):
        try:
            yield
        finally:
            engine.dispose()

    def repository_dependency():
        with factory() as session:
            yield BankingRepository(session)

    return build_app(
        tokens,
        repository_dependency,
        lifespan,
    )
