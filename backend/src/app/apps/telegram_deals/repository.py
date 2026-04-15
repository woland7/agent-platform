from __future__ import annotations

import json

from app.apps.telegram_deals.schemas import LatestResultsPayload, PipelineResult
from app.core.config import settings
from app.db.state import get_redis


class TelegramDealsRepository:
    _LATEST_RESULTS_KEY = "telegram_deals:latest_results"

    def __init__(self) -> None:
        self._redis = get_redis()
        self._config = settings.telegram_deals

    async def get_latest_payload(self) -> LatestResultsPayload:
        payload = await self._redis.get(self._LATEST_RESULTS_KEY)
        if payload is None:
            return LatestResultsPayload(generated_at=None, matches=[], matched_count=0)
        return LatestResultsPayload.model_validate_json(payload)

    async def create_result(self, result: PipelineResult) -> LatestResultsPayload:
        payload = LatestResultsPayload(
            generated_at=result.generated_at.isoformat(),
            matches=[match.model_dump(mode="json") for match in result.matches],
            matched_count=len(result.matches),
        )
        serialized_payload = json.dumps(payload.model_dump(mode="json"))
        await self._redis.set(self._LATEST_RESULTS_KEY, serialized_payload)
        await self._redis.publish(
            self._config.events_channel,
            serialized_payload,
        )
        return payload
