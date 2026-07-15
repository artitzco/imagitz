from __future__ import annotations

from pathlib import Path

from PySide6.QtGui import QIcon


ASSET_DIRECTORY = Path(__file__).with_name("assets")


def application_icon(name: str) -> QIcon:
    return QIcon(str(ASSET_DIRECTORY / f"{name}.svg"))
