from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from datetime import datetime
from functools import lru_cache
from logging.handlers import RotatingFileHandler
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Settings:
    root_dir: Path
    cpamc_base_url: str
    cpamc_api_key: str
    model_name: str
    dingtalk_webhook: str
    ignored_dirs: tuple[str, ...]
    ignored_globs: tuple[str, ...]
    prompts_dir: Path
    logs_dir: Path


def _required_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(
            f"Missing required environment variable {name}. "
            "Activate the project virtualenv before running."
        )
    return value


def _csv_env(name: str, default: str) -> tuple[str, ...]:
    raw_value = os.environ.get(name, default)
    items = [item.strip() for item in raw_value.split(",")]
    return tuple(item for item in items if item)


@lru_cache(maxsize=1)
def load_settings() -> Settings:
    root_dir = Path(_required_env("ROOT_DIR")).expanduser().resolve()
    if not root_dir.exists():
        raise RuntimeError(f"ROOT_DIR does not exist: {root_dir}")
    if not root_dir.is_dir():
        raise RuntimeError(f"ROOT_DIR is not a directory: {root_dir}")

    return Settings(
        root_dir=root_dir,
        cpamc_base_url=_required_env("CPAMC_BASE_URL"),
        cpamc_api_key=_required_env("CPAMC_API_KEY"),
        model_name=_required_env("MODEL_NAME"),
        dingtalk_webhook=_required_env("DINGTALK_WEBHOOK"),
        ignored_dirs=_csv_env(
            "IGNORED_DIRS",
            ".git,node_modules,.venv,__pycache__,dist,build,.idea",
        ),
        ignored_globs=_csv_env("IGNORED_GLOBS", "*.pyc"),
        prompts_dir=PROJECT_ROOT / "prompts",
        logs_dir=PROJECT_ROOT / "logs",
    )


def setup_logging(logs_dir: Path) -> Path:
    logs_dir.mkdir(parents=True, exist_ok=True)
    run_date = datetime.now().strftime("%Y-%m-%d")
    log_path = logs_dir / f"daily_report_{run_date}.log"

    root_logger = logging.getLogger()
    if root_logger.handlers:
        return log_path

    root_logger.setLevel(logging.INFO)
    formatter = logging.Formatter(
        "%(asctime)s %(levelname)s [%(name)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = RotatingFileHandler(
        log_path,
        maxBytes=1_000_000,
        backupCount=7,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)

    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)

    root_logger.addHandler(file_handler)
    root_logger.addHandler(stream_handler)
    return log_path

