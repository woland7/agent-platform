from datetime import datetime

from pydantic import BaseModel, Field


class TelegramMessage(BaseModel):
    index: int
    raw_text: str
    normalized_text: str
    link: str | None = None


class ParsedDealMessage(BaseModel):
    index: int
    text: str
    discount_percent: int = Field(ge=0, le=100)
    price: str | None = None
    original_price: str | None = None
    link: str | None = None


class DealMatch(BaseModel):
    message_index: int
    product_name: str
    category: str
    price: str | None = None
    discount_percent: int = Field(ge=0, le=100)
    link: str | None = None
    confidence: float = Field(ge=0.0, le=1.0)


class CrewDealMatches(BaseModel):
    matches: list[DealMatch]


class PipelineResult(BaseModel):
    generated_at: datetime
    matches: list[DealMatch]


class LatestResultsPayload(BaseModel):
    generated_at: str | None
    matches: list[DealMatch]
    matched_count: int


class TriggerRunResponse(BaseModel):
    job_id: str
    status: str
    app_name: str = "telegram_deals"


class JobStatus(BaseModel):
    job_id: str
    app_name: str
    status: str
    trigger: str
    created_at: str
    updated_at: str
    error: str | None = None
    matched_count: int | None = None
