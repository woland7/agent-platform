from pathlib import Path

from dynaconf import Dynaconf, Validator


BASE_DIR = Path(__file__).resolve().parents[3]

settings = Dynaconf(
    envvar_prefix="AGENT_PLATFORM",
    settings_files=[BASE_DIR / "settings.toml"],
    environments=False,
    load_dotenv=True,
    validators=[
        Validator("api_prefix", default="/api"),
        Validator("log_level", default="INFO"),
        Validator("frontend_origin", default="http://localhost:5173"),
        Validator("redis_url", must_exist=True),
        Validator("postgres_dsn", must_exist=True),
        Validator("telegram_api_id", default=None),
        Validator("telegram_api_hash", default=None),
        Validator("telegram_channel", default=None),
        Validator("openai_api_key", default=None),
        Validator("telegram_deals.batch_size", default=100),
        Validator("telegram_deals.min_discount", default=50),
        Validator("telegram_deals.interval_minutes", default=60),
        Validator("telegram_deals.events_channel", default="telegram_deals:events"),
        Validator("telegram_deals.session_name", default="telegram_deals"),
        Validator("telegram_deals.session_dir", default="/var/lib/agent-platform/telegram"),
        Validator("telegram_deals.crew_agents_path", must_exist=True),
        Validator("telegram_deals.crew_tasks_path", must_exist=True),
        Validator("telegram_deals.prompts_dir", must_exist=True),
        Validator("serpapi_api_key", default=None),
        Validator("flights.openai_model", default="gpt-4o-mini"),
        Validator("flights.default_currency", default="CHF"),
        Validator("flights.google_market", default="ch"),
        Validator("flights.google_language", default="en"),
        Validator("flights.max_results", default=5),
        Validator("flights.max_return_option_expansions", default=8),
        Validator("flights.provider_timeout_seconds", default=20),
        Validator("flights.provider_max_retries", default=3),
        Validator("flights.provider_retry_delay_seconds", default=1),
        Validator("flights.crew_agents_path", must_exist=True),
        Validator("flights.crew_tasks_path", must_exist=True),
        Validator("flights.prompts_dir", must_exist=True),
        Validator("trains.openai_model", default="gpt-4o-mini"),
        Validator("trains.default_departure_time", default="09:00"),
        Validator("trains.max_results", default=5),
        Validator("trains.search_limit", default=10),
        Validator("trains.provider_timeout_seconds", default=20),
        Validator("trains.provider_max_retries", default=3),
        Validator("trains.provider_retry_delay_seconds", default=1),
        Validator("trains.crew_agents_path", must_exist=True),
        Validator("trains.crew_tasks_path", must_exist=True),
        Validator("trains.prompts_dir", must_exist=True),
    ],
)

settings.validators.validate()
