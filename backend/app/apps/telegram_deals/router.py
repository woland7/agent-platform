from __future__ import annotations

import asyncio
import json

from app.apps.telegram_deals.service import TelegramDealsService
from app.core.config import settings
from app.db.state import get_redis
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse


router = APIRouter()
service = TelegramDealsService()


@router.get("/results")
async def get_results() -> dict:
    return await service.get_latest_payload()


@router.post("/runs")
async def trigger_run() -> dict:
    return (await service.enqueue_run()).model_dump(mode="json")


@router.get("/events")
async def stream_results(request: Request) -> StreamingResponse:
    redis_client = get_redis()
    channel = str(settings.telegram_deals.events_channel)

    async def event_stream():
        initial_payload = await service.get_latest_payload()
        yield f"event: results\ndata: {json.dumps(initial_payload, ensure_ascii=False)}\n\n"

        pubsub = redis_client.pubsub()
        await pubsub.subscribe(channel)
        try:
            while True:
                if await request.is_disconnected():
                    break
                message = await pubsub.get_message(ignore_subscribe_messages=True, timeout=15.0)
                if message is None:
                    yield ": keep-alive\n\n"
                    await asyncio.sleep(0)
                    continue
                yield f"event: results\ndata: {message['data']}\n\n"
        finally:
            await pubsub.unsubscribe(channel)
            await pubsub.aclose()

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@router.get("/jobs/{job_id}")
async def get_job(job_id: str) -> dict:
    job = await service.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return job
