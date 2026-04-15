from app.apps.telegram_deals.service import TelegramDealsService
from fastapi import APIRouter, HTTPException


router = APIRouter()
service = TelegramDealsService()


@router.get("/{job_id}")
async def get_job(job_id: str) -> dict:
    job = await service.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return job
