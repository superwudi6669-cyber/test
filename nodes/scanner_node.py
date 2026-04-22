from __future__ import annotations

import logging
from datetime import datetime

from config import load_settings
from state import AgentState
from tools.scanner import scan_today_changes


logger = logging.getLogger(__name__)


def scanner_node(state: AgentState) -> AgentState:
    settings = load_settings()
    root_dir = state.get("root_dir") or str(settings.root_dir)
    run_date = state.get("run_date") or datetime.now().strftime("%Y-%m-%d")
    changes = scan_today_changes(root_dir)
    logger.info("Scanner node produced %s changes", len(changes))
    return {
        "root_dir": root_dir,
        "run_date": run_date,
        "changes_list": changes,
        "errors": state.get("errors", []),
    }

