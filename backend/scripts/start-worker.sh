#!/bin/sh
set -eu

cd /app/backend
uv run python -c "import asyncio; from app.db.session import init_db; asyncio.run(init_db())"
uv run python -m app.apps.telegram_deals.scheduler &
exec uv run dramatiq app.apps.telegram_deals.tasks app.apps.flights.tasks app.apps.trains.tasks
