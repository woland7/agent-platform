from app.apps.flights.provider import SerpApiFlightProvider


def test_provider_normalizes_partial_response():
    provider = SerpApiFlightProvider()

    response = {
        "best_flights": [
            {
                "price": {"raw": 199, "currency": "CHF"},
                "flights": [
                    {
                        "departure_airport": {"id": "ZRH", "time": "08:10"},
                        "arrival_airport": {"id": "LIS", "time": "10:35"},
                        "airline": "TAP",
                        "flight_number": "TP931",
                        "duration": 145,
                    }
                ],
            },
            {
                "price": None,
                "flights": [{}],
            },
        ]
    }

    collected = provider._collect_flights(response)
    outbound = provider._normalize_itinerary(collected[0]["flights"])
    offer = provider._build_offer(price_total=199.0, price_currency="CHF", itineraries=[outbound])

    assert len(collected) == 2
    assert outbound is not None
    assert offer is not None
    assert offer.price_total == 199.0
    assert offer.itineraries[0].segments[0].origin == "ZRH"


def test_provider_retries_until_success(monkeypatch):
    provider = SerpApiFlightProvider()
    attempts = {"count": 0}

    class FakeGoogleSearch:
        def __init__(self, _params):
            pass

        def get_dict(self):
            attempts["count"] += 1
            if attempts["count"] < 2:
                raise RuntimeError("temporary error")
            return {"best_flights": []}

    monkeypatch.setattr("app.apps.flights.provider.sleep", lambda _seconds: None)

    result = provider._fetch_with_retry(FakeGoogleSearch, {"engine": "google_flights"})

    assert result == {"best_flights": []}
    assert attempts["count"] == 2


def test_provider_uses_total_duration_including_layovers():
    provider = SerpApiFlightProvider()

    itinerary = provider._normalize_itinerary(
        [
            {
                "departure_airport": {"id": "MXP", "time": "10:00"},
                "arrival_airport": {"id": "DXB", "time": "18:00"},
                "airline": "Emirates",
                "flight_number": "EK92",
                "duration": 360,
            },
            {
                "departure_airport": {"id": "DXB", "time": "21:30"},
                "arrival_airport": {"id": "DPS", "time": "11:00"},
                "airline": "Emirates",
                "flight_number": "EK368",
                "duration": 540,
            },
        ],
        total_duration=1560,
    )

    assert itinerary is not None
    assert itinerary["duration_minutes"] == 1560
