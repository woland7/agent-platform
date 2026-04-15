from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from app.apps.telegram_deals.agent import DealInterestAgentRunner
from app.apps.telegram_deals.client import TelegramMessageClient
from app.apps.telegram_deals.parser import build_parsed_deal
from app.apps.telegram_deals.repository import TelegramDealsRepository
from app.apps.telegram_deals.schemas import LatestResultsPayload, ParsedDealMessage, PipelineResult, TriggerRunResponse
from app.core.config import settings
from app.core.logging import get_logger
from app.jobs.repository import JobsRepository
from app.jobs.schemas import JobState


class TelegramDealsService:
    def __init__(self) -> None:
        self._logger = get_logger().bind(app_name="telegram_deals", component="service")
        self._repository = TelegramDealsRepository()
        self._jobs = JobsRepository()

    async def get_latest_payload(self) -> LatestResultsPayload:
        return await self._repository.get_latest_payload()

    @staticmethod
    def is_configured() -> bool:
        return bool(
            settings.get("telegram_api_id")
            and settings.get("telegram_api_hash")
            and settings.get("telegram_channel")
            and settings.get("openai_api_key")
            and _session_file_path().is_file()
        )

    async def run_cycle(self, job_id: str, trigger: str) -> LatestResultsPayload:
        await self._jobs.update_job_status(
            job_id=job_id,
            status=JobState.RUNNING,
            trigger=trigger,
        )
        self._logger.info("cycle_started", job_id=job_id, trigger=trigger)

        telegram_client = TelegramMessageClient()
        agent = DealInterestAgentRunner()
        telegram_messages = await telegram_client.fetch_messages()
        discounted_messages = self._filter_discounted(telegram_messages)
        deduped_messages = self._deduplicate(discounted_messages)
        matches = agent.evaluate(deduped_messages) if deduped_messages else []

        result = PipelineResult(generated_at=datetime.now(timezone.utc), matches=matches)
        payload = await self._repository.create_result(result)
        await self._jobs.update_job_status(
            job_id=job_id,
            status=JobState.COMPLETED,
            matched_count=payload.matched_count,
            result_id=None,
        )
        self._logger.info(
            "cycle_completed",
            job_id=job_id,
            trigger=trigger,
            message_count=len(telegram_messages),
            filtered_count=len(discounted_messages),
            deduped_count=len(deduped_messages),
            matched_count=payload.matched_count,
        )
        return payload

    async def mark_failed(self, job_id: str, trigger: str, error: str) -> None:
        await self._jobs.update_job_status(
            job_id=job_id,
            status=JobState.FAILED,
            trigger=trigger,
            error=error,
        )
        self._logger.error("cycle_failed", job_id=job_id, trigger=trigger, error=error)

    async def enqueue_run(self, trigger: str = "api") -> TriggerRunResponse:
        from app.apps.telegram_deals.tasks import run_telegram_deals_cycle

        job_id = uuid4().hex
        await self._jobs.create_job(job_id=job_id, app_name="telegram_deals", trigger=trigger)
        run_telegram_deals_cycle.send(job_id=job_id, trigger=trigger)
        return TriggerRunResponse(job_id=job_id, status="queued")

    def _filter_discounted(self, telegram_messages: list) -> list[ParsedDealMessage]:
        filtered: list[ParsedDealMessage] = []
        for message in telegram_messages:
            parsed = build_parsed_deal(message)
            if parsed is None:
                continue
            if parsed.discount_percent < int(self._repository._config.min_discount):
                continue
            filtered.append(parsed)
        return filtered

    @staticmethod
    def _deduplicate(messages: list[ParsedDealMessage]) -> list[ParsedDealMessage]:
        deduped: list[ParsedDealMessage] = []
        seen: set[str] = set()
        for message in messages:
            fingerprint = message.text.casefold()
            if fingerprint in seen:
                continue
            seen.add(fingerprint)
            deduped.append(message)
        return deduped


def _session_file_path():
    return Path(str(settings.telegram_deals.session_dir)) / f"{settings.telegram_deals.session_name}.session"
