from __future__ import annotations

import logging
from datetime import datetime

import requests
from tenacity import before_sleep_log, retry, stop_after_attempt, wait_exponential

from config import load_settings


logger = logging.getLogger(__name__)
KEYWORD = "鸡你太美"


def _build_payload(summary: str) -> dict:
    now_text = datetime.now().strftime("%Y-%m-%d %H:%M")
    return {
        "msgtype": "markdown",
        "markdown": {
            "title": f"{KEYWORD}｜今日工作日报",
            "text": (
                f"{KEYWORD}\n\n"
                f"{summary}\n\n"
                f"---\n生成时间：{now_text}"
            ),
        },
    }


@retry(
    reraise=True,
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=8),
    before_sleep=before_sleep_log(logger, logging.WARNING),
)
def _post_to_dingtalk(webhook: str, payload: dict) -> str:
    response = requests.post(webhook, json=payload, timeout=10)
    response.raise_for_status()
    try:
        data = response.json()
    except ValueError as exc:
        raise RuntimeError(f"DingTalk returned a non-JSON response: {response.text}") from exc
    if data.get("errcode") != 0:
        raise RuntimeError(f"DingTalk rejected the message: {data}")
    return f"DingTalk send succeeded: {data}"


def send_to_dingtalk(summary: str) -> str:
    if not summary.strip():
        raise ValueError("Summary is empty.")

    settings = load_settings()
    payload = _build_payload(summary)
    message_text = payload["markdown"]["text"]
    if KEYWORD not in message_text:
        raise ValueError("DingTalk keyword is missing from the markdown body.")

    result = _post_to_dingtalk(settings.dingtalk_webhook, payload)
    logger.info("DingTalk notification sent successfully")
    return result
