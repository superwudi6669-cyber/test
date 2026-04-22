from __future__ import annotations

import fnmatch
import logging
import os
import time
from datetime import datetime
from pathlib import Path

from config import load_settings
from state import FileChange


logger = logging.getLogger(__name__)


def _should_ignore_dir(name: str, ignored_dirs: tuple[str, ...]) -> bool:
    return name in ignored_dirs


def _should_ignore_file(rel_path: str, ignored_globs: tuple[str, ...]) -> bool:
    path_name = Path(rel_path).name
    return any(
        fnmatch.fnmatch(rel_path, pattern) or fnmatch.fnmatch(path_name, pattern)
        for pattern in ignored_globs
    )


def _scan_dir(
    current_dir: Path,
    root_dir: Path,
    target_date: str,
    ignored_dirs: tuple[str, ...],
    ignored_globs: tuple[str, ...],
    changes: list[FileChange],
) -> None:
    try:
        with os.scandir(current_dir) as entries:
            for entry in sorted(entries, key=lambda item: item.name):
                entry_path = Path(entry.path)
                rel_path = entry_path.relative_to(root_dir).as_posix()

                try:
                    if entry.is_dir(follow_symlinks=False):
                        if _should_ignore_dir(entry.name, ignored_dirs):
                            continue
                        _scan_dir(
                            current_dir=entry_path,
                            root_dir=root_dir,
                            target_date=target_date,
                            ignored_dirs=ignored_dirs,
                            ignored_globs=ignored_globs,
                            changes=changes,
                        )
                        continue

                    if not entry.is_file(follow_symlinks=False):
                        continue
                    if _should_ignore_file(rel_path, ignored_globs):
                        continue

                    stats = entry.stat(follow_symlinks=False)
                except PermissionError:
                    logger.warning("Skipping unreadable path: %s", entry_path)
                    continue

                mtime = datetime.fromtimestamp(stats.st_mtime)
                if mtime.strftime("%Y-%m-%d") != target_date:
                    continue

                changes.append(
                    {
                        "rel_path": rel_path,
                        "mtime": mtime.strftime("%Y-%m-%d %H:%M:%S"),
                        "size_kb": round(stats.st_size / 1024, 2),
                    }
                )
    except PermissionError:
        logger.warning("Skipping unreadable directory: %s", current_dir)


def scan_today_changes(root_dir: str) -> list[FileChange]:
    settings = load_settings()
    root_path = Path(root_dir).expanduser().resolve()
    if not root_path.exists():
        raise FileNotFoundError(f"Scan root does not exist: {root_path}")

    start_time = time.perf_counter()
    target_date = datetime.now().strftime("%Y-%m-%d")
    changes: list[FileChange] = []

    _scan_dir(
        current_dir=root_path,
        root_dir=root_path,
        target_date=target_date,
        ignored_dirs=settings.ignored_dirs,
        ignored_globs=settings.ignored_globs,
        changes=changes,
    )
    changes.sort(key=lambda item: item["rel_path"])

    duration = time.perf_counter() - start_time
    logger.info(
        "Scan finished in %.2fs, found %s changed files under %s",
        duration,
        len(changes),
        root_path,
    )
    return changes
