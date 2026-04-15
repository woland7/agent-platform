from __future__ import annotations

import asyncio

import dramatiq

from app.core.broker import redis_broker
from app.core.logging import get_logger


logger = get_logger().bind(app_name="telegram_deals", component="tasks")


@dramatiq.actor(queue_name="telegram_deals")
def run_telegram_deals_cycle(job_id: str, trigger: str = "worker") -> None:
    from app.apps.telegram_deals.service import TelegramDealsService

    service = TelegramDealsService()
    try:
        asyncio.run(service.run_cycle(job_id=job_id, trigger=trigger))
    except Exception as exc:
        asyncio.run(service.mark_failed(job_id=job_id, trigger=trigger, error=str(exc)))
        logger.error("task_failed", job_id=job_id, trigger=trigger, error=str(exc))
        raise
