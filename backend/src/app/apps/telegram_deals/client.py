from __future__ import annotations

from pathlib import Path

from telethon import TelegramClient, types, utils
from telethon.errors import RPCError, SessionPasswordNeededError

from app.apps.telegram_deals.errors import TelegramDealsConfigurationError
from app.apps.telegram_deals.parser import build_telegram_message
from app.apps.telegram_deals.schemas import TelegramMessage
from app.core.config import settings


class TelegramMessageClient:
    def __init__(self) -> None:
        config = settings.telegram_deals
        if not settings.get("telegram_api_id") or not settings.get("telegram_api_hash") or not settings.get("telegram_channel"):
            raise TelegramDealsConfigurationError(
                "Telegram Deals is not configured. Set TELEGRAM_API_ID, TELEGRAM_API_HASH, and TELEGRAM_CHANNEL."
            )
        session_name = self._prepare_runtime_session(config.session_name, str(config.session_dir))
        self._client = TelegramClient(
            session=session_name,
            api_id=settings.telegram_api_id,
            api_hash=settings.telegram_api_hash,
        )

    @staticmethod
    def _prepare_runtime_session(session_name: str, session_dir: str) -> str:
        session_path = Path(session_dir) / f"{session_name}.session"
        session_path.parent.mkdir(parents=True, exist_ok=True)
        if not session_path.is_file():
            raise TelegramDealsConfigurationError(
                f"Telegram Deals session file is missing. Complete Telegram login so {session_path} exists."
            )
        return str(session_path.with_suffix(""))

    async def fetch_messages(self) -> list[TelegramMessage]:
        try:
            await self._client.start()
        except SessionPasswordNeededError as exc:
            raise RuntimeError(
                "Telegram authentication requires an account password. Complete the first login interactively."
            ) from exc
        except RPCError as exc:
            raise RuntimeError(f"Telegram authentication failed: {exc}") from exc

        try:
            entity = await self._resolve_channel_entity()
            messages: list[TelegramMessage] = []
            async for message in self._client.iter_messages(entity, limit=settings.telegram_deals.batch_size):
                text = getattr(message, "message", None)
                if not text or not text.strip():
                    continue
                link = _extract_message_link(message, text)
                built = build_telegram_message(index=len(messages), raw_text=text, link=link)
                if built is not None:
                    messages.append(built)
            return messages
        finally:
            await self._client.disconnect()

    async def _resolve_channel_entity(self):
        configured = str(settings.telegram_channel).strip()
        if not _looks_like_numeric_entity(configured):
            return configured
        numeric_value = int(configured)
        if not configured.startswith("-100"):
            try:
                return await self._client.get_entity(numeric_value)
            except (ValueError, RPCError):
                async for dialog in self._client.iter_dialogs():
                    entity = dialog.entity
                    if isinstance(entity, types.Channel) and entity.id == numeric_value:
                        return entity
                raise RuntimeError("Unable to resolve TELEGRAM_CHANNEL from numeric value.")
        try:
            resolved_id, peer_type = utils.resolve_id(numeric_value)
        except ValueError as exc:
            raise RuntimeError(f"Invalid TELEGRAM_CHANNEL value: {configured}") from exc
        if peer_type is not types.PeerChannel:
            return int(configured)
        peer = types.PeerChannel(resolved_id)
        try:
            return await self._client.get_entity(peer)
        except (ValueError, RPCError):
            async for dialog in self._client.iter_dialogs():
                entity = dialog.entity
                if isinstance(entity, types.Channel) and entity.id == resolved_id:
                    return entity
        raise RuntimeError("Unable to resolve TELEGRAM_CHANNEL as a Telegram channel entity.")


def _looks_like_numeric_entity(value: str) -> bool:
    stripped = value.strip()
    if not stripped:
        return False
    return stripped[1:].isdigit() if stripped.startswith("-") else stripped.isdigit()


def _extract_message_link(message, text: str) -> str | None:
    entity_link = _extract_entity_link(message, text)
    if entity_link:
        return entity_link
    button_link = _extract_button_link(message)
    if button_link:
        return button_link
    webpage = getattr(getattr(message, "media", None), "webpage", None)
    webpage_url = getattr(webpage, "url", None)
    if isinstance(webpage_url, str) and webpage_url.strip():
        return webpage_url.strip()
    return None


def _extract_entity_link(message, text: str) -> str | None:
    entities = getattr(message, "entities", None) or []
    for entity in entities:
        if isinstance(entity, types.MessageEntityTextUrl):
            url = getattr(entity, "url", None)
            if isinstance(url, str) and url.strip():
                return url.strip()
        if isinstance(entity, types.MessageEntityUrl):
            offset = getattr(entity, "offset", 0)
            length = getattr(entity, "length", 0)
            candidate = text[offset : offset + length].strip()
            if candidate:
                return candidate
    return None


def _extract_button_link(message) -> str | None:
    markup = getattr(message, "reply_markup", None)
    rows = getattr(markup, "rows", None) or []
    for row in rows:
        buttons = getattr(row, "buttons", None) or []
        for button in buttons:
            url = getattr(button, "url", None)
            if isinstance(url, str) and url.strip():
                return url.strip()
    return None

