from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class FlightSearchRunRequest(BaseModel):
    query: str = Field(min_length=3, max_length=500)


class ParsedFlightSearchRequest(BaseModel):
    origins: list[str] = Field(min_length=1)
    destination: str = Field(min_length=3, max_length=64)
    departure_date: str
    return_date: str | None = None
    adults: int = Field(default=1, ge=1, le=9)
    max_stops: int | None = Field(default=None, ge=0, le=2)


class FlightSegment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    origin: str | None = None
    destination: str | None = None
    departure: str | None = None
    arrival: str | None = None
    carrier: str | None = None
    flight_number: str | None = None
    duration_minutes: int = Field(default=0, ge=0)


class FlightItinerary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    duration_minutes: int = Field(default=0, ge=0)
    segments: list[FlightSegment] = Field(min_length=1)


class NormalizedFlightOffer(BaseModel):
    model_config = ConfigDict(extra="forbid")

    price_total: float = Field(gt=0)
    price_currency: str = Field(min_length=1, max_length=8)
    itineraries: list[FlightItinerary] = Field(min_length=1)
    total_stops: int = Field(ge=0)
    outbound_stops: int = Field(ge=0)
    inbound_stops: int = Field(ge=0)


class FlightScoreBreakdown(BaseModel):
    model_config = ConfigDict(extra="forbid")

    price_score: float = Field(ge=0.0)
    duration_score: float = Field(ge=0.0)
    stops_score: float = Field(ge=0.0)
    total_score: float = Field(ge=0.0)


class RankedFlightOffer(BaseModel):
    model_config = ConfigDict(extra="forbid")

    price_total: float
    price_currency: str
    itineraries: list[FlightItinerary]
    total_stops: int
    outbound_stops: int
    inbound_stops: int
    ranking_duration: float
    ranking_stops: float
    ranking_price: float
    ranking_outbound_preference: int
    ranking_inbound_preference: int
    main_airline: str
    outbound_time_range: str
    inbound_time_range: str
    outbound_summary: str
    inbound_summary: str
    stops_display: str
    score: FlightScoreBreakdown


class FlightSummary(BaseModel):
    overview: str
    highlights: list[str] = []


class FlightSearchResultPayload(BaseModel):
    version: str
    job_id: str
    query: str
    parsed_request: ParsedFlightSearchRequest
    offers: list[RankedFlightOffer]
    offer_count: int
    summary: FlightSummary
    generated_at: str


class FlightSearchPipelineResult(BaseModel):
    version: str
    job_id: str
    query: str
    parsed_request: ParsedFlightSearchRequest
    offers: list[RankedFlightOffer]
    summary: FlightSummary
    generated_at: datetime


class FlightSearchPendingResponse(BaseModel):
    job_id: str
    status: str
    message: str


class TriggerFlightSearchResponse(BaseModel):
    job_id: str
    status: str
    app_name: str = "flights"
