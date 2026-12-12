import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from sentinel.api.routers.health import router
from sentinel.core.config import Settings
from sentinel.core.logging import configure_logging

logger = logging.getLogger(__name__)


def create_app(
    settings: Settings | None = None,
) -> FastAPI:
    config = settings or Settings()

    @asynccontextmanager
    async def lifespan(
        app: FastAPI,
    ) -> AsyncIterator[None]:
        configure_logging(config.log_level)
        logger.info("sentinel.started")
        yield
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
