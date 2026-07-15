[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$python = Join-Path $projectRoot ".venv\Scripts\python.exe"
$releaseDirectory = Join-Path $projectRoot "releases"
$buildDirectory = Join-Path $projectRoot "build\pyinstaller"
$specDirectory = Join-Path $projectRoot "build\spec"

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
        "--distpath", $releaseDirectory,
        "--workpath", $buildDirectory,
        "--specpath", $specDirectory
    )

    $imagitzViewerArguments = $commonArguments + @(
        "--name",
        "ImagitzViewer",
        "src\viewer\app.py"
    )
    & $python -m PyInstaller @imagitzViewerArguments
    if ($LASTEXITCODE -ne 0) {
        throw "Could not build ImagitzViewer."
    }

    $imagitzWebcamArguments = $commonArguments + @(
        "--name",
        "ImagitzWebcam",
        "--hidden-import",
        "pygrabber.dshow_graph",
        "src\webcam\app.py"
    )
    & $python -m PyInstaller @imagitzWebcamArguments
    if ($LASTEXITCODE -ne 0) {
        throw "Could not build ImagitzWebcam."
    }
}
finally {
    Pop-Location
}

Write-Host "Portable applications created in releases\\ImagitzViewer and releases\\ImagitzWebcam."
