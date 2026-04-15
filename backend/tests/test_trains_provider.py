from app.apps.trains.provider import TrenitaliaTrainProvider


def test_provider_normalizes_trenitalia_solution():
    provider = TrenitaliaTrainProvider()

    raw = {
        "solution": {
            "id": "solution-1",
            "origin": "Genova Brignole",
            "destination": "Milano Centrale",
            "departureTime": "2026-04-18T17:18:00.000+02:00",
            "arrivalTime": "2026-04-18T19:35:00.000+02:00",
            "price": {"amount": 14.25, "currency": "EUR"},
            "trains": [
                {"trainCategory": "Regionale Veloce", "description": "2138"},
                {"trainCategory": "Regionale Veloce", "description": "3079"},
            ],
            "nodes": [
                {
                    "origin": "Genova Brignole",
                    "destination": "Arquata Scrivia",
                    "departureTime": "2026-04-18T17:18:00.000+02:00",
                    "arrivalTime": "2026-04-18T17:59:00.000+02:00",
                    "train": {"trainCategory": "Regionale Veloce", "description": "2138"},
                },
                {
                    "origin": "Arquata Scrivia",
                    "destination": "Milano Centrale",
                    "departureTime": "2026-04-18T18:16:00.000+02:00",
                    "arrivalTime": "2026-04-18T19:35:00.000+02:00",
                    "train": {"trainCategory": "Regionale Veloce", "description": "3079"},
                },
            ],
        }
    }

    offer = provider._normalize_offer(raw)

    assert offer is not None
    assert offer.provider == "trenitalia"
    assert offer.change_count == 1
    assert offer.duration_minutes == 120
    assert offer.segments[0].train_number == "2138"


def test_provider_formats_departure_timestamp_with_default_time():
    provider = TrenitaliaTrainProvider()

    timestamp = provider._format_departure_timestamp("2026-04-18", None)

    assert timestamp == "2026-04-18T09:00:00.000"
