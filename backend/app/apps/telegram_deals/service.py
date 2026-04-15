from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from rich.console import Console
from rich.table import Table

from app.apps.telegram_deals.agent import DealInterestAgentRunner
from app.apps.telegram_deals.client import TelegramMessageClient
from app.apps.telegram_deals.parser import build_parsed_deal
from app.apps.telegram_deals.repository import TelegramDealsRepository
from app.apps.telegram_deals.schemas import ParsedDealMessage, PipelineResult, TriggerRunResponse
from app.core.logging import get_logger


class TelegramDealsService:
    def __init__(self) -> None:
        self._logger = get_logger().bind(app_name="telegram_deals", component="service")
        self._repository = TelegramDealsRepository()
        self._telegram_client = TelegramMessageClient()
        self._agent = DealInterestAgentRunner()
        self._console = Console()

    async def get_latest_payload(self) -> dict:
        return await self._repository.get_latest_payload()

    async def get_job(self, job_id: str) -> dict | None:
        return await self._repository.get_job(job_id)

    async def run_cycle(self, job_id: str, trigger: str) -> dict:
        queued_job = self._repository.build_job(job_id, trigger, "running")
        await self._repository.save_job(queued_job)
        self._logger.info("cycle_started", job_id=job_id, trigger=trigger)

        telegram_messages = await self._telegram_client.fetch_messages()
        discounted_messages = self._filter_discounted(telegram_messages)
        deduped_messages = self._deduplicate(discounted_messages)
        matches = self._agent.evaluate(deduped_messages) if deduped_messages else []

        result = PipelineResult(generated_at=datetime.now(timezone.utc), matches=matches)
        payload = await self._repository.save_result(result)
        completed_job = queued_job.model_copy(
            update={
                "status": "completed",
                "updated_at": datetime.now(timezone.utc).isoformat(),
                "matched_count": payload["matched_count"],
            }
        )
        await self._repository.save_job(completed_job)
        self._render_terminal(result)
        self._logger.info(
            "cycle_completed",
            job_id=job_id,
            trigger=trigger,
            message_count=len(telegram_messages),
            filtered_count=len(discounted_messages),
            deduped_count=len(deduped_messages),
            matched_count=payload["matched_count"],
        )
        return payload

    async def mark_failed(self, job_id: str, trigger: str, error: str) -> None:
        failed_job = self._repository.build_job(job_id, trigger, "failed", error=error)
        await self._repository.save_job(failed_job)
        self._logger.error("cycle_failed", job_id=job_id, trigger=trigger, error=error)

    async def enqueue_run(self, trigger: str = "api") -> TriggerRunResponse:
        from app.apps.telegram_deals.tasks import run_telegram_deals_cycle

        job_id = uuid4().hex
        job = self._repository.build_job(job_id, trigger, "queued")
        await self._repository.save_job(job)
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

    def _render_terminal(self, result: PipelineResult) -> None:
        table = Table(title="Relevant Telegram Deals")
        table.add_column("Product")
        table.add_column("Category")
        table.add_column("Price")
        table.add_column("Discount")
        table.add_column("Confidence")
        table.add_column("Link")
        if not result.matches:
            table.add_row("No relevant deals found", "-", "-", "-", "-", "-")
            self._console.print(table)
            return
        for match in result.matches:
            table.add_row(
                match.product_name,
                match.category,
                match.price or "-",
                f"{match.discount_percent}%",
                f"{match.confidence:.2f}",
                match.link or "-",
            )
        self._console.print(table)
