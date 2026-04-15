from __future__ import annotations

import json
from pathlib import Path

import yaml

from app.apps.telegram_deals.schemas import CrewDealMatches, DealMatch, ParsedDealMessage
from app.core.config import BASE_DIR, settings


class DealInterestAgentRunner:
    def __init__(self) -> None:
        config = settings.telegram_deals
        agents_path = BASE_DIR / config.crew_agents_path
        tasks_path = BASE_DIR / config.crew_tasks_path
        self._agents_config = yaml.safe_load(agents_path.read_text(encoding="utf-8"))
        self._tasks_config = yaml.safe_load(tasks_path.read_text(encoding="utf-8"))

    def evaluate(self, deals: list[ParsedDealMessage]) -> list[DealMatch]:
        if not deals:
            return []

        from crewai import Agent, Crew, LLM, Process, Task

        llm = LLM(
            model=f"openai/{settings.telegram_deals.openai_model}",
            api_key=settings.openai_api_key,
            temperature=0.1,
        )

        agent_config = self._agents_config["agents"]["relevance"]
        task_config = self._tasks_config["tasks"]["evaluate_deals"]
        prompt_path = BASE_DIR / task_config["prompt_path"]
        prompt_template = prompt_path.read_text(encoding="utf-8")

        deals_by_index = {deal.index: deal for deal in deals}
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
                interests=", ".join(task_config["interests"]),
                exclusions=", ".join(task_config["exclusions"]),
                schema=json.dumps(CrewDealMatches.model_json_schema(), ensure_ascii=True),
                deals=json.dumps([deal.model_dump(mode="json") for deal in deals], ensure_ascii=True),
            ),
            expected_output=task_config["expected_output"],
            agent=agent,
            output_pydantic=CrewDealMatches,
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
            parsed = result.pydantic
        elif result.json_dict is not None:
            parsed = CrewDealMatches.model_validate(result.json_dict)
        else:
            parsed = CrewDealMatches.model_validate_json(result.raw)
        normalized: list[DealMatch] = []
        for match in parsed.matches:
            source = deals_by_index.get(match.message_index)
            if source is None:
                continue
            normalized.append(
                match.model_copy(
                    update={
                        "price": source.price,
                        "discount_percent": source.discount_percent,
                        "link": source.link,
                    }
                )
            )
        min_confidence = float(task_config["min_confidence"])
        return [match for match in normalized if match.confidence >= min_confidence]
