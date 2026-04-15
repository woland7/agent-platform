from __future__ import annotations

from sqlalchemy import select

from app.apps.flights.schemas import FlightSearchPipelineResult, FlightSearchResultPayload
from app.db.models import FlightSearchResultRecord
from app.db.session import SessionLocal


class FlightsRepository:
    async def create_result(self, result: FlightSearchPipelineResult) -> tuple[FlightSearchResultPayload, int]:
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
        async with SessionLocal() as session:
            statement = select(FlightSearchResultRecord).where(FlightSearchResultRecord.job_id == result.job_id).limit(1)
            record = (await session.execute(statement)).scalar_one_or_none()
            if record is None:
                record = FlightSearchResultRecord(
                    job_id=result.job_id,
                    app_name="flights",
                    query_text=result.query,
                    offer_count=payload.offer_count,
                    payload=payload.model_dump(mode="json"),
                )
                session.add(record)
            else:
                record.query_text = result.query
                record.offer_count = payload.offer_count
                record.payload = payload.model_dump(mode="json")
            await session.flush()
            await session.commit()
            return payload, int(record.id)

    async def get_result_for_job(self, job_id: str) -> FlightSearchResultPayload | None:
        async with SessionLocal() as session:
            statement = select(FlightSearchResultRecord).where(FlightSearchResultRecord.job_id == job_id).limit(1)
            record = (await session.execute(statement)).scalar_one_or_none()
            if record is None:
                return None
            return FlightSearchResultPayload.model_validate(record.payload)
