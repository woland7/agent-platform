from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel

from app.db.models import JobRecord


class JobState(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class JobResponse(BaseModel):
    job_id: str
    app_name: str
    status: JobState
    trigger: str
    created_at: str
    updated_at: str
    error: str | None = None
    matched_count: int | None = None
    result_id: int | None = None


def build_job_response(
    *,
    job_id: str,
    app_name: str,
    status: JobState,
    trigger: str,
    created_at: datetime,
    updated_at: datetime,
    error: str | None = None,
    matched_count: int | None = None,
    result_id: int | None = None,
) -> JobResponse:
    return JobResponse(
        job_id=job_id,
        app_name=app_name,
        status=status,
        trigger=trigger,
        created_at=created_at.isoformat(),
        updated_at=updated_at.isoformat(),
        error=error,
        matched_count=matched_count,
        result_id=result_id,
    )


def serialize_job_record(record: JobRecord) -> JobResponse:
    return build_job_response(
        job_id=record.id,
        app_name=record.app_name,
        status=JobState(record.status),
        trigger=record.trigger,
        created_at=record.created_at,
        updated_at=record.updated_at,
        error=record.error,
        matched_count=record.matched_count,
        result_id=record.result_id,
    )
