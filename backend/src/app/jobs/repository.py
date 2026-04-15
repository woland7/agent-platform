from __future__ import annotations

from datetime import datetime, timezone

from app.db.models import JobRecord
from app.db.session import SessionLocal
from app.jobs.schemas import JobResponse, JobState, serialize_job_record


class JobsRepository:
    async def create_job(self, *, job_id: str, app_name: str, trigger: str) -> JobResponse:
        now = datetime.now(timezone.utc)
        async with SessionLocal() as session:
            record = JobRecord(
                id=job_id,
                app_name=app_name,
                status=JobState.QUEUED.value,
                trigger=trigger,
                created_at=now,
                updated_at=now,
            )
            session.add(record)
            await session.commit()
            await session.refresh(record)
            return serialize_job_record(record)

    async def update_job_status(
        self,
        *,
        job_id: str,
        status: JobState,
        trigger: str | None = None,
        error: str | None = None,
        matched_count: int | None = None,
        result_id: int | None = None,
    ) -> JobResponse | None:
        async with SessionLocal() as session:
            record = await session.get(JobRecord, job_id)
            if record is None:
                return None
            record.status = status.value
            if trigger is not None:
                record.trigger = trigger
            record.error = error
            record.matched_count = matched_count
            if result_id is not None:
                record.result_id = result_id
            record.updated_at = datetime.now(timezone.utc)
            await session.commit()
            await session.refresh(record)
            return serialize_job_record(record)

    async def get_job(self, job_id: str) -> JobResponse | None:
        async with SessionLocal() as session:
            record = await session.get(JobRecord, job_id)
            if record is None:
                return None
            return serialize_job_record(record)
