from __future__ import annotations

import asyncio

import dramatiq

from app.core.logging import get_logger


logger = get_logger().bind(app_name="trains", component="tasks")


@dramatiq.actor(queue_name="trains")
def run_train_search(job_id: str, query: str, trigger: str = "worker") -> None:
    from app.apps.trains.service import TrainsService

    service = TrainsService()
    try:
        asyncio.run(service.run_search(job_id=job_id, query=query, trigger=trigger))
    except Exception as exc:
        asyncio.run(service.mark_failed(job_id=job_id, trigger=trigger, error=str(exc)))
        logger.error("train_task_failed", job_id=job_id, trigger=trigger, error=str(exc))
        raise
