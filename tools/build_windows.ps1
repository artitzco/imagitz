[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$python = Join-Path $projectRoot ".venv\Scripts\python.exe"
$outputDirectory = Join-Path $projectRoot "output\\windows"
$buildDirectory = Join-Path $projectRoot "build\pyinstaller"
$specDirectory = Join-Path $projectRoot "build\spec"
$iconDirectory = Join-Path $projectRoot "assets\windows"
$uiAssetDirectory = Join-Path $projectRoot "src\visual_ui\assets"

if (-not (Test-Path -LiteralPath $python)) {
    throw "The project virtual environment was not found at .venv\\Scripts\\python.exe."
}

Push-Location $projectRoot
try {
    & $python -m pip install -e ".[build]"
    if ($LASTEXITCODE -ne 0) {
        throw "Could not install the build dependencies."
    }

    $commonArguments = @(
        "--noconfirm",
        "--clean",
        "--windowed",
        "--onedir",
        "--paths", "src",
        "--add-data", "$uiAssetDirectory;visual_ui\assets",
        "--distpath", $outputDirectory,
        "--workpath", $buildDirectory,
        "--specpath", $specDirectory
    )

    $imagitzViewerArguments = $commonArguments + @(
        "--name",
        "ImagitzViewer",
        "--icon", (Join-Path $iconDirectory "imagitz-viewer.ico"),
        "src\viewer\app.py"
    )
    & $python -m PyInstaller @imagitzViewerArguments
    if ($LASTEXITCODE -ne 0) {
        throw "Could not build ImagitzViewer."
    }

    $imagitzWebcamArguments = $commonArguments + @(
        "--name",
        "ImagitzWebcam",
        "--icon", (Join-Path $iconDirectory "imagitz-webcam.ico"),
        "--hidden-import",
        "pygrabber.dshow_graph",
        "src\webcam\app.py"
    )
    & $python -m PyInstaller @imagitzWebcamArguments
    if ($LASTEXITCODE -ne 0) {
        throw "Could not build ImagitzWebcam."
    }

    Compress-Archive -LiteralPath (Join-Path $outputDirectory "ImagitzViewer") -DestinationPath (Join-Path $outputDirectory "imagitz-viewer-windows-x64.zip") -Force
    Compress-Archive -LiteralPath (Join-Path $outputDirectory "ImagitzWebcam") -DestinationPath (Join-Path $outputDirectory "imagitz-webcam-windows-x64.zip") -Force
}
finally {
    Pop-Location
}

Write-Host "Portable folders and ZIP files created in output\\windows."
