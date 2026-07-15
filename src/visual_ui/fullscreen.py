from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, QTimer
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import QApplication, QCheckBox, QLayout, QWidget


class FullscreenController(QObject):
    """Places controls over content unless they are pinned in fullscreen."""

    def __init__(self, window: QWidget, controls: QWidget, pin: QCheckBox, content_layout: QLayout) -> None:
        super().__init__(window)
        self.window = window
        self.controls = controls
        self.pin = pin
        self.content_layout = content_layout
        self.normal_margins = content_layout.contentsMargins()

        self.pin.hide()
        self.pin.toggled.connect(lambda _checked: self.update_controls_visibility())
        self.enable_mouse_tracking(window)
        self.apply_normal_layout()
        QApplication.instance().installEventFilter(self)

    def enable_mouse_tracking(self, widget: QWidget) -> None:
        widget.setMouseTracking(True)
        for child in widget.findChildren(QWidget):
            child.setMouseTracking(True)

    def set_fullscreen(self, enabled: bool) -> None:
        if enabled:
            self.pin.show()
            self.window.showFullScreen()
            QTimer.singleShot(0, self.update_controls_visibility)
            return

        self.window.showNormal()
        self.pin.blockSignals(True)
        self.pin.setChecked(False)
        self.pin.blockSignals(False)
        self.pin.hide()
        QTimer.singleShot(0, self.apply_normal_layout)

    def update_controls_visibility(self) -> None:
        if not self.window.isFullScreen():
            self.apply_normal_layout()
            return

        self.position_controls(fullscreen=True)
        if self.pin.isChecked():
            self.content_layout.setContentsMargins(0, self.controls.height(), 0, 0)
            self.controls.show()
            return

        self.content_layout.setContentsMargins(0, 0, 0, 0)
        cursor_position = self.window.mapFromGlobal(QCursor.pos())
        reveal_height = max(56, self.controls.height())
        self.controls.setVisible(cursor_position.y() <= reveal_height)

    def apply_normal_layout(self) -> None:
        self.position_controls(fullscreen=False)
        spacing = self.normal_margins.top()
        self.content_layout.setContentsMargins(
            self.normal_margins.left(),
            self.normal_margins.top() + self.controls.height() + spacing,
            self.normal_margins.right(),
            self.normal_margins.bottom(),
        )
        self.controls.show()

    def position_controls(self, *, fullscreen: bool) -> None:
        height = self.controls.sizeHint().height()
        if fullscreen:
            self.controls.setGeometry(0, 0, self.window.width(), height)
        else:
            self.controls.setGeometry(
                self.normal_margins.left(),
                self.normal_margins.top(),
                self.window.width() - self.normal_margins.left() - self.normal_margins.right(),
                height,
            )
        self.controls.raise_()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if watched is self.window and event.type() == QEvent.Resize:
            self.update_controls_visibility()
        if event.type() == QEvent.MouseMove and self.window.isFullScreen():
            self.update_controls_visibility()
        return super().eventFilter(watched, event)
