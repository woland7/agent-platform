import pytest
from httpx import ASGITransport, AsyncClient
from app.jobs.schemas import JobResponse, JobState


@pytest.mark.asyncio
async def test_jobs_lookup_after_enqueue(fake_redis, monkeypatch):
    from app.main import create_app
    from app.apps.telegram_deals.schemas import TriggerRunResponse

    async def fake_enqueue_run():
        return TriggerRunResponse(job_id="job-123", status="queued")

    async def fake_get_job(job_id: str):
        assert job_id == "job-123"
        return JobResponse(
            job_id=job_id,
            app_name="telegram_deals",
            status=JobState.QUEUED,
            trigger="api",
            created_at="2026-04-07T00:00:00+00:00",
            updated_at="2026-04-07T00:00:00+00:00",
            error=None,
            matched_count=None,
            result_id=None,
        )

    monkeypatch.setattr("app.apps.telegram_deals.router.service.enqueue_run", fake_enqueue_run)
    monkeypatch.setattr("app.jobs.router.service.get_job", fake_get_job)

    async with AsyncClient(transport=ASGITransport(app=create_app()), base_url="http://test") as client:
        trigger_response = await client.post("/api/telegram-deals/runs")

        assert trigger_response.status_code == 200
        body = trigger_response.json()
        assert body == {"job_id": "job-123", "status": "queued", "app_name": "telegram_deals"}

        job_response = await client.get("/api/jobs/job-123")

        assert job_response.status_code == 200
        assert job_response.json()["status"] == JobState.QUEUED
        assert job_response.json()["app_name"] == "telegram_deals"
