from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from app.apps.trains.agent import TrainRequestParser, TrainSummaryAgentRunner, safe_float
from app.apps.trains.provider import TrenitaliaTrainProvider
from app.apps.trains.repository import TrainsRepository
from app.apps.trains.schemas import (
    NormalizedTrainOffer,
    ParsedTrainSearchRequest,
    RankedTrainOffer,
    TrainScoreBreakdown,
    TrainSearchPendingResponse,
    TrainSearchPipelineResult,
    TrainSearchResultPayload,
    TrainSearchRunRequest,
    TrainSummary,
    TriggerTrainSearchResponse,
)
from app.core.config import settings
from app.core.logging import get_logger
from app.jobs.repository import JobsRepository
from app.jobs.schemas import JobState


class TrainsService:
    RESULT_VERSION = "v1"

    def __init__(self) -> None:
        self._logger = get_logger().bind(app_name="trains", component="service")
        self._jobs = JobsRepository()
        self._repository = TrainsRepository()
        self._parser = TrainRequestParser()
        self._provider = TrenitaliaTrainProvider()
        self._summary_agent = TrainSummaryAgentRunner()

    async def enqueue_run(self, request: TrainSearchRunRequest, trigger: str = "api") -> TriggerTrainSearchResponse:
        from app.apps.trains.tasks import run_train_search

        job_id = uuid4().hex
        await self._jobs.create_job(job_id=job_id, app_name="trains", trigger=trigger)
        run_train_search.send(job_id=job_id, query=request.query, trigger=trigger)
        return TriggerTrainSearchResponse(job_id=job_id, status="queued")

    async def get_result_or_status(self, job_id: str) -> TrainSearchResultPayload | TrainSearchPendingResponse | None:
        payload = await self._repository.get_result_for_job(job_id)
        if payload is not None:
            return payload
        job = await self._jobs.get_job(job_id)
        if job is None:
            return None
        return TrainSearchPendingResponse(
            job_id=job.job_id,
            status=job.status,
            message="Train result is not ready yet." if job.status in {JobState.QUEUED, JobState.RUNNING} else "Train result is unavailable.",
        )

    async def run_search(self, *, job_id: str, query: str, trigger: str) -> TrainSearchResultPayload:
        await self._jobs.update_job_status(job_id=job_id, status=JobState.RUNNING, trigger=trigger, error=None)
        self._logger.info("train_search_started", job_id=job_id, trigger=trigger)

        parsed_request = self._parser.parse(query)
        normalized_offers = self._provider.search(
            origin=parsed_request.origin,
            destination=parsed_request.destination,
            departure_date=parsed_request.departure_date,
            departure_time=parsed_request.departure_time,
            adults=parsed_request.adults,
            direct_only=parsed_request.direct_only,
            limit=int(settings.trains.search_limit),
        )
        offers = self.rank_offers(normalized_offers, max_results=int(settings.trains.max_results))
        summary = self._summary_agent.summarize(query=query, parsed_request=parsed_request, offers=offers)
        result = TrainSearchPipelineResult(
            version=self.RESULT_VERSION,
            job_id=job_id,
            query=query,
            parsed_request=parsed_request,
            offers=offers,
            summary=summary,
            generated_at=datetime.now(timezone.utc),
        )
        payload, result_id = await self._repository.create_result(result)
        await self._jobs.update_job_status(
            job_id=job_id,
            status=JobState.COMPLETED,
            matched_count=payload.offer_count,
            result_id=result_id,
            error=None,
        )
        self._logger.info("train_search_completed", job_id=job_id, trigger=trigger, offer_count=payload.offer_count)
        return payload

    async def mark_failed(self, *, job_id: str, trigger: str, error: str) -> None:
        await self._jobs.update_job_status(job_id=job_id, status=JobState.FAILED, trigger=trigger, error=error)
        self._logger.error("train_search_failed", job_id=job_id, trigger=trigger, error=error)

    def rank_offers(self, offers: list[NormalizedTrainOffer], *, max_results: int) -> list[RankedTrainOffer]:
        validated = [NormalizedTrainOffer.model_validate(offer) for offer in offers]
        if not validated:
            return []

        price_range = self._metric_range([offer.price_total for offer in validated])
        duration_range = self._metric_range([float(offer.duration_minutes) for offer in validated])
        change_range = self._metric_range([float(offer.change_count) for offer in validated])
        ranked: list[RankedTrainOffer] = []

        for offer in validated:
            price_score = self._normalized_metric(offer.price_total, price_range)
            duration_score = self._normalized_metric(float(offer.duration_minutes), duration_range)
            change_score = self._normalized_metric(float(offer.change_count), change_range)
            score = TrainScoreBreakdown(
                price_score=price_score,
                duration_score=duration_score,
                change_score=change_score,
                total_score=(0.5 * price_score) + (0.35 * duration_score) + (0.15 * change_score),
            )
            enriched = self.normalize_offer(offer)
            enriched["score"] = score.model_dump(mode="python")
            ranked.append(RankedTrainOffer.model_validate(enriched))

        ranked.sort(key=lambda offer: (offer.score.total_score, offer.price_total, offer.duration_minutes, offer.change_count))
        return ranked[:max_results]

    @staticmethod
    def _metric_range(values: list[float]) -> tuple[float, float]:
        return min(values), max(values)

    @staticmethod
    def _normalized_metric(value: float, metric_range: tuple[float, float]) -> float:
        low, high = metric_range
        if high <= low:
            return 0.0
        return (value - low) / (high - low)

    @classmethod
    def normalize_offer(cls, offer: NormalizedTrainOffer) -> dict:
        normalized_offer = offer.model_dump(mode="python")
        segments = normalized_offer.get("segments", [])
        departure_clock = cls._format_clock(normalized_offer.get("departure_time"))
        arrival_clock = cls._format_clock(normalized_offer.get("arrival_time"))
        duration_minutes = int(safe_float(normalized_offer.get("duration_minutes"), 0))
        categories = normalized_offer.get("train_categories") or []
        main_operator = categories[0] if categories else "Train"
        enriched = dict(normalized_offer)
        enriched["ranking_price"] = safe_float(normalized_offer.get("price_total"))
        enriched["ranking_duration"] = float(duration_minutes)
        enriched["ranking_changes"] = float(safe_float(normalized_offer.get("change_count"), 0))
        enriched["main_operator"] = main_operator
        enriched["departure_clock"] = departure_clock
        enriched["arrival_clock"] = arrival_clock
        enriched["duration_display"] = cls._format_minutes(duration_minutes)
        enriched["change_label"] = "direct" if enriched["change_count"] == 0 else f"{enriched['change_count']} change"
        if enriched["change_count"] != 1:
            enriched["change_label"] += "s" if enriched["change_count"] != 0 else ""
        segment_descriptions = [f"{segment['origin']} to {segment['destination']}" for segment in segments[:2]]
        enriched["summary"] = f"{departure_clock} -> {arrival_clock} via {'; '.join(segment_descriptions)}"
        return enriched

    @staticmethod
    def _format_clock(value: str | None) -> str:
        if not value:
            return "-"
        from datetime import datetime

        return datetime.fromisoformat(value).strftime("%H:%M")

    @staticmethod
    def _format_minutes(total_minutes: int) -> str:
        if total_minutes <= 0:
            return "unknown"
        hours = total_minutes // 60
        minutes = total_minutes % 60
        if hours and minutes:
            return f"{hours}h {minutes}m"
        if hours:
            return f"{hours}h"
        return f"{minutes}m"
