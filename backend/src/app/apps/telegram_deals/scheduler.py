from __future__ import annotations

import asyncio

from app.apps.telegram_deals.service import TelegramDealsService
from app.core.config import settings
from app.core.logging import configure_logging, get_logger


configure_logging(settings.log_level)
logger = get_logger().bind(app_name="telegram_deals", component="scheduler")


async def main() -> None:
    service = TelegramDealsService()
    interval_seconds = int(settings.telegram_deals.interval_minutes) * 60
    logger.info("scheduler_started", interval_minutes=settings.telegram_deals.interval_minutes)
    while True:
        if service.is_configured():
            response = await service.enqueue_run(trigger="scheduler")
            logger.info("job_enqueued", job_id=response.job_id, trigger="scheduler")
        else:
            logger.info("scheduler_skipped_unconfigured_or_missing_session")
        await asyncio.sleep(interval_seconds)


if __name__ == "__main__":
    asyncio.run(main())
