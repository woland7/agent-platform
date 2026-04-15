from __future__ import annotations

import asyncio
from pathlib import Path

from telethon import TelegramClient

from app.core.config import settings
from app.core.logging import configure_logging, get_logger


configure_logging(settings.log_level)
logger = get_logger().bind(app_name="telegram_deals", component="login")


async def main() -> None:
    api_id = settings.get("telegram_api_id")
    api_hash = settings.get("telegram_api_hash")
    session_dir = Path(str(settings.telegram_deals.session_dir))
    session_name = str(settings.telegram_deals.session_name)
    session_path = session_dir / f"{session_name}.session"

    if not api_id or not api_hash:
        raise RuntimeError("Set TELEGRAM_API_ID and TELEGRAM_API_HASH before creating the Telegram session.")

    session_dir.mkdir(parents=True, exist_ok=True)

    client = TelegramClient(str(session_path.with_suffix("")), api_id=api_id, api_hash=api_hash)
    await client.start()
    me = await client.get_me()
    await client.disconnect()

    logger.info(
        "telegram_session_created",
        session_path=str(session_path),
        authenticated_as=getattr(me, "username", None) or getattr(me, "phone", "unknown"),
    )


if __name__ == "__main__":
    asyncio.run(main())
