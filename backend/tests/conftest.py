import os
import sys
from pathlib import Path

import pytest


BACKEND_DIR = Path(__file__).resolve().parents[1]
SRC_DIR = BACKEND_DIR / "src"

sys.path.insert(0, str(SRC_DIR))

os.environ.setdefault("AGENT_PLATFORM_POSTGRES_DSN", "postgresql+psycopg://agent_platform:agent_platform@localhost:5432/agent_platform")
os.environ.setdefault("AGENT_PLATFORM_REDIS_URL", "redis://localhost:6379/15")
os.environ.setdefault("AGENT_PLATFORM_FRONTEND_ORIGIN", "http://localhost:5173")
os.environ.setdefault("TELEGRAM_API_ID", "")
os.environ.setdefault("TELEGRAM_API_HASH", "")
os.environ.setdefault("TELEGRAM_CHANNEL", "")
os.environ.setdefault("OPENAI_API_KEY", "")


class FakePubSub:
    async def subscribe(self, _channel: str) -> None:
        return None

    async def get_message(self, ignore_subscribe_messages: bool = True, timeout: float = 15.0):
        return None

    async def unsubscribe(self, _channel: str) -> None:
        return None

    async def aclose(self) -> None:
        return None


class FakeRedis:
    def __init__(self) -> None:
        self.published: list[tuple[str, str]] = []
        self.values: dict[str, str] = {}

    async def ping(self) -> bool:
        return True

    async def publish(self, channel: str, payload: str) -> None:
        self.published.append((channel, payload))

    async def get(self, key: str) -> str | None:
        return self.values.get(key)

    async def set(self, key: str, value: str) -> None:
        self.values[key] = value

    def pubsub(self) -> FakePubSub:
        return FakePubSub()


@pytest.fixture()
def fake_redis(monkeypatch: pytest.MonkeyPatch) -> FakeRedis:
    redis = FakeRedis()
    monkeypatch.setattr("app.routes.get_redis", lambda: redis)
    monkeypatch.setattr("app.db.state.get_redis", lambda: redis)
    monkeypatch.setattr("app.apps.telegram_deals.repository.get_redis", lambda: redis)
    monkeypatch.setattr("app.apps.telegram_deals.router.get_redis", lambda: redis)
    return redis
