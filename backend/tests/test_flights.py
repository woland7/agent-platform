import pytest
from httpx import ASGITransport, AsyncClient

from app.apps.flights.schemas import (
    FlightSearchPendingResponse,
    FlightSearchResultPayload,
    FlightSummary,
    NormalizedFlightOffer,
    ParsedFlightSearchRequest,
    RankedFlightOffer,
)
from app.jobs.schemas import JobResponse, JobState


def _sample_ranked_offer(**updates):
    base = RankedFlightOffer.model_validate(
        {
            "price_total": 189.0,
            "price_currency": "CHF",
            "itineraries": [
                {
                    "duration_minutes": 145,
                    "segments": [
                        {
                            "origin": "ZRH",
                            "destination": "LIS",
                            "departure": "08:10",
                            "arrival": "10:35",
                            "carrier": "TAP",
                            "flight_number": "TP931",
                            "duration_minutes": 145,
                        }
                    ],
                }
            ],
            "total_stops": 0,
            "outbound_stops": 0,
            "inbound_stops": 0,
            "ranking_duration": 145.0,
            "ranking_stops": 0.0,
            "ranking_price": 189.0,
            "ranking_outbound_preference": 0,
            "ranking_inbound_preference": 0,
            "main_airline": "TAP",
            "outbound_time_range": "08:10 -> 10:35",
            "inbound_time_range": "-",
            "outbound_summary": "08:10 -> 10:35 (2h 25m)",
            "inbound_summary": "-",
            "stops_display": "0",
            "score": {
                "price_score": 0.0,
                "duration_score": 0.0,
                "stops_score": 0.0,
                "total_score": 0.0,
            },
        }
    )
    return base.model_copy(update=updates)


def _sample_normalized_offer(*, price_total: float, duration_minutes: int, total_stops: int) -> NormalizedFlightOffer:
    return NormalizedFlightOffer.model_validate(
        {
            "price_total": price_total,
            "price_currency": "CHF",
            "itineraries": [
                {
                    "duration_minutes": duration_minutes,
                    "segments": [
                        {
                            "origin": "ZRH",
                            "destination": "LIS",
                            "departure": "08:10",
                            "arrival": "10:35",
                            "carrier": "TAP",
                            "flight_number": "TP931",
                            "duration_minutes": duration_minutes,
                        }
                    ],
                }
            ],
            "total_stops": total_stops,
            "outbound_stops": total_stops,
            "inbound_stops": 0,
        }
    )


