"""Точка входа приложения и worker-режим для Windows-сборки."""

from __future__ import annotations

import sys


WORKER_ARGUMENT = "--python-start-worker"


def main() -> int:
    if len(sys.argv) >= 2 and sys.argv[1] == WORKER_ARGUMENT:
        if len(sys.argv) != 3:
            print("Worker получил неверные аргументы.", file=sys.stderr)
            return 2
        from python_learning_app.worker import run_script

        return run_script(sys.argv[2])

    _hide_console_window()
    from python_learning_app.app import main as launch_app

    launch_app()
    return 0


def _hide_console_window() -> None:
    """PyInstaller собирается с консолью ради worker-процесса; скрываем её в UI."""
    if sys.platform != "win32" or not getattr(sys, "frozen", False):
        return
    try:
        import ctypes

        console = ctypes.windll.kernel32.GetConsoleWindow()
        if console:
            ctypes.windll.user32.ShowWindow(console, 0)
    except (AttributeError, OSError):
        pass


if __name__ == "__main__":
    raise SystemExit(main())
