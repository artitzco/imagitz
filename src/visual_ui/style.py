from __future__ import annotations

from PySide6.QtWidgets import QStyle, QToolButton, QWidget


WINDOW_STYLE = """
QWidget {
    background: #15191d;
    color: #e8edf2;
    font-family: "Segoe UI";
    font-size: 13px;
}
QFrame#controls {
    background: #22282f;
    border: 0;
    border-bottom: 1px solid #39434d;
    border-radius: 0;
}
QFrame#controls QLabel {
    background: transparent;
    border: 0;
}
QLabel#control_label {
    color: #b8c3cd;
    font-weight: 600;
    font-size: 12px;
    padding: 0 1px 0 4px;
}
QLabel#status_label {
    color: #aebbc6;
    padding: 0 4px;
}
QComboBox {
    min-height: 30px;
    background: #171c21;
    border: 1px solid #485563;
    border-radius: 5px;
    padding: 0 26px 0 9px;
}
QComboBox:hover, QComboBox:focus {
    border-color: #6aa4d9;
}
QComboBox::drop-down {
    border: 0;
    width: 24px;
}
QComboBox QAbstractItemView {
    background: #22282f;
    border: 1px solid #485563;
    selection-background-color: #315f87;
}
QToolButton {
    min-width: 32px;
    min-height: 32px;
    background: #2c353e;
    border: 1px solid #4b5966;
    border-radius: 5px;
    padding: 2px;
}
QToolButton:hover {
    background: #3a4855;
    border-color: #75aee0;
}
QToolButton:pressed, QToolButton:checked {
    background: #285d85;
    border-color: #8bc4f2;
}
QCheckBox {
    color: #c4d0da;
    padding: 0 4px;
}
QCheckBox::indicator {
    width: 15px;
    height: 15px;
}
QScrollArea {
    background: #050607;
    border: 0;
}
"""


def apply_window_style(window: QWidget) -> None:
    window.setStyleSheet(WINDOW_STYLE)


def tool_button(parent: QWidget, icon: QStyle.StandardPixmap, tooltip: str, *, checkable: bool = False) -> QToolButton:
    button = QToolButton(parent)
    button.setIcon(parent.style().standardIcon(icon))
    button.setToolTip(tooltip)
    button.setCheckable(checkable)
    return button
