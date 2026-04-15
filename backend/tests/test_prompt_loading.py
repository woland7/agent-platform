def test_telegram_prompt_and_yaml_loading():
    from app.apps.telegram_deals.agent import DealInterestAgentRunner

    runner = DealInterestAgentRunner()

    assert "agents" in runner._agents_config
    assert "relevance" in runner._agents_config["agents"]
    assert "tasks" in runner._tasks_config
    assert "evaluate_deals" in runner._tasks_config["tasks"]


def test_flights_prompt_and_yaml_loading():
    from app.apps.flights.agent import FlightRequestParser, FlightSummaryAgentRunner

    parser = FlightRequestParser()
    runner = FlightSummaryAgentRunner()

    assert "Today is {today}." in parser._prompt_template
    assert "agents" in runner._agents_config
    assert "travel_planner" in runner._agents_config["agents"]
    assert "tasks" in runner._tasks_config
    assert "summarize_results" in runner._tasks_config["tasks"]


def test_trains_prompt_and_yaml_loading():
    from app.apps.trains.agent import TrainRequestParser, TrainSummaryAgentRunner

    parser = TrainRequestParser()
    runner = TrainSummaryAgentRunner()

    assert "Today is {today}." in parser._prompt_template
    assert "agents" in runner._agents_config
    assert "rail_planner" in runner._agents_config["agents"]
    assert "tasks" in runner._tasks_config
    assert "summarize_results" in runner._tasks_config["tasks"]
