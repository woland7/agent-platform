import pytest
from httpx import ASGITransport, AsyncClient

from app.apps.telegram_deals.parser import build_telegram_message
from app.apps.telegram_deals.schemas import DealMatch, LatestResultsPayload
from app.jobs.schemas import JobResponse, JobState


@pytest.mark.asyncio
async def test_telegram_service_run_cycle_persists_result(fake_redis, monkeypatch):
    from app.apps.telegram_deals.service import TelegramDealsService

    class FakeRepository:
        def __init__(self):
            self.latest_payload = LatestResultsPayload(generated_at=None, matches=[], matched_count=0)
            self._config = type("Config", (), {"min_discount": 50})()

        async def get_latest_payload(self):
            return self.latest_payload

        async def create_result(self, result):
            payload = LatestResultsPayload(
                generated_at=result.generated_at.isoformat(),
                matches=[match.model_dump(mode="json") for match in result.matches],
                matched_count=len(result.matches),
            )
            self.latest_payload = payload
            return payload

    class FakeJobsRepository:
        def __init__(self):
            self.jobs = {}

        async def get_job(self, job_id):
            return self.jobs.get(job_id)

        async def create_job(self, *, job_id, trigger, app_name="telegram_deals"):
            job = JobResponse(
                job_id=job_id,
                app_name=app_name,
                status=JobState.QUEUED,
                trigger=trigger,
                created_at="2026-04-07T00:00:00+00:00",
                updated_at="2026-04-07T00:00:00+00:00",
                error=None,
                matched_count=None,
                result_id=None,
            )
            self.jobs[job_id] = job
            return job

        async def update_job_status(self, *, job_id, status, trigger=None, error=None, matched_count=None, result_id=None):
            existing = self.jobs[job_id]
            updated = existing.model_copy(
                update={
                    "status": status,
                    "trigger": trigger or existing.trigger,
                    "error": error,
                    "matched_count": matched_count,
                    "result_id": result_id,
                }
            )
            self.jobs[job_id] = updated
            return updated

    class FakeTelegramClient:
        async def fetch_messages(self):
            return [
                build_telegram_message(
                    index=0,
                    raw_text="Coffee grinder -55% €49 https://amzn.to/example",
                    link="https://amzn.to/example",
                )
            ]

    class FakeAgent:
        def evaluate(self, deals):
            return [
                DealMatch(
                    message_index=deals[0].index,
                    product_name="Coffee Grinder",
                    category="coffee gear",
                    price=deals[0].price,
                    discount_percent=deals[0].discount_percent,
                    link=deals[0].link,
                    confidence=0.93,
                )
            ]

    monkeypatch.setattr("app.apps.telegram_deals.service.TelegramMessageClient", FakeTelegramClient)
    monkeypatch.setattr("app.apps.telegram_deals.service.DealInterestAgentRunner", FakeAgent)
    monkeypatch.setattr("app.apps.telegram_deals.tasks.run_telegram_deals_cycle.send", lambda *args, **kwargs: None)

    service = TelegramDealsService()
    service._repository = FakeRepository()
    service._jobs = FakeJobsRepository()
    queued = await service.enqueue_run(trigger="test")
    payload = await service.run_cycle(job_id=queued.job_id, trigger="test")
    job = await service._jobs.get_job(queued.job_id)

    assert payload.matched_count == 1
    assert payload.matches[0].product_name == "Coffee Grinder"
    assert job is not None
    assert job.status == JobState.COMPLETED
    assert job.matched_count == 1
    assert job.result_id is None


@pytest.mark.asyncio
async def test_telegram_results_endpoint(fake_redis, monkeypatch):
    from app.main import create_app

    async def fake_payload():
        return LatestResultsPayload(generated_at=None, matches=[], matched_count=0)

    monkeypatch.setattr("app.apps.telegram_deals.router.service.get_latest_payload", fake_payload)

    async with AsyncClient(transport=ASGITransport(app=create_app()), base_url="http://test") as client:
        response = await client.get("/api/telegram-deals/results")

    assert response.status_code == 200
    assert response.json()["matched_count"] == 0
