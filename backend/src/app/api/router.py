from app.apps.flights.router import router as flights_router
from app.apps.trains.router import router as trains_router
from app.apps.telegram_deals.router import router as telegram_deals_router
from app.jobs.router import router as jobs_router
from app.routes import health_router
from fastapi import APIRouter


api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(jobs_router, prefix="/jobs", tags=["jobs"])
api_router.include_router(
    telegram_deals_router,
    prefix="/telegram-deals",
    tags=["telegram-deals"],
)
api_router.include_router(
    flights_router,
    prefix="/flights",
    tags=["flights"],
)
api_router.include_router(
    trains_router,
    prefix="/trains",
    tags=["trains"],
)
