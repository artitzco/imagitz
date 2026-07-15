from __future__ import annotations

import sys
from collections import OrderedDict
from concurrent.futures import Future, ThreadPoolExecutor
from pathlib import Path

from PySide6.QtCore import QEvent, QObject, QPoint, QSize, QTimer, Qt, Signal
from PySide6.QtGui import (
    QDragEnterEvent,
    QDropEvent,
    QImage,
    QImageReader,
    QKeyEvent,
    QKeySequence,
    QMouseEvent,
    QPixmap,
    QWheelEvent,
)
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QStyle,
    QVBoxLayout,
    QWidget,
)

from visual_ui import FullscreenController, application_icon, apply_window_style, tool_button


IMAGE_SUFFIXES = {".bmp", ".gif", ".jpeg", ".jpg", ".png", ".tif", ".tiff", ".webp"}
IMAGE_FILTER = "Images (*.bmp *.gif *.jpeg *.jpg *.png *.tif *.tiff *.webp)"
MIN_ZOOM = 0.1
MAX_ZOOM = 8.0
PREVIEW_MAXIMUM_DIMENSION = 1600
PREVIEW_CACHE_SIZE = 3
FULL_IMAGE_CACHE_SIZE = 2


class ImageLoader(QObject):
    preview_ready = Signal(object, object)
    full_image_ready = Signal(object, object)

    def __init__(self, parent: QObject) -> None:
        super().__init__(parent)
        self.executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="image-loader")
        self.pending_previews: set[Path] = set()
        self.pending_full_images: set[Path] = set()

    def load_preview(self, path: Path) -> None:
        if path in self.pending_previews:
            return
        self.pending_previews.add(path)
        self.submit(path, PREVIEW_MAXIMUM_DIMENSION, self.preview_ready)

    def load_full_image(self, path: Path) -> None:
        if path in self.pending_full_images:
            return
        self.pending_full_images.add(path)
        self.submit(path, None, self.full_image_ready)

    def submit(self, path: Path, maximum_dimension: int | None, signal: Signal) -> None:
        future = self.executor.submit(self.read_image, path, maximum_dimension)
        future.add_done_callback(lambda completed: self.publish(completed, path, signal))

    @staticmethod
    def read_image(path: Path, maximum_dimension: int | None) -> QImage:
        reader = QImageReader(str(path))
        reader.setAutoTransform(True)
        image_size = reader.size()
        if maximum_dimension is not None and image_size.isValid():
            scale = min(1.0, maximum_dimension / max(image_size.width(), image_size.height()))
            if scale < 1.0:
                reader.setScaledSize(QSize(round(image_size.width() * scale), round(image_size.height() * scale)))
        return reader.read()

    def publish(self, future: Future[QImage], path: Path, signal: Signal) -> None:
        try:
            image = future.result()
        except Exception:
            image = QImage()
        signal.emit(path, image)

    def shutdown(self) -> None:
        self.executor.shutdown(wait=False, cancel_futures=True)


class ImageCanvas(QLabel):
    def __init__(self, viewer: ViewerApp) -> None:
        super().__init__("Open or drop an image")
        self.viewer = viewer
        self.drag_origin: QPoint | None = None
        self.horizontal_origin = 0
        self.vertical_origin = 0
        self.setAlignment(Qt.AlignCenter)
        self.setCursor(Qt.ArrowCursor)
        self.setStyleSheet("background: #050607; color: #aebbc6;")

    def wheelEvent(self, event: QWheelEvent) -> None:
        if self.viewer.source_pixmap.isNull():
            super().wheelEvent(event)
            return

        factor = 1.25 if event.angleDelta().y() > 0 else 1 / 1.25
        self.viewer.change_zoom(factor, event.position().toPoint())
        event.accept()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.LeftButton and self.viewer.can_pan():
            self.drag_origin = event.globalPosition().toPoint()
            self.horizontal_origin = self.viewer.scroll_area.horizontalScrollBar().value()
            self.vertical_origin = self.viewer.scroll_area.verticalScrollBar().value()
            self.setCursor(Qt.ClosedHandCursor)
            self.grabMouse()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self.drag_origin is not None:
            delta = event.globalPosition().toPoint() - self.drag_origin
            self.viewer.scroll_area.horizontalScrollBar().setValue(self.horizontal_origin - delta.x())
            self.viewer.scroll_area.verticalScrollBar().setValue(self.vertical_origin - delta.y())
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.LeftButton and self.drag_origin is not None:
            self.drag_origin = None
            self.releaseMouse()
            self.setCursor(Qt.OpenHandCursor if self.viewer.can_pan() else Qt.ArrowCursor)
            event.accept()
            return
        super().mouseReleaseEvent(event)


