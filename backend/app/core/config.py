from pathlib import Path

from dynaconf import Dynaconf, Validator


BASE_DIR = Path(__file__).resolve().parents[2]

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
        Validator("telegram_api_id", must_exist=True),
        Validator("telegram_api_hash", must_exist=True),
        Validator("telegram_channel", must_exist=True),
        Validator("openai_api_key", must_exist=True),
        Validator("telegram_deals.batch_size", default=100),
        Validator("telegram_deals.min_discount", default=50),
        Validator("telegram_deals.interval_minutes", default=60),
        Validator("telegram_deals.output_json_path", default="data/telegram_deals/results.json"),
        Validator("telegram_deals.results_redis_key", default="telegram_deals:latest_result"),
        Validator("telegram_deals.events_channel", default="telegram_deals:events"),
        Validator("telegram_deals.jobs_prefix", default="jobs:telegram_deals"),
        Validator("telegram_deals.session_name", default="telegram_deals"),
        Validator("telegram_deals.crew_agents_path", must_exist=True),
        Validator("telegram_deals.crew_tasks_path", must_exist=True),
        Validator("telegram_deals.prompts_dir", must_exist=True),
    ],
)

settings.validators.validate()