@pytest.mark.asyncio
async def test_flights_service_run_search_persists_result(monkeypatch):
    from app.apps.flights.schemas import FlightSearchRunRequest
    from app.apps.flights.service import FlightsService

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

    class FakeFlightsRepository:
        def __init__(self):
            self.results = {}

        async def create_result(self, result):
            payload = FlightSearchResultPayload(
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
            return payload, 21

        async def get_result_for_job(self, job_id):
            return self.results.get(job_id)

    class FakeParser:
        def parse(self, _query):
            return ParsedFlightSearchRequest(
                origins=["zurich"],
                destination="lisbon",
                departure_date="2026-05-10",
                return_date="2026-05-14",
                adults=1,
                max_stops=1,
            )

    class FakeProvider:
        def search(self, **_kwargs):
            return [_sample_normalized_offer(price_total=189.0, duration_minutes=145, total_stops=0)]

    class FakeSummaryAgent:
        def summarize(self, **_kwargs):
            return FlightSummary(overview="Best option is a nonstop TAP itinerary.", highlights=["Lowest price in sample."])

    monkeypatch.setattr("app.apps.flights.tasks.run_flights_search.send", lambda *args, **kwargs: None)

    service = FlightsService()
    service._jobs = FakeJobsRepository()
    service._repository = FakeFlightsRepository()
    service._parser = FakeParser()
    service._provider = FakeProvider()
    service._summary_agent = FakeSummaryAgent()

    queued = await service.enqueue_run(FlightSearchRunRequest(query="ZRH to LIS"), trigger="test")
    payload = await service.run_search(job_id=queued.job_id, query="ZRH to LIS", trigger="test")
    job = await service._jobs.get_job(queued.job_id)

    assert payload.version == "v1"
    assert payload.offer_count == 1
    assert payload.parsed_request.origins == ["ZRH"]
    assert payload.summary.overview.startswith("Best option")
    assert payload.offers[0].score.total_score == 0.0
    assert job is not None
    assert job.status == JobState.COMPLETED
    assert job.result_id == 21


def test_flights_ranking_is_transparent():
    from app.apps.flights.service import FlightsService

    service = FlightsService()
    ranked = service.rank_offers(
        [
            _sample_normalized_offer(price_total=210.0, duration_minutes=140, total_stops=0),
            _sample_normalized_offer(price_total=180.0, duration_minutes=240, total_stops=1),
            _sample_normalized_offer(price_total=190.0, duration_minutes=170, total_stops=0),
        ],
        max_results=5,
    )

    assert [offer.price_total for offer in ranked] == [190.0, 180.0, 210.0]
    assert ranked[0].score.total_score <= ranked[1].score.total_score <= ranked[2].score.total_score
    assert ranked[0].score.price_score == 1 / 3
    assert ranked[0].score.duration_score == 0.3
    assert ranked[0].score.stops_score == 0.0


def test_flights_normalize_request_uses_fallback_map_and_llm_resolution():
    from app.apps.flights.service import FlightsService

    class FakeLocationResolver:
        def resolve(self, location: str) -> list[str]:
            assert location == "Lisboa"
            return ["LIS"]

    service = FlightsService()
    service._location_resolver = FakeLocationResolver()

    normalized = service._normalize_request(
        ParsedFlightSearchRequest(
            origins=["Zurich", "GVA"],
            destination="Lisboa",
            departure_date="2026-05-10",
            return_date="2026-05-14",
            adults=1,
            max_stops=1,
        )
    )

    assert normalized.origins == ["ZRH", "GVA"]
    assert normalized.destination == "LIS"


def test_flights_normalize_request_preserves_explicit_iata_without_llm():
    from app.apps.flights.service import FlightsService

    class FailingLocationResolver:
        def resolve(self, _location: str) -> list[str]:
            raise AssertionError("Resolver should not be called for explicit IATA codes")

    service = FlightsService()
    service._location_resolver = FailingLocationResolver()

    normalized = service._normalize_request(
        ParsedFlightSearchRequest(
            origins=["zrh", "mxp"],
            destination="lis",
            departure_date="2026-05-10",
            return_date=None,
            adults=1,
            max_stops=None,
        )
    )

    assert normalized.origins == ["ZRH", "MXP"]
    assert normalized.destination == "LIS"


@pytest.mark.asyncio
async def test_flights_router_and_jobs_lookup(monkeypatch):
    import importlib

    from app.apps.flights.schemas import TriggerFlightSearchResponse
    from app.main import create_app

    flights_router_module = importlib.import_module("app.apps.flights.router")

    async def fake_enqueue_run(_request):
        return TriggerFlightSearchResponse(job_id="flight-job-1", status="queued")

    async def fake_get_result_or_status(job_id: str):
        assert job_id == "flight-job-1"
        return FlightSearchResultPayload(
            version="v1",
            job_id=job_id,
            query="ZRH to LIS",
            parsed_request=ParsedFlightSearchRequest(
                origins=["ZRH"],
                destination="LIS",
                departure_date="2026-05-10",
                return_date=None,
                adults=1,
                max_stops=0,
            ),
            offers=[_sample_ranked_offer()],
            offer_count=1,
            summary=FlightSummary(overview="Sample summary", highlights=["Sample highlight"]),
            generated_at="2026-04-07T12:00:00+00:00",
        )

    monkeypatch.setattr(flights_router_module.service, "enqueue_run", fake_enqueue_run)
    monkeypatch.setattr(flights_router_module.service, "get_result_or_status", fake_get_result_or_status)

    async with AsyncClient(transport=ASGITransport(app=create_app()), base_url="http://test") as client:
        trigger_response = await client.post("/api/flights/runs", json={"query": "ZRH to LIS"})
        result_response = await client.get("/api/flights/results/flight-job-1")

    assert trigger_response.status_code == 200
    assert trigger_response.json()["app_name"] == "flights"
    assert result_response.status_code == 200
    assert result_response.json()["offer_count"] == 1


@pytest.mark.asyncio
async def test_flights_results_endpoint_not_ready(monkeypatch):
    import importlib

    from app.main import create_app

    flights_router_module = importlib.import_module("app.apps.flights.router")

    async def fake_get_result_or_status(job_id: str):
        return FlightSearchPendingResponse(job_id=job_id, status="running", message="Flight result is not ready yet.")

    monkeypatch.setattr(flights_router_module.service, "get_result_or_status", fake_get_result_or_status)

    async with AsyncClient(transport=ASGITransport(app=create_app()), base_url="http://test") as client:
        response = await client.get("/api/flights/results/flight-job-pending")

    assert response.status_code == 202
    assert response.json()["status"] == "running"
