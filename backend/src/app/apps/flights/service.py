from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

import re

from app.apps.flights.agent import FlightLocationResolver, FlightRequestParser, FlightSummaryAgentRunner, safe_float
from app.apps.flights.provider import SerpApiFlightProvider
from app.apps.flights.repository import FlightsRepository
from app.apps.flights.schemas import (
    FlightScoreBreakdown,
    FlightSearchPendingResponse,
    FlightSearchPipelineResult,
    FlightSearchResultPayload,
    FlightSearchRunRequest,
    NormalizedFlightOffer,
    ParsedFlightSearchRequest,
    RankedFlightOffer,
    TriggerFlightSearchResponse,
)
from app.core.config import settings
from app.core.logging import get_logger
from app.jobs.repository import JobsRepository
from app.jobs.schemas import JobState


LOCATION_TO_IATA = {
    "zurich": ["ZRH"],
    "zürich": ["ZRH"],
    "lisbon": ["LIS"],
    "milan": ["MXP", "BGY", "LIN"],
    "milan malpensa": ["MXP"],
    "malpensa": ["MXP"],
    "bergamo": ["BGY"],
    "orio al serio": ["BGY"],
    "linate": ["LIN"],
    "rome": ["ROM"],
    "tokyo": ["TYO"],
    "new york": ["NYC"],
    "london": ["LON"],
    "barcelona": ["BCN"],
    "paris": ["PAR"],
    "madrid": ["MAD"],
    "berlin": ["BER"],
    "amsterdam": ["AMS"],
    "porto": ["OPO"],
    "geneva": ["GVA"],
    "lugano": ["LUG"],
}


