# Imagitz

Minimal Python desktop applications for image viewing and live webcam/capture-card preview with PNG capture.

## Environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
```

The virtual environment lives in `.venv/` and is not versioned. Dependencies are declared in `pyproject.toml`.

## Applications

Both graphical launchers use the project's `.venv` automatically and start without a console window:

- `launcher\open_imagitz_viewer.pyw`: Imagitz Viewer.
- `launcher\open_imagitz_webcam.pyw`: Imagitz Webcam for live webcam/capture-card preview and PNG capture.

Terminal launchers are also available:

```powershell
python launcher\start_imagitz_viewer.py
python launcher\start_imagitz_webcam.py
```

## Portable Windows Packages

To install Imagitz without Python, download the ZIP for the required application from the repository's GitHub **Releases** page and extract it. Open the included `.exe` file; keep its `_internal` folder beside it.

Maintainers can create the portable application folders with the PowerShell build script, then compress and publish selected builds manually. See [Windows Portable Packages](docs/windows-packaging.md) for the build and publication steps.

The packaged Imagitz Viewer can be selected through Windows `Open with`; it receives the chosen image path automatically.

Controls:

### Imagitz Webcam

- `Camera`: selects a webcam/capture device by DirectShow name. Use `Refresh cameras...` inside the same menu to reload the list.
- `Resolution`: requests a preview resolution from the camera/capture device.
- `FPS`: requests the preview refresh rate. Available options are `5`, `10`, `15`, `24`, `25`, `30`, `50`, `60`, and `120`.
- `Capture`: saves the current frame in `captures/`.
- `Fullscreen`: uses the entire screen. Temporary controls overlay the image when the mouse reaches the top edge; `Keep controls visible` anchors them and reserves their space. You can also use `F11`.
- `Esc`: exits fullscreen.
- `Space`: captures the current frame.

Note: the real resolution depends on what the device and driver expose. The app shows the resolution/FPS reported by OpenCV after applying the settings.

### Imagitz Viewer

- `Open image`: selects a local image. You can also drag an image file into the window.
- `Fit`: returns to the base view, using the available area without scrollbars or dragging.
- Use the mouse wheel or `+` and `-` to change zoom. Use `F` to return to `Fit`.
- Drag the image to pan it at high zoom, including beyond its edges into the black canvas.
- In `Fit`, `Right` / `Page Down` and `Left` / `Page Up` move through images in the same folder. In zoom mode, arrow keys pan the image instead.
- `Fullscreen`: uses the entire screen. Temporary controls overlay the image when the mouse reaches the top edge; `Keep controls visible` anchors them and reserves their space. You can also use `F11`.
- `Esc`: exits fullscreen.
