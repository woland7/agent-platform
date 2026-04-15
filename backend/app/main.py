from app.api.router import api_router
from app.core.config import settings
from app.core.logging import configure_logging, get_logger
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware


configure_logging(settings.log_level)
logger = get_logger().bind(app_name="platform", component="api")


def create_app() -> FastAPI:
    app = FastAPI(title="Agent Platform API")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_origin],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(api_router, prefix=settings.api_prefix)

    @app.on_event("startup")
    async def startup_log() -> None:
        logger.info("api_started")

    return app


app = create_app()