class ViewerApp(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Imagitz Viewer")
        self.setWindowIcon(application_icon("viewer"))
        self.resize(960, 640)
        self.setAcceptDrops(True)

        self.source_pixmap = QPixmap()
        self.displayed_pixmap = QPixmap()
        self.image_path: Path | None = None
        self.directory_path: Path | None = None
        self.directory_images: list[Path] = []
        self.preview_cache: OrderedDict[Path, QImage] = OrderedDict()
        self.full_image_cache: OrderedDict[Path, QImage] = OrderedDict()
        self.zoom = 1.0
        self.fit_mode = True

        self._build_ui()
        apply_window_style(self)
        self.fullscreen = FullscreenController(self, self.controls_frame, self.pin_controls, self.layout())
        self.image_loader = ImageLoader(self)
        self.image_loader.preview_ready.connect(self.handle_preview_ready, Qt.QueuedConnection)
        self.image_loader.full_image_ready.connect(self.handle_full_image_ready, Qt.QueuedConnection)
        QApplication.instance().installEventFilter(self)

    def _build_ui(self) -> None:
        open_button = tool_button(self, QStyle.SP_DialogOpenButton, "Open image")
        open_button.clicked.connect(self.open_image_dialog)

        fit_button = tool_button(self, QStyle.SP_BrowserReload, "Fit image to window")
        fit_button.clicked.connect(self.fit_image)

        self.fullscreen_button = tool_button(self, QStyle.SP_TitleBarMaxButton, "Fullscreen", checkable=True)
        self.fullscreen_button.toggled.connect(self.set_fullscreen)

        self.pin_controls = QCheckBox("Keep controls visible")

        self.status_label = QLabel("Open or drop an image")
        self.status_label.setObjectName("status_label")
        self.status_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)

        controls = QHBoxLayout()
        controls.setContentsMargins(8, 5, 8, 5)
        controls.setSpacing(6)
        controls.addWidget(open_button)
        controls.addWidget(fit_button)
        controls.addWidget(self.fullscreen_button)
        controls.addWidget(self.pin_controls)
        controls.addStretch()
        controls.addWidget(self.status_label)

        self.controls_frame = QFrame(self)
        self.controls_frame.setObjectName("controls")
        self.controls_frame.setLayout(controls)

        self.image_label = ImageCanvas(self)
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidget(self.image_label)
        self.scroll_area.setWidgetResizable(False)
        self.scroll_area.setAlignment(Qt.AlignCenter)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.scroll_area, stretch=1)

    def open_image_dialog(self) -> None:
        filename, _ = QFileDialog.getOpenFileName(self, "Open image", str(Path.home()), IMAGE_FILTER)
        if filename:
            self.load_image(Path(filename))

    def load_image(self, path: Path) -> None:
        self.update_directory_cache(path)
        self.image_path = path

        if path in self.full_image_cache:
            image = self.full_image_cache[path]
            self.full_image_cache.move_to_end(path)
            self.display_image(image, reset_view=True)
            self.prefetch_neighbors()
            return

        if path in self.preview_cache:
            image = self.preview_cache[path]
            self.preview_cache.move_to_end(path)
            self.display_image(image, reset_view=True)
            self.image_loader.load_full_image(path)
            self.prefetch_neighbors()
            return

        self.show_loading_state()
        self.image_loader.load_preview(path)

    def show_loading_state(self) -> None:
        self.fit_mode = True
        self.source_pixmap = QPixmap()
        self.displayed_pixmap = QPixmap()
        self.image_label.setPixmap(QPixmap())
        self.image_label.setText("Loading image...")
        self.image_label.setCursor(Qt.ArrowCursor)
        self.image_label.setFixedSize(self.scroll_area.viewport().size())
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.status_label.setText(f"Loading {self.image_path.name}...")

    def handle_preview_ready(self, path: Path, image: QImage) -> None:
        self.image_loader.pending_previews.discard(path)
        if image.isNull():
            if path == self.image_path:
                self.status_label.setText(f"Could not load {path.name}")
            return

        self.cache_image(self.preview_cache, path, image, PREVIEW_CACHE_SIZE)
        if path == self.image_path:
            self.display_image(image, reset_view=True)
            self.image_loader.load_full_image(path)
            self.prefetch_neighbors()

    def handle_full_image_ready(self, path: Path, image: QImage) -> None:
        self.image_loader.pending_full_images.discard(path)
        if image.isNull():
            if path == self.image_path and self.source_pixmap.isNull():
                self.status_label.setText(f"Could not load {path.name}")
            return

        self.cache_image(self.full_image_cache, path, image, FULL_IMAGE_CACHE_SIZE)
        if path == self.image_path:
            self.display_image(image, reset_view=False)

    def display_image(self, image: QImage, *, reset_view: bool) -> None:
        pixmap = QPixmap.fromImage(image)
        if pixmap.isNull():
            if self.image_path is not None:
                self.status_label.setText(f"Could not display {self.image_path.name}")
            return

        previous_zoom = self.zoom
        was_fit = self.fit_mode
        self.source_pixmap = pixmap
        self.image_label.setText("")
        if reset_view or was_fit:
            self.fit_image()
        else:
            self.set_zoom(previous_zoom)

    @staticmethod
    def cache_image(cache: OrderedDict[Path, QImage], path: Path, image: QImage, limit: int) -> None:
        cache[path] = image
        cache.move_to_end(path)
        while len(cache) > limit:
            cache.popitem(last=False)

    def fit_image(self) -> None:
        if self.source_pixmap.isNull():
            return

        self.fit_mode = True
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.apply_fit_to_viewport()
        QTimer.singleShot(0, self.apply_fit_to_viewport)

    def apply_fit_to_viewport(self) -> None:
        if self.source_pixmap.isNull() or not self.fit_mode:
            return

        viewport_size = self.scroll_area.viewport().size()
        scaled = self.source_pixmap.scaled(viewport_size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self._show_pixmap(scaled, scaled.width() / self.source_pixmap.width(), fit_mode=True)

    def change_zoom(self, factor: float, anchor: QPoint | None = None) -> None:
        self.set_zoom(
            self.zoom * factor,
            anchor if anchor is not None else self.viewport_center_on_canvas(),
        )

    def set_zoom(self, value: float, anchor: QPoint | None = None) -> None:
        if self.source_pixmap.isNull():
            return

        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        anchor_ratio: tuple[float, float] | None = None
        viewport_position: QPoint | None = None
        if anchor is not None and self.image_label.width() and self.image_label.height():
            origin = self.pixmap_origin()
            anchor_ratio = (
                min(1.0, max(0.0, (anchor.x() - origin.x()) / self.displayed_pixmap.width())),
                min(1.0, max(0.0, (anchor.y() - origin.y()) / self.displayed_pixmap.height())),
            )
            viewport_position = self.image_label.mapTo(self.scroll_area.viewport(), anchor)

        zoom = max(MIN_ZOOM, min(value, MAX_ZOOM))
        width = max(1, round(self.source_pixmap.width() * zoom))
        height = max(1, round(self.source_pixmap.height() * zoom))
        scaled = self.source_pixmap.scaled(width, height, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self._show_pixmap(scaled, zoom, fit_mode=False)
        if anchor_ratio is not None and viewport_position is not None:
            QTimer.singleShot(0, lambda: self.restore_zoom_anchor(anchor_ratio, viewport_position))

    def restore_zoom_anchor(self, anchor_ratio: tuple[float, float], viewport_position: QPoint) -> None:
        origin = self.pixmap_origin()
        target_x = origin.x() + round(self.displayed_pixmap.width() * anchor_ratio[0])
        target_y = origin.y() + round(self.displayed_pixmap.height() * anchor_ratio[1])
        self.scroll_area.horizontalScrollBar().setValue(target_x - viewport_position.x())
        self.scroll_area.verticalScrollBar().setValue(target_y - viewport_position.y())

    def _show_pixmap(self, pixmap: QPixmap, zoom: float, *, fit_mode: bool) -> None:
        self.image_label.setPixmap(pixmap)
        self.displayed_pixmap = pixmap
        self.resize_canvas(pixmap, fit_mode)
        self.zoom = zoom
        self.fit_mode = fit_mode
        self.image_label.setCursor(Qt.ArrowCursor if fit_mode else Qt.OpenHandCursor)
        self.update_status()

    def can_pan(self) -> bool:
        return not self.fit_mode and not self.source_pixmap.isNull()

    def resize_canvas(self, pixmap: QPixmap, fit_mode: bool) -> None:
        viewport_size = self.scroll_area.viewport().size()
        if fit_mode:
            self.image_label.setFixedSize(viewport_size)
            return

        horizontal_margin = max(160, viewport_size.width())
        vertical_margin = max(160, viewport_size.height())
        self.image_label.setFixedSize(
            max(viewport_size.width(), pixmap.width() + horizontal_margin * 2),
            max(viewport_size.height(), pixmap.height() + vertical_margin * 2),
        )

    def pixmap_origin(self) -> QPoint:
        return QPoint(
            (self.image_label.width() - self.displayed_pixmap.width()) // 2,
            (self.image_label.height() - self.displayed_pixmap.height()) // 2,
        )

    def viewport_center_on_canvas(self) -> QPoint:
        return self.image_label.mapFrom(self.scroll_area.viewport(), self.scroll_area.viewport().rect().center())

    def navigate_image(self, direction: int) -> None:
        if self.image_path is None:
            return

        images = self.images_in_current_folder()
        if len(images) < 2:
            return

        try:
            current_index = images.index(self.image_path)
        except ValueError:
            return
        self.load_image(images[(current_index + direction) % len(images)])

    def update_directory_cache(self, path: Path) -> None:
        if self.directory_path == path.parent and path in self.directory_images:
            return
        try:
            self.directory_images = sorted(
                (candidate for candidate in path.parent.iterdir() if candidate.is_file() and candidate.suffix.lower() in IMAGE_SUFFIXES),
                key=lambda candidate: candidate.name.casefold(),
            )
            self.directory_path = path.parent
        except OSError:
            self.directory_path = path.parent
            self.directory_images = []

    def images_in_current_folder(self) -> list[Path]:
        if self.image_path is None:
            return []
        self.update_directory_cache(self.image_path)
        return self.directory_images

    def prefetch_neighbors(self) -> None:
        if self.image_path is None:
            return
        images = self.images_in_current_folder()
        if len(images) < 2:
            return
        try:
            current_index = images.index(self.image_path)
        except ValueError:
            return
        for path in (images[(current_index - 1) % len(images)], images[(current_index + 1) % len(images)]):
            if path not in self.preview_cache:
                self.image_loader.load_preview(path)

    def pan_view(self, horizontal_steps: int = 0, vertical_steps: int = 0) -> None:
        horizontal_distance = round(self.scroll_area.viewport().width() * 0.1)
        vertical_distance = round(self.scroll_area.viewport().height() * 0.1)
        horizontal_bar = self.scroll_area.horizontalScrollBar()
        vertical_bar = self.scroll_area.verticalScrollBar()
        horizontal_bar.setValue(horizontal_bar.value() + horizontal_steps * horizontal_distance)
        vertical_bar.setValue(vertical_bar.value() + vertical_steps * vertical_distance)

    def update_status(self) -> None:
        if self.image_path is None:
            self.status_label.setText("Open or drop an image")
            return
        images = self.images_in_current_folder()
        position = ""
        if self.image_path in images:
            position = f" | {images.index(self.image_path) + 1}/{len(images)}"
        self.status_label.setText(
            f"{self.image_path.name} | {self.source_pixmap.width()}x{self.source_pixmap.height()} | {self.zoom:.0%}{position}"
        )

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent) -> None:
        urls = event.mimeData().urls()
        if urls:
            self.load_image(Path(urls[0].toLocalFile()))
            event.acceptProposedAction()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if not self.source_pixmap.isNull() and self.fit_mode:
            self.fit_image()

    def closeEvent(self, event) -> None:
        self.image_loader.shutdown()
        event.accept()

    def set_fullscreen(self, enabled: bool) -> None:
        self.fullscreen.set_fullscreen(enabled)

    def eventFilter(self, watched, event) -> bool:
        if event.type() == QEvent.KeyPress and self.isActiveWindow() and self.handle_key_press(event):
            return True
        return super().eventFilter(watched, event)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if self.handle_key_press(event):
            return
        super().keyPressEvent(event)

    def handle_key_press(self, event: QKeyEvent) -> bool:
        if event.matches(QKeySequence.StandardKey.Open):
            self.open_image_dialog()
            return True
        if event.key() == Qt.Key_Right:
            if self.fit_mode:
                self.navigate_image(1)
            else:
                self.pan_view(horizontal_steps=1)
            return True
        if event.key() == Qt.Key_Left:
            if self.fit_mode:
                self.navigate_image(-1)
            else:
                self.pan_view(horizontal_steps=-1)
            return True
        if event.key() == Qt.Key_PageDown:
            if self.fit_mode:
                self.navigate_image(1)
            else:
                self.pan_view(vertical_steps=10)
            return True
        if event.key() == Qt.Key_PageUp:
            if self.fit_mode:
                self.navigate_image(-1)
            else:
                self.pan_view(vertical_steps=-10)
            return True
        if event.key() == Qt.Key_Up and not self.fit_mode:
            self.pan_view(vertical_steps=-1)
            return True
        if event.key() == Qt.Key_Down and not self.fit_mode:
            self.pan_view(vertical_steps=1)
            return True
        if event.key() in (Qt.Key_Plus, Qt.Key_Equal):
            self.change_zoom(1.25)
            return True
        if event.key() == Qt.Key_Minus:
            self.change_zoom(1 / 1.25)
            return True
        if event.key() == Qt.Key_F:
            self.fit_image()
            return True
        if event.key() == Qt.Key_F11:
            self.fullscreen_button.setChecked(not self.isFullScreen())
            return True
        if event.key() == Qt.Key_Escape and self.isFullScreen():
            self.fullscreen_button.setChecked(False)
            return True
        return False


def main() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    window = ViewerApp()
    window.show()
    if len(sys.argv) > 1:
        image_path = Path(sys.argv[1])
        QTimer.singleShot(0, lambda: window.load_image(image_path))
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
