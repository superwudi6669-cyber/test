from __future__ import annotations

import logging
from pathlib import Path

from langchain_openai import ChatOpenAI
from tenacity import before_sleep_log, retry, stop_after_attempt, wait_exponential

from config import load_settings
from state import AgentState, FileChange


logger = logging.getLogger(__name__)
EMPTY_SUMMARY = "今日无任何文件变更，项目处于稳定状态。"


def _read_prompt(prompt_path: Path) -> str:
    return prompt_path.read_text(encoding="utf-8").strip()


def _render_changes(changes: list[FileChange]) -> str:
    lines = []
    for change in changes:
        lines.append(
            f"- {change['rel_path']} | 修改时间: {change['mtime']} | 大小: {change['size_kb']} KB"
        )
    return "\n".join(lines)


def _extract_content(response) -> str:
    content = response.content
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        text_parts = []
        for item in content:
            if isinstance(item, dict) and item.get("type") == "text":
                text_parts.append(item.get("text", ""))
        return "\n".join(part.strip() for part in text_parts if part.strip()).strip()
    return str(content).strip()


@retry(
    reraise=True,
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=8),
    before_sleep=before_sleep_log(logger, logging.WARNING),
)
def _invoke_summary(llm: ChatOpenAI, prompt: str):
    return llm.invoke(prompt)


def summarizer_node(state: AgentState) -> AgentState:
    changes = state.get("changes_list")
    if changes is None:
        raise ValueError("changes_list is missing from the state.")

    if not changes:
        logger.info("No file changes found, using the fixed empty summary")
        return {"summary_text": EMPTY_SUMMARY}

    settings = load_settings()
    prompt_path = settings.prompts_dir / "daily_summary.txt"
    prompt_template = _read_prompt(prompt_path)
    prompt = prompt_template.format(
        run_date=state.get("run_date", ""),
        changes_text=_render_changes(changes),
    )

    llm = ChatOpenAI(
        base_url=settings.cpamc_base_url,
        api_key=settings.cpamc_api_key,
        model=settings.model_name,
        temperature=0,
    )
    try:
        response = _invoke_summary(llm, prompt)
    except Exception as exc:
        message = str(exc)
        if "127.0.0.1:8317" in settings.cpamc_base_url or "Connection" in message:
            raise RuntimeError(
                "Failed to reach CPAMC. Confirm the local CPAMC service is running "
                f"at {settings.cpamc_base_url} inside the same WSL environment."
            ) from exc
        raise
    summary_text = _extract_content(response)
    if not summary_text:
        raise RuntimeError("LLM returned an empty summary.")

    usage = getattr(response, "usage_metadata", None) or getattr(
        response, "response_metadata", {}
    )
    if usage:
        logger.info("LLM usage metadata: %s", usage)
    logger.info("Summarizer node produced a summary with %s characters", len(summary_text))
    return {"summary_text": summary_text}
