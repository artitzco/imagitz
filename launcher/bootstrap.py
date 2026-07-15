from __future__ import annotations

import ctypes
import importlib
import os
import subprocess
import sys
import traceback
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
VENV_DIRECTORY = ROOT / ".venv" / "Scripts"


def run_gui(module_name: str, app_name: str) -> None:
    os.chdir(ROOT)
    pythonw = VENV_DIRECTORY / "pythonw.exe"

    if Path(sys.executable).resolve() != pythonw.resolve():
        if not pythonw.exists():
            show_error("Virtual environment not found", install_message())
            return
        subprocess.Popen([str(pythonw), "-m", module_name], cwd=ROOT)
        return

    try:
        importlib.import_module(module_name).main()
    except Exception:
        show_error(f"Could not open {app_name}", traceback.format_exc())


def run_console(module_name: str) -> None:
    os.chdir(ROOT)
    python = VENV_DIRECTORY / "python.exe"

    if Path(sys.executable).resolve() != python.resolve():
        if not python.exists():
            raise SystemExit(install_message())
        subprocess.run([str(python), "-m", module_name], check=False, cwd=ROOT)
        return

    importlib.import_module(module_name).main()


def install_message() -> str:
    return (
        ".venv\\Scripts\\python.exe does not exist. Create the environment and install the project with:\n\n"
        "python -m venv .venv\n"
        ".\\.venv\\Scripts\\python.exe -m pip install -e ."
    )


def show_error(title: str, message: str) -> None:
    ctypes.windll.user32.MessageBoxW(None, message, title, 0x10)
