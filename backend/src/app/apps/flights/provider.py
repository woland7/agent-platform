from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeoutError
from time import sleep
from typing import Any

from pydantic import ValidationError

from app.apps.flights.errors import FlightsConfigurationError, FlightsProviderError
from app.apps.flights.schemas import NormalizedFlightOffer
from app.core.config import settings


class SerpApiFlightProvider:
    def search(
        self,
        *,
        origin: str,
        destination: str,
        departure_date: str,
        return_date: str | None = None,
        currency: str,
        max_stops: int | None = None,
        max_return_option_expansions: int,
        progress_callback: Any = None,
    ) -> list[NormalizedFlightOffer]:
        try:
            from serpapi import GoogleSearch
        except ImportError as exc:
            raise FlightsConfigurationError("SerpApi dependency is not installed.") from exc

        api_key = settings.get("serpapi_api_key")
        if not api_key:
            raise FlightsConfigurationError("Flights provider is not configured. Set SERPAPI_KEY.")

        params: dict[str, Any] = {
            "engine": "google_flights",
            "departure_id": origin,
            "arrival_id": destination,
            "outbound_date": departure_date,
            "currency": currency,
            "hl": str(settings.flights.google_language),
            "gl": str(settings.flights.google_market),
            "deep_search": "true",
            "show_hidden": "true",
            "api_key": api_key,
        }
        if return_date:
            params["type"] = "1"
            params["return_date"] = return_date
        else:
            params["type"] = "2"

        stops_map = {0: "1", 1: "2", 2: "3"}
        if max_stops is not None and max_stops in stops_map:
            params["stops"] = stops_map[max_stops]

        results = self._fetch_with_retry(GoogleSearch, params)
        flights = self._collect_flights(results)
        normalized: list[NormalizedFlightOffer] = []

        for index, flight in enumerate(flights, start=1):
            outbound_itinerary = self._normalize_itinerary(
                flight.get("flights", []),
                total_duration=flight.get("total_duration"),
            )
            price_total, price_currency = self._extract_price(flight.get("price"), currency)
            if outbound_itinerary is None or price_total is None:
                continue

            departure_token = flight.get("departure_token")
            if return_date and departure_token and index <= max_return_option_expansions:
                if progress_callback:
                    progress_callback(
                        f"Searching flights... expanding return options {index}/{min(len(flights), max_return_option_expansions)} for {origin}"
                    )
                return_params = dict(params)
                return_params["departure_token"] = departure_token
                return_results = self._fetch_with_retry(GoogleSearch, return_params)
                return_flights = self._collect_flights(return_results)
                if return_flights:
                    for return_flight in return_flights:
                        inbound_itinerary = self._normalize_itinerary(
                            return_flight.get("flights", []),
                            total_duration=return_flight.get("total_duration"),
                        )
                        combined_price, combined_currency = self._extract_price(return_flight.get("price"), price_currency)
                        if inbound_itinerary is None or combined_price is None:
                            continue
                        candidate = self._build_offer(
                            price_total=combined_price,
                            price_currency=combined_currency,
                            itineraries=[outbound_itinerary, inbound_itinerary],
                        )
                        if candidate is not None:
                            normalized.append(candidate)
                    continue
            elif return_date and departure_token and progress_callback and index == max_return_option_expansions + 1:
                progress_callback(
                    f"Searching flights... limiting return expansion to first {max_return_option_expansions} outbound options for {origin}"
                )

            candidate = self._build_offer(
                price_total=price_total,
                price_currency=price_currency,
                itineraries=[outbound_itinerary],
            )
            if candidate is not None:
                normalized.append(candidate)

        return normalized

    def _fetch_with_retry(self, google_search_cls, params: dict[str, Any]) -> dict[str, Any]:
        max_retries = max(int(settings.flights.provider_max_retries), 1)
        timeout_seconds = float(settings.flights.provider_timeout_seconds)
        retry_delay = float(settings.flights.provider_retry_delay_seconds)
        last_error: Exception | None = None

        for attempt in range(1, max_retries + 1):
            try:
                return self._fetch_once(google_search_cls, params=params, timeout_seconds=timeout_seconds)
            except FlightsProviderError as exc:
                last_error = exc
                if attempt == max_retries:
                    break
                sleep(retry_delay)

        raise FlightsProviderError(f"Flights provider request failed after {max_retries} attempt(s): {last_error}")

    @staticmethod
    def _fetch_once(google_search_cls, *, params: dict[str, Any], timeout_seconds: float) -> dict[str, Any]:
        def execute_request() -> dict[str, Any]:
            return google_search_cls(params).get_dict()

        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(execute_request)
            try:
                results = future.result(timeout=timeout_seconds)
            except FutureTimeoutError as exc:
                raise FlightsProviderError(f"Flights provider timed out after {timeout_seconds} seconds.") from exc
            except Exception as exc:
                raise FlightsProviderError(f"Flights provider request failed: {exc}") from exc

        if not isinstance(results, dict):
            raise FlightsProviderError("Flights provider returned a non-object response.")
        if results.get("error"):
            raise FlightsProviderError(f"SerpApi error: {results['error']}")
        return results

    @staticmethod
    def _normalize_itinerary(legs: list[dict[str, Any]], *, total_duration: Any = None) -> dict[str, Any] | None:
        segments: list[dict[str, Any]] = []
        in_air_duration = 0
        for leg in legs:
            departure_airport = leg.get("departure_airport") or {}
            arrival_airport = leg.get("arrival_airport") or {}
            origin = departure_airport.get("id")
            destination = arrival_airport.get("id")
            departure = departure_airport.get("time")
            arrival = arrival_airport.get("time")
            if not any([origin, destination, departure, arrival]):
                continue
            leg_duration = _to_int(leg.get("duration"), default=0)
            in_air_duration += leg_duration
            segments.append(
                {
                    "origin": origin,
                    "destination": destination,
                    "departure": departure,
                    "arrival": arrival,
                    "carrier": leg.get("airline"),
                    "flight_number": leg.get("flight_number"),
                    "duration_minutes": leg_duration,
                }
            )
        if not segments:
            return None
        normalized_total_duration = _to_int(total_duration, default=in_air_duration)
        if normalized_total_duration < in_air_duration:
            normalized_total_duration = in_air_duration
        return {"duration_minutes": normalized_total_duration, "segments": segments}

    @staticmethod
    def _count_stops(itinerary: dict[str, Any]) -> int:
        return max(len(itinerary.get("segments", [])) - 1, 0)

    @staticmethod
    def _extract_price(raw_price: Any, currency: str) -> tuple[float | None, str]:
        if isinstance(raw_price, dict):
            value = raw_price.get("raw") or raw_price.get("value")
            return _to_float(value), str(raw_price.get("currency", currency) or currency)
        return _to_float(raw_price), currency

    @staticmethod
    def _collect_flights(results: dict[str, Any]) -> list[dict[str, Any]]:
        best = results.get("best_flights") or []
        other = results.get("other_flights") or []
        return [flight for flight in best + other if isinstance(flight, dict)]

    @classmethod
    def _build_offer(
        cls,
        *,
        price_total: float,
        price_currency: str,
        itineraries: list[dict[str, Any]],
    ) -> NormalizedFlightOffer | None:
        outbound_stops = cls._count_stops(itineraries[0])
        inbound_stops = cls._count_stops(itineraries[1]) if len(itineraries) > 1 else 0
        try:
            return NormalizedFlightOffer.model_validate(
                {
                    "price_total": price_total,
                    "price_currency": price_currency,
                    "itineraries": itineraries,
                    "total_stops": max(outbound_stops, inbound_stops),
                    "outbound_stops": outbound_stops,
                    "inbound_stops": inbound_stops,
                }
            )
        except ValidationError:
            return None


def _to_float(value: Any) -> float | None:
    try:
        if value is None:
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _to_int(value: Any, *, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default
