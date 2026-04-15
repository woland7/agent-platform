import pytest

from app.apps.trains.schemas import (
    NormalizedTrainOffer,
    ParsedTrainSearchRequest,
    RankedTrainOffer,
    TrainSearchResultPayload,
    TrainSummary,
)
from app.jobs.schemas import JobResponse, JobState


def _sample_ranked_offer(**updates):
    base = RankedTrainOffer.model_validate(
        {
            "provider": "trenitalia",
            "provider_solution_id": "solution-1",
            "origin": "Genova Brignole",
            "destination": "Milano Centrale",
            "departure_time": "2026-04-18T17:18:00.000+02:00",
            "arrival_time": "2026-04-18T19:35:00.000+02:00",
            "duration_minutes": 137,
            "price_total": 14.25,
            "price_currency": "EUR",
            "change_count": 1,
            "train_categories": ["Regionale Veloce"],
            "segments": [
                {
                    "origin": "Genova Brignole",
                    "destination": "Arquata Scrivia",
                    "departure": "2026-04-18T17:18:00.000+02:00",
                    "arrival": "2026-04-18T17:59:00.000+02:00",
                    "train_category": "Regionale Veloce",
                    "train_number": "2138",
                    "duration_minutes": 41,
                }
            ],
            "ranking_price": 14.25,
            "ranking_duration": 137.0,
            "ranking_changes": 1.0,
            "main_operator": "Regionale Veloce",
            "departure_clock": "17:18",
            "arrival_clock": "19:35",
            "duration_display": "2h 17m",
            "change_label": "1 change",
            "summary": "17:18 -> 19:35 via Genova Brignole to Arquata Scrivia",
            "score": {
                "price_score": 0.0,
                "duration_score": 0.0,
                "change_score": 0.0,
                "total_score": 0.0,
            },
        }
    )
    return base.model_copy(update=updates)


def _sample_normalized_offer(*, price_total: float, duration_minutes: int, change_count: int) -> NormalizedTrainOffer:
    return NormalizedTrainOffer.model_validate(
        {
            "provider": "trenitalia",
            "provider_solution_id": f"solution-{price_total}",
            "origin": "Genova Brignole",
            "destination": "Milano Centrale",
            "departure_time": "2026-04-18T17:18:00.000+02:00",
            "arrival_time": "2026-04-18T19:35:00.000+02:00",
            "duration_minutes": duration_minutes,
            "price_total": price_total,
            "price_currency": "EUR",
            "change_count": change_count,
            "train_categories": ["Regionale Veloce"],
            "segments": [
                {
                    "origin": "Genova Brignole",
                    "destination": "Milano Centrale",
                    "departure": "2026-04-18T17:18:00.000+02:00",
                    "arrival": "2026-04-18T19:35:00.000+02:00",
                    "train_category": "Regionale Veloce",
                    "train_number": "3079",
                    "duration_minutes": duration_minutes,
                }
            ],
        }
    )


@pytest.mark.asyncio
async def test_trains_service_run_search_persists_result(monkeypatch):
    from app.apps.trains.schemas import TrainSearchRunRequest
    from app.apps.trains.service import TrainsService

    class FakeJobsRepository:
        def __init__(self):
            self.jobs = {}

        async def create_job(self, *, job_id, app_name, trigger):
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

        async def get_job(self, job_id):
            return self.jobs.get(job_id)

    class FakeTrainsRepository:
        def __init__(self):
            self.results = {}

        async def create_result(self, result):
            payload = TrainSearchResultPayload(
                version=result.version,
                job_id=result.job_id,
                query=result.query,
                parsed_request=result.parsed_request,
                offers=result.offers,
                offer_count=len(result.offers),
                summary=result.summary,
                generated_at=result.generated_at.isoformat(),
            )
            self.results[result.job_id] = payload
            return payload, 42

        async def get_result_for_job(self, job_id):
            return self.results.get(job_id)

    class FakeParser:
        def parse(self, _query):
            return ParsedTrainSearchRequest(
                origin="Genova Brignole",
                destination="Milano Centrale",
                departure_date="2026-04-18",
                departure_time="17:00",
                adults=1,
                direct_only=False,
            )

    class FakeProvider:
        def search(self, **_kwargs):
            return [_sample_normalized_offer(price_total=14.25, duration_minutes=137, change_count=1)]

    class FakeSummaryAgent:
        def summarize(self, **_kwargs):
            return TrainSummary(overview="Best option is the early evening regional itinerary.", highlights=["Cheapest option in sample."])

    monkeypatch.setattr("app.apps.trains.tasks.run_train_search.send", lambda *args, **kwargs: None)

    service = TrainsService()
    service._jobs = FakeJobsRepository()
    service._repository = FakeTrainsRepository()
    service._parser = FakeParser()
    service._provider = FakeProvider()
    service._summary_agent = FakeSummaryAgent()

    queued = await service.enqueue_run(TrainSearchRunRequest(query="Genova Brignole to Milano Centrale"), trigger="test")
    payload = await service.run_search(job_id=queued.job_id, query="Genova Brignole to Milano Centrale", trigger="test")
    job = await service._jobs.get_job(queued.job_id)

    assert payload.version == "v1"
    assert payload.offer_count == 1
    assert payload.parsed_request.origin == "Genova Brignole"
    assert payload.summary.overview.startswith("Best option")
    assert payload.offers[0].price_total == 14.25
    assert job is not None
    assert job.status == JobState.COMPLETED
    assert job.result_id == 42


def test_trains_ranking_is_transparent():
    from app.apps.trains.service import TrainsService

    service = TrainsService()
    ranked = service.rank_offers(
        [
            _sample_normalized_offer(price_total=20.0, duration_minutes=120, change_count=0),
            _sample_normalized_offer(price_total=14.0, duration_minutes=180, change_count=1),
            _sample_normalized_offer(price_total=16.0, duration_minutes=130, change_count=0),
        ],
        max_results=5,
    )

    assert [offer.price_total for offer in ranked] == [16.0, 14.0, 20.0]
    assert ranked[0].score.total_score <= ranked[1].score.total_score <= ranked[2].score.total_score
