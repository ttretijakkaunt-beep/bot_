"""Запускает код урока внутри отдельного экземпляра собранного приложения."""

from __future__ import annotations

import runpy
import sys
from pathlib import Path


def run_script(script_path: str) -> int:
    """Выполнить временный файл в worker-режиме PyInstaller-сборки."""
    path = Path(script_path)
    if not path.is_file():
        print("Не найден файл с кодом урока.", file=sys.stderr)
        return 1

    # В Windows стандартная кодировка консоли может быть не UTF-8.
    for stream_name in ("stdin", "stdout", "stderr"):
        stream = getattr(sys, stream_name, None)
        if stream is not None and hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except (OSError, ValueError):
                pass

    sys.argv = [str(path)]
    try:
        runpy.run_path(str(path), run_name="__main__")
    except SystemExit as exc:
        if exc.code is None:
            return 0
        if isinstance(exc.code, int):
            return exc.code
        print(exc.code, file=sys.stderr)
        return 1
    return 0
