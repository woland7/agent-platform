from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class TrainSearchRunRequest(BaseModel):
    query: str = Field(min_length=3, max_length=500)


class ParsedTrainSearchRequest(BaseModel):
    origin: str = Field(min_length=2, max_length=128)
    destination: str = Field(min_length=2, max_length=128)
    departure_date: str
    departure_time: str | None = None
    adults: int = Field(default=1, ge=1, le=9)
    direct_only: bool = False


class TrainSegment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    origin: str
    destination: str
    departure: str
    arrival: str
    train_category: str | None = None
    train_number: str | None = None
    duration_minutes: int = Field(default=0, ge=0)


class NormalizedTrainOffer(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: str = Field(min_length=1, max_length=32)
    provider_solution_id: str = Field(min_length=1, max_length=128)
    origin: str
    destination: str
    departure_time: str
    arrival_time: str
    duration_minutes: int = Field(ge=0)
    price_total: float = Field(gt=0)
    price_currency: str = Field(min_length=1, max_length=8)
    change_count: int = Field(ge=0)
    train_categories: list[str] = Field(default_factory=list)
    segments: list[TrainSegment] = Field(min_length=1)


class TrainScoreBreakdown(BaseModel):
    model_config = ConfigDict(extra="forbid")

    price_score: float = Field(ge=0.0)
    duration_score: float = Field(ge=0.0)
    change_score: float = Field(ge=0.0)
    total_score: float = Field(ge=0.0)


class RankedTrainOffer(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: str
    provider_solution_id: str
    origin: str
    destination: str
    departure_time: str
    arrival_time: str
    duration_minutes: int
    price_total: float
    price_currency: str
    change_count: int
    train_categories: list[str]
    segments: list[TrainSegment]
    ranking_price: float
    ranking_duration: float
    ranking_changes: float
    main_operator: str
    departure_clock: str
    arrival_clock: str
    duration_display: str
    change_label: str
    summary: str
    score: TrainScoreBreakdown


class TrainSummary(BaseModel):
    overview: str
    highlights: list[str] = Field(default_factory=list)


class TrainSearchResultPayload(BaseModel):
    version: str
    job_id: str
    query: str
    parsed_request: ParsedTrainSearchRequest
    offers: list[RankedTrainOffer]
    offer_count: int
    summary: TrainSummary
    generated_at: str


class TrainSearchPipelineResult(BaseModel):
    version: str
    job_id: str
    query: str
    parsed_request: ParsedTrainSearchRequest
    offers: list[RankedTrainOffer]
    summary: TrainSummary
    generated_at: datetime


class TrainSearchPendingResponse(BaseModel):
    job_id: str
    status: str
    message: str


class TriggerTrainSearchResponse(BaseModel):
    job_id: str
    status: str
    app_name: str = "trains"
