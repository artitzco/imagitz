# Windows Portable Packages

The project creates one portable folder for each application. A target computer does not need Python or the project's virtual environment; copy the complete application folder instead of only its `.exe` file.

## Build

Run this from PowerShell at the project root:

```powershell
powershell -ExecutionPolicy Bypass -File tools\build_windows.ps1
```

The script uses `.venv`, installs the optional `build` dependency group, and creates two PyInstaller `--onedir` packages:

```text
releases/
  ImagitzViewer/
    ImagitzViewer.exe
    _internal/
  ImagitzWebcam/
    ImagitzWebcam.exe
    _internal/
```

`releases/`, `build/`, `dist/`, and generated `.spec` files are intentionally ignored by Git. Publish a compressed folder from `releases/` as a release asset, not as a source-control file.

## Requirements On The Target Computer

The package includes Python and the application's Python dependencies. It does not include hardware drivers. Cameras, capture cards, NVIDIA Broadcast, OBS Virtual Camera, and similar devices must already have their normal Windows drivers or applications installed.

Build on the same Windows architecture that you intend to distribute. For example, build on 64-bit Windows for 64-bit target computers.

## Associate Images With Imagitz Viewer

`ImagitzViewer.exe` accepts an image file path as its first argument. To make it available in Windows:

1. Build the package and keep the complete `releases\ImagitzViewer` folder together.
2. Right-click an image file in File Explorer and choose `Open with` > `Choose another app`.
3. Choose `Look for another app on this PC` and select `releases\ImagitzViewer\ImagitzViewer.exe`.
4. Enable `Always use this app` when Windows offers the option.

Repeat the association for each image extension that should use the viewer. Windows stores an absolute path to the executable, so moving the portable folder requires associating it again.
