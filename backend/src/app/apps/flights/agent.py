from __future__ import annotations

import json
import math
import re
from datetime import date
from typing import Any

from pydantic import BaseModel

from app.apps.flights.errors import FlightsConfigurationError, FlightsValidationError
from app.apps.flights.schemas import (
    FlightSummary,
    ParsedFlightSearchRequest,
    RankedFlightOffer,
)
from app.core.config import settings
from app.runtime.assets import load_prompt_template, load_yaml_configs


def safe_float(value: Any, default: float = math.inf) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def extract_json_block(text: str) -> dict[str, Any]:
    cleaned = text.strip()
    if cleaned.startswith("{") and cleaned.endswith("}"):
        return json.loads(cleaned)
    fenced_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, re.DOTALL)
    if fenced_match:
        return json.loads(fenced_match.group(1))
    fallback_match = re.search(r"(\{.*\})", cleaned, re.DOTALL)
    if fallback_match:
        return json.loads(fallback_match.group(1))
    raise FlightsValidationError("Could not extract JSON from flight request parser output.")


class FlightRequestParser:
    def __init__(self) -> None:
        self._prompt_template = load_prompt_template(f"{settings.flights.prompts_dir}/parse_trip_request/v1.md")

    def parse(self, user_text: str) -> ParsedFlightSearchRequest:
        if not settings.get("openai_api_key"):
            raise FlightsConfigurationError("Flights parser is not configured. Set OPENAI_API_KEY.")
        try:
            from openai import OpenAI
        except ImportError as exc:
            raise FlightsConfigurationError("OpenAI dependency is not installed.") from exc

        client = OpenAI(api_key=settings.openai_api_key)
        prompt = self._prompt_template.format(today=date.today().isoformat(), user_request=user_text)
        response = client.responses.create(
            model=settings.flights.openai_model,
            input=prompt,
        )
        data = extract_json_block(response.output_text)
        if "origins" not in data and "origin" in data:
            data["origins"] = [data["origin"]]
        return ParsedFlightSearchRequest.model_validate(data)


class FlightLocationResolution(BaseModel):
    codes: list[str]


class FlightLocationResolver:
    def __init__(self) -> None:
        self._prompt_template = load_prompt_template(f"{settings.flights.prompts_dir}/resolve_location_to_iata/v1.md")

    def resolve(self, location: str) -> list[str]:
        if not settings.get("openai_api_key"):
            raise FlightsConfigurationError("Flights location resolver is not configured. Set OPENAI_API_KEY.")
        try:
            from openai import OpenAI
        except ImportError as exc:
            raise FlightsConfigurationError("OpenAI dependency is not installed.") from exc

        client = OpenAI(api_key=settings.openai_api_key)
        prompt = self._prompt_template.format(location=location)
        response = client.responses.create(
            model=settings.flights.openai_model,
            input=prompt,
        )
        data = extract_json_block(response.output_text)
        parsed = FlightLocationResolution.model_validate(data)
        codes = [code.strip().upper() for code in parsed.codes if re.fullmatch(r"[A-Za-z]{3}", code.strip())]
        if not codes:
            raise FlightsValidationError(f"Could not resolve '{location}' to an IATA code.")
        return list(dict.fromkeys(codes))


class FlightSummaryAgentRunner:
    def __init__(self) -> None:
        self._agents_config, self._tasks_config = load_yaml_configs(
            agents_path=str(settings.flights.crew_agents_path),
            tasks_path=str(settings.flights.crew_tasks_path),
        )

    def summarize(self, *, query: str, parsed_request: ParsedFlightSearchRequest, offers: list[RankedFlightOffer]) -> FlightSummary:
        if not offers:
            return FlightSummary(overview="No flights matched the current search.", highlights=[])
        if not settings.get("openai_api_key"):
            return FlightSummary(
                overview="Top flight options were ranked deterministically. Summary agent is not configured.",
                highlights=[],
            )

        from crewai import Agent, Crew, LLM, Process, Task

        task_config = self._tasks_config["tasks"]["summarize_results"]
        agent_config = self._agents_config["agents"]["travel_planner"]
        prompt_template = load_prompt_template(task_config["prompt_path"])
        llm = LLM(
            model=f"openai/{settings.flights.openai_model}",
            api_key=settings.openai_api_key,
            temperature=0.1,
        )
        agent = Agent(
            role=agent_config["role"],
            goal=agent_config["goal"],
            backstory=agent_config["backstory"],
            allow_delegation=False,
            verbose=False,
            llm=llm,
        )
        task = Task(
            description=prompt_template.format(
                query=query,
                parsed_request=json.dumps(parsed_request.model_dump(mode="json"), ensure_ascii=True),
                offers=json.dumps([offer.model_dump(mode="json") for offer in offers], ensure_ascii=True),
                schema=json.dumps(FlightSummary.model_json_schema(), ensure_ascii=True),
            ),
            expected_output=task_config["expected_output"],
            agent=agent,
            output_pydantic=FlightSummary,
        )
        crew = Crew(
            agents=[agent],
            tasks=[task],
            process=Process.sequential,
            verbose=False,
            tracing=False,
        )
        result = crew.kickoff()
        if result.pydantic is not None:
            return result.pydantic
        if result.json_dict is not None:
            return FlightSummary.model_validate(result.json_dict)
        return FlightSummary.model_validate_json(result.raw)
