from datetime import datetime, timezone

import pytest

from app.apps.flights.repository import FlightsRepository
from app.apps.flights.schemas import FlightSearchPipelineResult, FlightSummary, ParsedFlightSearchRequest


@pytest.mark.asyncio
async def test_flights_repository_persists_payload(monkeypatch):
    class FakeScalarResult:
        def __init__(self, record):
            self._record = record

        def scalar_one_or_none(self):
            return self._record

    class FakeRecord:
        job_id = "job_id"

        def __init__(self, **kwargs):
            self.id = kwargs.get("id", 0)
            self.job_id = kwargs["job_id"]
            self.app_name = kwargs["app_name"]
            self.query_text = kwargs["query_text"]
            self.offer_count = kwargs["offer_count"]
            self.payload = kwargs["payload"]

    class FakeStatement:
        def where(self, _condition):
            return self

        def limit(self, _value):
            return self

    class FakeSession:
        def __init__(self, state):
            self.state = state

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return None

        def add(self, record):
            record.id = len(self.state["results"]) + 1
            self.state["results"].append(record)

        async def flush(self):
            return None

        async def commit(self):
            return None

        async def execute(self, _statement):
            return FakeScalarResult(self.state["results"][-1] if self.state["results"] else None)

    state = {"results": []}

    def fake_session_local():
        return FakeSession(state)

    monkeypatch.setattr("app.apps.flights.repository.SessionLocal", fake_session_local)
    monkeypatch.setattr("app.apps.flights.repository.FlightSearchResultRecord", FakeRecord)
    monkeypatch.setattr("app.apps.flights.repository.select", lambda *_args, **_kwargs: FakeStatement())

    repository = FlightsRepository()
    pipeline_result = FlightSearchPipelineResult(
        version="v1",
        job_id="job-repo-1",
        query="ZRH to LIS",
        parsed_request=ParsedFlightSearchRequest(
            origins=["ZRH"],
            destination="LIS",
            departure_date="2026-05-10",
            return_date=None,
            adults=1,
            max_stops=0,
        ),
        offers=[],
        summary=FlightSummary(overview="No flights matched the current search.", highlights=[]),
        generated_at=datetime.now(timezone.utc),
    )

    payload, result_id = await repository.create_result(pipeline_result)
    loaded = await repository.get_result_for_job("job-repo-1")

    assert result_id > 0
    assert payload.version == "v1"
    assert payload.job_id == "job-repo-1"
    assert loaded is not None
    assert loaded.query == "ZRH to LIS"
    assert loaded.version == "v1"