class FlightsService:
    RESULT_VERSION = "v1"

    def __init__(self) -> None:
        self._logger = get_logger().bind(app_name="flights", component="service")
        self._jobs = JobsRepository()
        self._repository = FlightsRepository()
        self._parser = FlightRequestParser()
        self._location_resolver = FlightLocationResolver()
        self._provider = SerpApiFlightProvider()
        self._summary_agent = FlightSummaryAgentRunner()

    async def enqueue_run(self, request: FlightSearchRunRequest, trigger: str = "api") -> TriggerFlightSearchResponse:
        from app.apps.flights.tasks import run_flights_search

        job_id = uuid4().hex
        await self._jobs.create_job(job_id=job_id, app_name="flights", trigger=trigger)
        run_flights_search.send(job_id=job_id, query=request.query, trigger=trigger)
        return TriggerFlightSearchResponse(job_id=job_id, status="queued")

    async def get_result_for_job(self, job_id: str) -> FlightSearchResultPayload | None:
        return await self._repository.get_result_for_job(job_id)

    async def get_result_or_status(self, job_id: str) -> FlightSearchResultPayload | FlightSearchPendingResponse | None:
        payload = await self._repository.get_result_for_job(job_id)
        if payload is not None:
            return payload
        job = await self._jobs.get_job(job_id)
        if job is None:
            return None
        return FlightSearchPendingResponse(
            job_id=job.job_id,
            status=job.status,
            message="Flight result is not ready yet." if job.status in {JobState.QUEUED, JobState.RUNNING} else "Flight result is unavailable.",
        )

    async def run_search(self, *, job_id: str, query: str, trigger: str) -> FlightSearchResultPayload:
        await self._jobs.update_job_status(job_id=job_id, status=JobState.RUNNING, trigger=trigger, error=None)
        self._logger.info("flight_search_started", job_id=job_id, trigger=trigger)

        parsed_request = self._parser.parse(query)
        normalized_request = self._normalize_request(parsed_request)
        normalized_offers = self.search_flights(
            origins=normalized_request.origins,
            destination=normalized_request.destination,
            departure_date=normalized_request.departure_date,
            return_date=normalized_request.return_date,
            max_stops=normalized_request.max_stops,
        )
        offers = self.rank_offers(normalized_offers, max_results=int(settings.flights.max_results))
        summary = self._summary_agent.summarize(query=query, parsed_request=normalized_request, offers=offers)
        result = FlightSearchPipelineResult(
            version=self.RESULT_VERSION,
            job_id=job_id,
            query=query,
            parsed_request=normalized_request,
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
        self._logger.info("flight_search_completed", job_id=job_id, trigger=trigger, offer_count=payload.offer_count)
        return payload

    async def mark_failed(self, *, job_id: str, trigger: str, error: str) -> None:
        await self._jobs.update_job_status(job_id=job_id, status=JobState.FAILED, trigger=trigger, error=error)
        self._logger.error("flight_search_failed", job_id=job_id, trigger=trigger, error=error)

    def search_flights(
        self,
        *,
        origins: list[str],
        destination: str,
        departure_date: str,
        return_date: str | None,
        max_stops: int | None,
    ) -> list[NormalizedFlightOffer]:
        merged: list[NormalizedFlightOffer] = []
        for origin in origins:
            merged.extend(
                self._provider.search(
                    origin=origin,
                    destination=destination,
                    departure_date=departure_date,
                    return_date=return_date,
                    currency=str(settings.flights.default_currency),
                    max_stops=max_stops,
                    max_return_option_expansions=int(settings.flights.max_return_option_expansions),
                )
            )
        return self._deduplicate_offers(merged)

    def rank_offers(self, offers: list[NormalizedFlightOffer], *, max_results: int) -> list[RankedFlightOffer]:
        validated = [NormalizedFlightOffer.model_validate(offer) for offer in offers]
        if not validated:
            return []

        price_range = self._metric_range([offer.price_total for offer in validated])
        duration_range = self._metric_range([self._total_duration(offer) for offer in validated])
        stops_range = self._metric_range([float(offer.total_stops) for offer in validated])
        ranked: list[RankedFlightOffer] = []

        for offer in validated:
            price_score = self._normalized_metric(offer.price_total, price_range)
            duration_score = self._normalized_metric(self._total_duration(offer), duration_range)
            stops_score = self._normalized_metric(float(offer.total_stops), stops_range)
            score = FlightScoreBreakdown(
                price_score=price_score,
                duration_score=duration_score,
                stops_score=stops_score,
                total_score=(0.5 * price_score) + (0.3 * duration_score) + (0.2 * stops_score),
            )
            enriched = self.normalize_offer(offer)
            enriched["score"] = score.model_dump(mode="python")
            ranked.append(RankedFlightOffer.model_validate(enriched))

        ranked.sort(key=lambda offer: (offer.score.total_score, offer.price_total, offer.ranking_duration, offer.total_stops))
        return ranked[:max_results]

    def _deduplicate_offers(self, offers: list[NormalizedFlightOffer]) -> list[NormalizedFlightOffer]:
        seen: set[tuple[str, str, float]] = set()
        deduped: list[NormalizedFlightOffer] = []
        for offer in offers:
            dedupe_key = self._offer_dedupe_key(offer.model_dump(mode="python"))
            if dedupe_key in seen:
                continue
            seen.add(dedupe_key)
            deduped.append(offer)
        return deduped

    @staticmethod
    def _metric_range(values: list[float]) -> tuple[float, float]:
        return min(values), max(values)

    @staticmethod
    def _normalized_metric(value: float, metric_range: tuple[float, float]) -> float:
        low, high = metric_range
        if high <= low:
            return 0.0
        return (value - low) / (high - low)

    def _normalize_request(self, parsed_request: ParsedFlightSearchRequest) -> ParsedFlightSearchRequest:
        origins = self._normalize_locations_to_iata(parsed_request.origins)
        destination = self._normalize_location_to_iata(parsed_request.destination)
        normalized = parsed_request.model_copy(update={"origins": origins, "destination": destination})
        return ParsedFlightSearchRequest.model_validate(normalized.model_dump(mode="python"))

    def _normalize_locations_to_iata(self, values: list[str]) -> list[str]:
        resolved: list[str] = []
        for value in values:
            candidate = value.strip()
            if not candidate:
                continue
            if re.fullmatch(r"[A-Za-z]{3}", candidate):
                resolved.append(candidate.upper())
                continue
            mapped = LOCATION_TO_IATA.get(candidate.lower())
            if mapped is not None:
                resolved.extend(mapped)
                continue
            resolved.extend(self._location_resolver.resolve(candidate))
        deduped = list(dict.fromkeys(resolved))
        if not deduped:
            raise ValueError("No valid IATA origins were resolved.")
        return deduped

    def _normalize_location_to_iata(self, value: str) -> str:
        return self._normalize_locations_to_iata([value])[0]

    @staticmethod
    def parse_clock_to_minutes(value: str | None) -> int | None:
        import re

        if not value:
            return None
        match = re.search(r"(\d{1,2}):(\d{2})", value)
        if not match:
            return None
        hours = int(match.group(1))
        minutes = int(match.group(2))
        if "PM" in value.upper() and hours != 12:
            hours += 12
        if "AM" in value.upper() and hours == 12:
            hours = 0
        if not 0 <= hours <= 23:
            return None
        return hours * 60 + minutes

    @classmethod
    def format_clock(cls, value: str | None) -> str:
        minutes = cls.parse_clock_to_minutes(value)
        if minutes is None:
            return "-"
        hours, mins = divmod(minutes, 60)
        return f"{hours:02d}:{mins:02d}"

    @staticmethod
    def format_minutes(total_minutes: int) -> str:
        if total_minutes <= 0:
            return "unknown"
        hours = total_minutes // 60
        minutes = total_minutes % 60
        if hours and minutes:
            return f"{hours}h {minutes}m"
        if hours:
            return f"{hours}h"
        return f"{minutes}m"

    @classmethod
    def format_time_range(cls, itinerary: dict | None) -> str:
        if not itinerary:
            return "-"
        segments = itinerary.get("segments", [])
        if not segments:
            return "-"
        first_segment = segments[0]
        last_segment = segments[-1]
        return f"{cls.format_clock(first_segment.get('departure'))} -> {cls.format_clock(last_segment.get('arrival'))}"

    @classmethod
    def format_leg_summary(cls, itinerary: dict | None) -> str:
        if not itinerary:
            return "-"
        time_range = cls.format_time_range(itinerary)
        duration = cls.format_minutes(int(safe_float(itinerary.get("duration_minutes", 0), 0)))
        return f"{time_range} ({duration})"

    @staticmethod
    def format_stops_label(outbound_stops: int, inbound_stops: int, has_inbound: bool) -> str:
        if not has_inbound or outbound_stops == inbound_stops:
            return str(outbound_stops)
        return f"{outbound_stops}/{inbound_stops}"

    @classmethod
    def normalize_offer(cls, offer: NormalizedFlightOffer) -> dict:
        normalized_offer = offer.model_dump(mode="python")
        itineraries = normalized_offer.get("itineraries", [])
        outbound = itineraries[0] if itineraries else {}
        inbound = itineraries[1] if len(itineraries) > 1 else {}
        duration = sum(safe_float(itinerary.get("duration_minutes", 0), 0) for itinerary in itineraries)
        stops = safe_float(normalized_offer.get("total_stops", 0))
        price = safe_float(normalized_offer.get("price_total"))
        segments = outbound.get("segments", [])
        main_airline = segments[0]["carrier"] if segments and "carrier" in segments[0] else "?"
        outbound_departure_minutes = cls.parse_clock_to_minutes(segments[0].get("departure") if segments else None)
        inbound_segments = inbound.get("segments", [])
        inbound_departure_minutes = cls.parse_clock_to_minutes(
            inbound_segments[0].get("departure") if inbound_segments else None
        )
        enriched = dict(normalized_offer)
        enriched["ranking_duration"] = duration
        enriched["ranking_stops"] = stops
        enriched["ranking_price"] = price
        enriched["main_airline"] = main_airline
        enriched["outbound_time_range"] = cls.format_time_range(outbound)
        enriched["inbound_time_range"] = cls.format_time_range(inbound)
        enriched["outbound_summary"] = cls.format_leg_summary(outbound)
        enriched["inbound_summary"] = cls.format_leg_summary(inbound)
        enriched["outbound_stops"] = int(safe_float(normalized_offer.get("outbound_stops"), 0))
        enriched["inbound_stops"] = int(safe_float(normalized_offer.get("inbound_stops"), 0))
        enriched["stops_display"] = cls.format_stops_label(
            enriched["outbound_stops"],
            enriched["inbound_stops"],
            bool(inbound),
        )
        enriched["ranking_outbound_preference"] = 0 if (
            outbound_departure_minutes is not None and outbound_departure_minutes <= 12 * 60
        ) else 1
        enriched["ranking_inbound_preference"] = 0 if (
            inbound_departure_minutes is None or inbound_departure_minutes >= 16 * 60
        ) else 1
        return enriched

    @staticmethod
    def _offer_dedupe_key(offer: dict) -> tuple[str, str, float]:
        itinerary = offer.get("itineraries", [{}])[0]
        segments = itinerary.get("segments", [])
        first_segment = segments[0] if segments else {}
        return (
            str(first_segment.get("carrier") or "").strip().upper(),
            str(first_segment.get("departure") or "").strip(),
            safe_float(offer.get("price_total")),
        )

    @staticmethod
    def _total_duration(offer: NormalizedFlightOffer) -> float:
        return sum(float(itinerary.duration_minutes) for itinerary in offer.itineraries)
