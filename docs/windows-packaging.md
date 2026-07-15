# Windows Portable Packages

The project creates one portable folder and one ZIP file for each application. A target computer does not need Python or the project's virtual environment; extract the complete ZIP and keep the `_internal` folder beside its `.exe` file.

## Build

Run this from PowerShell at the project root:

```powershell
powershell -ExecutionPolicy Bypass -File tools\build_windows.ps1
```

The script uses `.venv`, installs the optional `build` dependency group, and creates two PyInstaller `--onedir` packages plus their ZIP files:

```text
output/
  windows/
  ImagitzViewer/
    ImagitzViewer.exe
    _internal/
  ImagitzWebcam/
    ImagitzWebcam.exe
    _internal/
  imagitz-viewer-windows-x64.zip
  imagitz-webcam-windows-x64.zip
```

`output/`, `build/`, `dist/`, and generated `.spec` files are intentionally ignored by Git. They are local build artifacts, not source-control files.

## Publish To GitHub

Create a GitHub Release using the project version, such as `v0.1.0`, and attach these two files from `output\windows`:

- `imagitz-viewer-windows-x64.zip`
- `imagitz-webcam-windows-x64.zip`

Users can then open the repository's **Releases** page and download the application they need directly in their browser. Git LFS is not required for users or for source clones.

## Requirements On The Target Computer

The package includes Python and the application's Python dependencies. It does not include hardware drivers. Cameras, capture cards, NVIDIA Broadcast, OBS Virtual Camera, and similar devices must already have their normal Windows drivers or applications installed.

Build on the same Windows architecture that you intend to distribute. For example, build on 64-bit Windows for 64-bit target computers.

## Associate Images With Imagitz Viewer

`ImagitzViewer.exe` accepts an image file path as its first argument. To make it available in Windows:

1. Build the package and extract `output\windows\imagitz-viewer-windows-x64.zip`.
2. Right-click an image file in File Explorer and choose `Open with` > `Choose another app`.
3. Choose `Look for another app on this PC` and select `ImagitzViewer\ImagitzViewer.exe` in the extracted folder.
4. Enable `Always use this app` when Windows offers the option.

Repeat the association for each image extension that should use the viewer. Windows stores an absolute path to the executable, so moving the portable folder requires associating it again.
