from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from app.core.config import BASE_DIR


def _resolve_runtime_path(path_value: str) -> Path:
    return BASE_DIR / path_value


def load_yaml_configs(*, agents_path: str, tasks_path: str) -> tuple[dict[str, Any], dict[str, Any]]:
    agents_config = yaml.safe_load(_resolve_runtime_path(agents_path).read_text(encoding="utf-8"))
    tasks_config = yaml.safe_load(_resolve_runtime_path(tasks_path).read_text(encoding="utf-8"))
    return agents_config, tasks_config


def load_prompt_template(path_value: str) -> str:
    return _resolve_runtime_path(path_value).read_text(encoding="utf-8")
