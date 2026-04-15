from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from app.apps.telegram_deals.schemas import JobStatus, PipelineResult
from app.core.config import BASE_DIR, settings
from app.db.state import get_redis


class TelegramDealsRepository:
    def __init__(self) -> None:
        self._redis = get_redis()
        self._config = settings.telegram_deals

    async def get_latest_payload(self) -> dict:
        payload = await self._redis.get(self._config.results_redis_key)
        if payload is None:
            return {"generated_at": None, "matches": [], "matched_count": 0}
        return json.loads(payload)

    async def save_result(self, result: PipelineResult) -> dict:
        payload = {
            "generated_at": result.generated_at.isoformat(),
            "matches": [match.model_dump(mode="json") for match in result.matches],
            "matched_count": len(result.matches),
        }
        await self._redis.set(self._config.results_redis_key, json.dumps(payload))
        await self._redis.publish(self._config.events_channel, json.dumps(payload))
        output_path = BASE_DIR / self._config.output_json_path
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return payload

    async def save_job(self, job: JobStatus) -> None:
        key = self._job_key(job.job_id)
        await self._redis.set(key, job.model_dump_json())

    async def get_job(self, job_id: str) -> dict | None:
        payload = await self._redis.get(self._job_key(job_id))
        return None if payload is None else json.loads(payload)

    def build_job(self, job_id: str, trigger: str, status: str, *, error: str | None = None, matched_count: int | None = None) -> JobStatus:
        now = datetime.now(timezone.utc).isoformat()
        return JobStatus(
            job_id=job_id,
            app_name="telegram_deals",
            status=status,
            trigger=trigger,
            created_at=now,
            updated_at=now,
            error=error,
            matched_count=matched_count,
        )

    def _job_key(self, job_id: str) -> str:
        return f"{self._config.jobs_prefix}:{job_id}"
