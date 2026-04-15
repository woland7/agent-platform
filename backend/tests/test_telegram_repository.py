from datetime import datetime, timezone

import pytest

from app.apps.telegram_deals.schemas import DealMatch, PipelineResult


@pytest.mark.asyncio
async def test_repository_result_flow(fake_redis):
    from app.apps.telegram_deals.repository import TelegramDealsRepository

    repository = TelegramDealsRepository()

    result = PipelineResult(
        generated_at=datetime.now(timezone.utc),
        matches=[
            DealMatch(
                message_index=1,
                product_name="Coffee Grinder",
                category="coffee gear",
                price="EUR49",
                discount_percent=55,
                link="https://example.com",
                confidence=0.93,
            )
        ],
    )
    payload = await repository.create_result(result)
    latest = await repository.get_latest_payload()

    assert payload.matched_count == 1
    assert latest.matched_count == 1
    assert fake_redis.published
    assert fake_redis.values["telegram_deals:latest_results"]
