from __future__ import annotations

import logging

from state import AgentState
from tools.notifier import send_to_dingtalk


logger = logging.getLogger(__name__)


def notifier_node(state: AgentState) -> AgentState:
    summary = state.get("summary_text")
    if not summary:
        raise ValueError("summary_text is missing from the state.")

    send_result = send_to_dingtalk(summary)
    logger.info("Notifier node finished")
    return {"send_result": send_result}

