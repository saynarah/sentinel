import logging
from collections.abc import AsyncGenerator, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI

from sentinel.api.routers.health import router
from sentinel.core.config import Settings
from sentinel.core.logging import configure_logging
from sentinel.infrastructure.database.session import (
    build_engine,
    build_session_factory,
    database_ready,
)

logger = logging.getLogger(__name__)


def create_app(
    settings: Settings | None = None,
    readiness_probe: Callable[[], bool] | None = None,
) -> FastAPI:
    config = settings or Settings()

    @asynccontextmanager
    async def lifespan(
        app: FastAPI,
    ) -> AsyncGenerator[None]:
        configure_logging(config.log_level)

        engine = None

        if readiness_probe is None:
            engine = build_engine(config)

            app.state.session_factory = build_session_factory(engine)
            app.state.database_ready = lambda: database_ready(engine)

        else:
            app.state.database_ready = readiness_probe

        logger.info("sentinel.started")

        try:
            yield

        finally:
            if engine is not None:
                engine.dispose()

            logger.info("sentinel.stopped")

    application = FastAPI(
        title=config.app_name,
        version=config.app_version,
        lifespan=lifespan,
    )

    application.state.settings = config
    application.include_router(router)

    return application


app = create_app()
