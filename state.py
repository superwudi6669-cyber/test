from __future__ import annotations

from typing import TypedDict


class FileChange(TypedDict):
    rel_path: str
    mtime: str
    size_kb: float


class AgentState(TypedDict, total=False):
    root_dir: str
    run_date: str
    changes_list: list[FileChange]
    summary_text: str
    send_result: str
    errors: list[str]

