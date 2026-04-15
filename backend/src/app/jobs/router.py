from app.jobs.service import JobsService
from app.jobs.schemas import JobResponse
from fastapi import APIRouter, HTTPException


router = APIRouter()
service = JobsService()


@router.get("/{job_id}", response_model=JobResponse)
async def get_job(job_id: str) -> dict:
    job = await service.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return job.model_dump(mode="json")
