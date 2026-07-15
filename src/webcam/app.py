from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

import cv2
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QBrush, QColor, QImage, QKeyEvent, QPixmap
from PySide6.QtMultimedia import QMediaDevices
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QStyle,
    QVBoxLayout,
    QWidget,
)

from visual_ui import FullscreenController, application_icon, apply_window_style, tool_button


REFRESH_CAMERAS = "__refresh_cameras__"

RESOLUTIONS = {
    "640x480": (640, 480),
    "1280x720": (1280, 720),
    "1920x1080": (1920, 1080),
    "2560x1440": (2560, 1440),
    "3840x2160": (3840, 2160),
}

FPS_OPTIONS = ("5", "10", "15", "24", "25", "30", "50", "60", "120")
CAPTURE_DIR = Path("captures")


class WebcamApp(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Imagitz Webcam")
        self.setWindowIcon(application_icon("webcam"))
        self.resize(960, 640)

        self.cap: cv2.VideoCapture | None = None
        self.last_frame = None

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_frame)

        self._build_ui()
        apply_window_style(self)
        self.fullscreen = FullscreenController(self, self.controls_frame, self.pin_controls, self.layout())
        self.populate_camera_menu()
        self.open_camera()

    def _build_ui(self) -> None:
        self.camera_menu = QComboBox()
        self.camera_menu.setMinimumWidth(220)
        self.camera_menu.currentIndexChanged.connect(lambda _index: self.handle_camera_selection())

        self.resolution_menu = QComboBox()
        self.resolution_menu.setMinimumWidth(124)
        self.resolution_menu.setMaximumWidth(148)
        self.resolution_menu.addItems(RESOLUTIONS.keys())
        self.resolution_menu.setCurrentText("1920x1080")
        self.resolution_menu.currentTextChanged.connect(lambda _text: self.apply_settings())

        self.fps_menu = QComboBox()
        self.fps_menu.setMinimumWidth(72)
        self.fps_menu.setMaximumWidth(88)
        self.fps_menu.addItems(FPS_OPTIONS)
        self.fps_menu.setCurrentText("30")
        self.fps_menu.currentTextChanged.connect(lambda _text: self.apply_settings())
        self.fps_menu.currentTextChanged.connect(lambda _text: self.update_timer())

        capture_button = tool_button(self, QStyle.SP_DialogSaveButton, "Capture image")
        capture_button.clicked.connect(self.capture_preview)

        self.fullscreen_button = tool_button(self, QStyle.SP_TitleBarMaxButton, "Fullscreen", checkable=True)
        self.fullscreen_button.toggled.connect(self.set_fullscreen)

        self.pin_controls = QCheckBox("Keep controls visible")

        self.status_label = QLabel("Starting camera...")
        self.status_label.setObjectName("status_label")
        self.status_label.setMinimumWidth(150)
        self.status_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)

        controls = QHBoxLayout()
        controls.setContentsMargins(10, 6, 10, 6)
        controls.setSpacing(8)
        camera_label = QLabel("Camera")
        camera_label.setObjectName("control_label")
        resolution_label = QLabel("Resolution")
        resolution_label.setObjectName("control_label")
        fps_label = QLabel("FPS")
        fps_label.setObjectName("control_label")
        camera_label.setBuddy(self.camera_menu)
        resolution_label.setBuddy(self.resolution_menu)
        fps_label.setBuddy(self.fps_menu)
        controls.addWidget(camera_label)
        controls.addWidget(self.camera_menu)
        controls.addWidget(resolution_label)
        controls.addWidget(self.resolution_menu)
        controls.addWidget(fps_label)
        controls.addWidget(self.fps_menu)
        controls.addWidget(capture_button)
        controls.addWidget(self.fullscreen_button)
        controls.addWidget(self.pin_controls)
        controls.addStretch()
        controls.addWidget(self.status_label)

        self.controls_frame = QFrame(self)
        self.controls_frame.setObjectName("controls")
        self.controls_frame.setLayout(controls)

        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setStyleSheet("background: black;")
        self.image_label.setMinimumSize(320, 240)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.image_label, stretch=1)

    def populate_camera_menu(self) -> None:
        self.camera_menu.blockSignals(True)
        self.camera_menu.clear()

        for camera_index, camera_name in enumerate(self.available_camera_names()):
            self.camera_menu.addItem(camera_name, camera_index)

        if self.camera_menu.count() == 0:
            self.camera_menu.addItem("Camera 0", 0)

        self.camera_menu.insertSeparator(self.camera_menu.count())
        self.camera_menu.addItem("Refresh cameras...", REFRESH_CAMERAS)
        self.camera_menu.blockSignals(False)

    def available_camera_names(self) -> list[str]:
        directshow_names = self.directshow_camera_names()
        if directshow_names:
            return directshow_names
        return [camera.description() for camera in QMediaDevices.videoInputs()]

    def directshow_camera_names(self) -> list[str]:
        try:
            from pygrabber.dshow_graph import FilterGraph
        except ImportError:
            return []

        graph = FilterGraph()
        return list(graph.get_input_devices())

    def refresh_cameras(self) -> None:
        current_camera = self.camera_menu.currentData()
        self.populate_camera_menu()

        if current_camera is not None and current_camera != REFRESH_CAMERAS:
            index = self.camera_menu.findData(current_camera)
            if index >= 0:
                self.camera_menu.setCurrentIndex(index)

        if self.camera_menu.currentData() == REFRESH_CAMERAS:
            self.camera_menu.setCurrentIndex(0)

        self.open_camera()

    def handle_camera_selection(self) -> None:
        if self.camera_menu.currentData() == REFRESH_CAMERAS:
            self.refresh_cameras()
            return
        self.open_camera()

    def open_camera(self) -> None:
        self.timer.stop()
        if self.cap is not None:
            self.cap.release()
            self.cap = None

        camera_data = self.camera_menu.currentData()
        if camera_data == REFRESH_CAMERAS:
            return

        camera_index = int(camera_data or 0)
        camera_name = self.camera_menu.currentText()
        self.status_label.setText(f"Opening {camera_name}...")
        self.cap = cv2.VideoCapture(camera_index, cv2.CAP_DSHOW)
        if not self.cap.isOpened():
            self.mark_current_camera_unavailable()
            QMessageBox.critical(self, "Camera unavailable", "Could not open the webcam/capture device.")
            self.status_label.setText("Camera unavailable")
            return

        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        self.apply_settings()
        self.update_timer()

    def mark_current_camera_unavailable(self) -> None:
        index = self.camera_menu.currentIndex()
        if index < 0:
            return

        current_text = self.camera_menu.currentText()
        if "unavailable" not in current_text.lower():
            self.camera_menu.setItemText(index, f"{current_text} (unavailable)")
        self.camera_menu.setItemData(index, QBrush(QColor("red")), Qt.ForegroundRole)

    def apply_settings(self) -> None:
        if self.cap is None:
            return

        width, height = RESOLUTIONS[self.resolution_menu.currentText()]
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        self.cap.set(cv2.CAP_PROP_FPS, int(self.fps_menu.currentText()))

        actual_width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        actual_height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        actual_fps = self.cap.get(cv2.CAP_PROP_FPS)
        self.status_label.setText(f"{actual_width}x{actual_height} @ {actual_fps:.0f} FPS")

    def update_timer(self) -> None:
        delay_ms = max(1, int(1000 / int(self.fps_menu.currentText())))
        self.timer.start(delay_ms)

    def update_frame(self) -> None:
        if self.cap is None or not self.cap.isOpened():
            return

        ok, frame = self.cap.read()
        if not ok:
            return

        self.last_frame = frame
        self.show_frame(frame)

    def show_frame(self, frame) -> None:
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        height, width, channels = rgb.shape
        bytes_per_line = channels * width
        image = QImage(rgb.data, width, height, bytes_per_line, QImage.Format_RGB888).copy()
        pixmap = QPixmap.fromImage(image).scaled(
            self.image_label.size(),
            Qt.KeepAspectRatio,
            Qt.FastTransformation,
        )
        self.image_label.setPixmap(pixmap)

    def capture_preview(self) -> None:
        if self.last_frame is None:
            return
        self.save_frame(self.last_frame, "preview")

    def save_frame(self, frame, suffix: str) -> None:
        CAPTURE_DIR.mkdir(exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        path = CAPTURE_DIR / f"capture_{suffix}_{timestamp}.png"
        ok = cv2.imwrite(str(path), frame, [cv2.IMWRITE_PNG_COMPRESSION, 0])
        if ok:
            self.status_label.setText(f"Saved: {path}")
        else:
            QMessageBox.critical(self, "Save error", f"Could not save {path}")

    def set_fullscreen(self, enabled: bool) -> None:
        self.fullscreen.set_fullscreen(enabled)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key_F11:
            self.fullscreen_button.setChecked(not self.isFullScreen())
            return
        if event.key() == Qt.Key_Escape and self.isFullScreen():
            self.fullscreen_button.setChecked(False)
            return
        if event.key() == Qt.Key_Space:
            self.capture_preview()
            return
        super().keyPressEvent(event)

    def closeEvent(self, event) -> None:
        self.timer.stop()
        if self.cap is not None:
            self.cap.release()
        event.accept()


def main() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    window = WebcamApp()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
