from app.core.logging import get_logger
from app.db.session import check_postgres
from app.db.state import get_redis
from fastapi import APIRouter


health_router = APIRouter()
logger = get_logger().bind(app_name="platform", component="health")


@health_router.get("/health")
async def health() -> dict:
    redis_ok = False
    redis_client = get_redis()
    try:
        redis_ok = bool(await redis_client.ping())
    except Exception:
        redis_ok = False
    postgres_ok = await check_postgres()
    logger.info("health_checked", redis_ok=redis_ok, postgres_ok=postgres_ok)
    return {
        "status": "ok" if redis_ok and postgres_ok else "degraded",
        "redis": redis_ok,
        "postgres": postgres_ok,
    }
