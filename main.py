from __future__ import annotations

import logging
import sys
from datetime import datetime

from config import load_settings, setup_logging
from graph import app


def main() -> int:
    try:
        settings = load_settings()
    except Exception as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 1

    log_path = setup_logging(settings.logs_dir)
    logger = logging.getLogger(__name__)
    logger.info("Starting daily report run for root_dir=%s", settings.root_dir)
    logger.info("Log file: %s", log_path)

    initial_state = {
        "root_dir": str(settings.root_dir),
        "run_date": datetime.now().strftime("%Y-%m-%d"),
        "errors": [],
    }

    try:
        result = app.invoke(initial_state)
    except Exception:
        logger.exception("Daily report run failed")
        return 1

    send_result = result.get("send_result", "No send result returned.")
    logger.info("Daily report finished: %s", send_result)
    print(send_result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
