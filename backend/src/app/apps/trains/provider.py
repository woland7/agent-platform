from __future__ import annotations

from time import sleep
from uuid import uuid4

import httpx

from app.apps.trains.errors import TrainsProviderError, TrainsValidationError
from app.apps.trains.schemas import NormalizedTrainOffer
from app.core.config import settings


class TrenitaliaTrainProvider:
    BASE_URL = "https://www.lefrecce.it"
    LANDING_PATH = "/Channels.Website.WEB/"
    DEFAULT_CHANNEL_PATH = "/Channels.Website.BFF.WEB/website/channel/default"
    LOCATIONS_PATH = "/Channels.Website.BFF.WEB/website/locations/search"
    SOLUTIONS_PATH = "/Channels.Website.BFF.WEB/website/ticket/solutions"

    def search(
        self,
        *,
        origin: str,
        destination: str,
        departure_date: str,
        departure_time: str | None,
        adults: int,
        direct_only: bool,
        limit: int,
    ) -> list[NormalizedTrainOffer]:
        max_retries = max(int(settings.trains.provider_max_retries), 1)
        retry_delay = float(settings.trains.provider_retry_delay_seconds)
        last_error: Exception | None = None

        for attempt in range(1, max_retries + 1):
            try:
                return self._search_once(
                    origin=origin,
                    destination=destination,
                    departure_date=departure_date,
                    departure_time=departure_time,
                    adults=adults,
                    direct_only=direct_only,
                    limit=limit,
                )
            except Exception as exc:
                last_error = exc
                if attempt == max_retries:
                    break
                sleep(retry_delay)

        raise TrainsProviderError(f"Trenitalia provider request failed after {max_retries} attempt(s): {last_error}")

    def _search_once(
        self,
        *,
        origin: str,
        destination: str,
        departure_date: str,
        departure_time: str | None,
        adults: int,
        direct_only: bool,
        limit: int,
    ) -> list[NormalizedTrainOffer]:
        timeout_seconds = float(settings.trains.provider_timeout_seconds)
        with httpx.Client(
            base_url=self.BASE_URL,
            follow_redirects=True,
            timeout=timeout_seconds,
            headers={"user-agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/146.0.0.0 Safari/537.36"},
        ) as client:
            client.get(self.LANDING_PATH)
            csrf_token = uuid4().hex
            channel_id = self._fetch_channel_id(client, csrf_token=csrf_token)
            common_headers = self._build_headers(channel_id=channel_id, csrf_token=csrf_token)
            origin_location = self._resolve_location(client, query=origin, headers=common_headers)
            destination_location = self._resolve_location(client, query=destination, headers=common_headers)
            payload = {
                "departureLocationId": int(origin_location["id"]),
                "arrivalLocationId": int(destination_location["id"]),
                "departureTime": self._format_departure_timestamp(departure_date, departure_time),
                "adults": adults,
                "children": 0,
                "criteria": {
                    "frecceOnly": False,
                    "regionalOnly": False,
                    "intercityOnly": False,
                    "tourismOnly": False,
                    "noChanges": direct_only,
                    "order": "DEPARTURE_DATE",
                    "offset": 0,
                    "limit": limit,
                },
                "advancedSearchRequest": {
                    "bestFare": False,
                    "bikeFilter": False,
                    "forwardDiscountCodes": [],
                },
            }
            response = client.post(self.SOLUTIONS_PATH, headers=common_headers, json=payload)
            response.raise_for_status()
            data = response.json()
            solutions = data.get("solutions") or []
            normalized: list[NormalizedTrainOffer] = []
            for item in solutions:
                candidate = self._normalize_offer(item)
                if candidate is not None:
                    normalized.append(candidate)
            return normalized

    def _fetch_channel_id(self, client: httpx.Client, *, csrf_token: str) -> int:
        headers = self._build_headers(channel_id="undefined", csrf_token=csrf_token, accept="*/*")
        response = client.get(self.DEFAULT_CHANNEL_PATH, headers=headers)
        response.raise_for_status()
        data = response.json()
        channel_id = data.get("id")
        if not isinstance(channel_id, int):
            raise TrainsProviderError("Trenitalia channel bootstrap did not return a valid channel id.")
        return channel_id

    def _resolve_location(self, client: httpx.Client, *, query: str, headers: dict[str, str]) -> dict:
        response = client.get(self.LOCATIONS_PATH, headers=headers, params={"name": query, "limit": 10})
        response.raise_for_status()
        candidates = response.json()
        if not isinstance(candidates, list) or not candidates:
            raise TrainsValidationError(f"Could not resolve train station '{query}'.")
        lowered = query.strip().casefold()
        for candidate in candidates:
            display_name = str(candidate.get("displayName") or candidate.get("name") or "").strip().casefold()
            name = str(candidate.get("name") or "").strip().casefold()
            if lowered in {display_name, name}:
                return candidate
        return candidates[0]

    def _build_headers(self, *, channel_id: int | str, csrf_token: str, accept: str = "application/json, application/pdf, text/calendar") -> dict[str, str]:
        return {
            "x-csrf-token": csrf_token,
            "x-requested-with": "Fetch",
            "channel": str(channel_id),
            "content-type": "application/json",
            "accept": accept,
            "origin": self.BASE_URL,
            "referer": f"{self.BASE_URL}{self.LANDING_PATH}",
        }

    @staticmethod
    def _format_departure_timestamp(departure_date: str, departure_time: str | None) -> str:
        normalized_time = departure_time or str(settings.trains.default_departure_time)
        hours, minutes = normalized_time.split(":", maxsplit=1)
        return f"{departure_date}T{int(hours):02d}:{int(minutes):02d}:00.000"

    @classmethod
    def _normalize_offer(cls, item: dict) -> NormalizedTrainOffer | None:
        solution = item.get("solution") or {}
        price = solution.get("price") or {}
        amount = price.get("amount")
        if amount in (None, "", 0):
            return None
        segments = cls._normalize_segments(solution.get("nodes") or [])
        if not segments:
            return None
        categories = []
        for train in solution.get("trains") or []:
            category = str(train.get("trainCategory") or train.get("acronym") or "").strip()
            if category:
                categories.append(category)
        return NormalizedTrainOffer.model_validate(
            {
                "provider": "trenitalia",
                "provider_solution_id": solution.get("id"),
                "origin": solution.get("origin"),
                "destination": solution.get("destination"),
                "departure_time": solution.get("departureTime"),
                "arrival_time": solution.get("arrivalTime"),
                "duration_minutes": cls._duration_from_segments(segments),
                "price_total": amount,
                "price_currency": price.get("currency") or "EUR",
                "change_count": max(len(segments) - 1, 0),
                "train_categories": list(dict.fromkeys(categories)),
                "segments": segments,
            }
        )

    @classmethod
    def _normalize_segments(cls, nodes: list[dict]) -> list[dict]:
        segments: list[dict] = []
        for node in nodes:
            train = node.get("train") or {}
            segments.append(
                {
                    "origin": node.get("origin"),
                    "destination": node.get("destination"),
                    "departure": node.get("departureTime"),
                    "arrival": node.get("arrivalTime"),
                    "train_category": train.get("trainCategory") or train.get("acronym"),
                    "train_number": train.get("description") or train.get("name"),
                    "duration_minutes": cls._duration_minutes(node.get("departureTime"), node.get("arrivalTime")),
                }
            )
        return [segment for segment in segments if all([segment["origin"], segment["destination"], segment["departure"], segment["arrival"]])]

    @staticmethod
    def _duration_from_segments(segments: list[dict]) -> int:
        return sum(int(segment.get("duration_minutes", 0)) for segment in segments)

    @staticmethod
    def _duration_minutes(start: str | None, end: str | None) -> int:
        if not start or not end:
            return 0
        from datetime import datetime

        start_dt = datetime.fromisoformat(start)
        end_dt = datetime.fromisoformat(end)
        return max(int((end_dt - start_dt).total_seconds() // 60), 0)
