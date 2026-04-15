from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from app.api.router import api_router
from app.core.config import settings
from app.core.logging import configure_logging, get_logger
from app.db.session import init_db
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware


configure_logging(settings.log_level)
logger = get_logger().bind(app_name="platform", component="api")


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    await init_db()
    logger.info("api_started")
    yield


def create_app() -> FastAPI:
    app = FastAPI(title="Agent Platform API", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_origin],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(api_router, prefix=settings.api_prefix)

    return app


app = create_app()
