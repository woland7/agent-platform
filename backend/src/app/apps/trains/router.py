from __future__ import annotations

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse

from app.apps.trains.schemas import (
    TrainSearchPendingResponse,
    TrainSearchResultPayload,
    TrainSearchRunRequest,
    TriggerTrainSearchResponse,
)
from app.apps.trains.service import TrainsService
from app.jobs.schemas import JobState


router = APIRouter()
service = TrainsService()


@router.post("/runs", response_model=TriggerTrainSearchResponse)
async def trigger_run(request: TrainSearchRunRequest) -> dict:
    return (await service.enqueue_run(request)).model_dump(mode="json")


@router.get("/results/{job_id}", response_model=TrainSearchResultPayload | TrainSearchPendingResponse)
async def get_result(job_id: str) -> dict | JSONResponse:
    payload = await service.get_result_or_status(job_id)
    if payload is None:
        raise HTTPException(status_code=404, detail="Train result not found")
    if isinstance(payload, TrainSearchPendingResponse):
        status_code = 202 if payload.status in {JobState.QUEUED, JobState.RUNNING} else 409
        return JSONResponse(status_code=status_code, content=payload.model_dump(mode="json"))
    return payload.model_dump(mode="json")
