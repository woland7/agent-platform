from __future__ import annotations

import asyncio

import dramatiq

from app.core.logging import get_logger


logger = get_logger().bind(app_name="flights", component="tasks")


@dramatiq.actor(queue_name="flights")
def run_flights_search(job_id: str, query: str, trigger: str = "worker") -> None:
    from app.apps.flights.service import FlightsService

    service = FlightsService()
    try:
        asyncio.run(service.run_search(job_id=job_id, query=query, trigger=trigger))
    except Exception as exc:
        asyncio.run(service.mark_failed(job_id=job_id, trigger=trigger, error=str(exc)))
        logger.error("flight_task_failed", job_id=job_id, trigger=trigger, error=str(exc))
        raise
