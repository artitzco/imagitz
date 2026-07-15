# Windows Portable Packages

The project creates one portable folder for each application. A target computer does not need Python or the project's virtual environment; distribute the complete folder and keep the `_internal` folder beside its `.exe` file.

## Build

Run this from PowerShell at the project root:

```powershell
powershell -ExecutionPolicy Bypass -File tools\build_windows.ps1
```

The script uses `.venv`, installs the optional `build` dependency group, and creates two PyInstaller `--onedir` packages:

```text
output/
  windows/
    ImagitzViewer/
      ImagitzViewer.exe
      _internal/
    ImagitzWebcam/
      ImagitzWebcam.exe
      _internal/
```

The script does not create ZIP files. `output/`, `build/`, `dist/`, and generated `.spec` files are intentionally ignored by Git because they are local build artifacts.

## Publish To GitHub

Choose the build to publish and compress each application folder manually. Save the selected archives in `docs\downloads` using the build date in `YYYYMMDD` format, for example:

- `imagitz-viewer-windows-x64-20260714.zip`
- `imagitz-webcam-windows-x64-20260714.zip`

Create a GitHub Release for that date and attach the two files from `docs\downloads`. The folder is intentionally ignored by Git: release archives are uploaded as assets, not committed to the repository.

Users can then open the repository's **Releases** page and download the application they need directly in their browser. Git LFS is not required for users or for source clones.

## Requirements On The Target Computer

The package includes Python and the application's Python dependencies. It does not include hardware drivers. Cameras, capture cards, NVIDIA Broadcast, OBS Virtual Camera, and similar devices must already have their normal Windows drivers or applications installed.

Build on the same Windows architecture that you intend to distribute. For example, build on 64-bit Windows for 64-bit target computers.

## Associate Images With Imagitz Viewer

`ImagitzViewer.exe` accepts an image file path as its first argument. To make it available in Windows:

1. Download and extract the Imagitz Viewer ZIP from GitHub Releases.
2. Right-click an image file in File Explorer and choose `Open with` > `Choose another app`.
3. Choose `Look for another app on this PC` and select `ImagitzViewer\ImagitzViewer.exe` in the extracted folder.
4. Enable `Always use this app` when Windows offers the option.

Repeat the association for each image extension that should use the viewer. Windows stores an absolute path to the executable, so moving the portable folder requires associating it again.
