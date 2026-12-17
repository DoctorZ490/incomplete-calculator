# Sets up the Incomplete Calculator for whoever runs it. "Set up.bat" runs this.
# Safe to run again: each step is skipped when it's already done.
#
#   1. Python 3.12: uses one that's installed, or downloads the official
#      Python 3.12.10 package into %USERPROFILE%\Python312 (no installer, no
#      admin). The download is checked against a SHA-256 fingerprint.
#   2. The program's Python setup (%USERPROFILE%\incomplete_calculator_python)
#      and the shortcut on the desktop. Then it opens the program.
#
# The parameters are for scripts\check_setup.py, which runs this on a test copy.

param(
    [string]$VenvDir = "$env:USERPROFILE\incomplete_calculator_python",
    [string]$PythonDir = "$env:USERPROFILE\Python312",
    [string]$DesktopDir = [Environment]::GetFolderPath('Desktop'),
    [switch]$IgnoreInstalledPython,
    [switch]$DontOpen
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'   # the progress bar makes downloads very slow
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$Root = Split-Path -Parent $PSScriptRoot

$PythonUrl = 'https://api.nuget.org/v3-flatcontainer/python/3.12.10/python.3.12.10.nupkg'
$PythonSha = '0EB85C2DFCCCCF1B17352DE4C397F69194035B7D37149EACC16F1147D93DE3B8'

function Get-CheckedDownload([string]$Url, [string]$Sha, [string]$OutFile) {
    Invoke-WebRequest -UseBasicParsing $Url -OutFile $OutFile
    if ((Get-FileHash $OutFile -Algorithm SHA256).Hash -ne $Sha) {
        Remove-Item $OutFile
        throw "The download from $Url doesn't match its fingerprint, so it wasn't used."
    }
}

function Test-Python312([string[]]$Command) {
    # True when the command runs Python 3.12. The Windows Store "python" stub fails here.
    try {
        $exe, $rest = $Command
        & $exe @rest -c "import sys; sys.exit(0 if sys.version_info[:2] == (3, 12) else 1)" *> $null
        return $LASTEXITCODE -eq 0
    } catch { return $false }
}

function Find-Python {
    if (Test-Python312 -Command "$PythonDir\python.exe") { return @("$PythonDir\python.exe") }
    if (-not $IgnoreInstalledPython) {
        if (Test-Python312 -Command 'py', '-3.12') { return @('py', '-3.12') }
        if (Test-Python312 -Command 'python') { return @('python') }
    }
    return $null
}

# 1. Python
$python = Find-Python
if (-not $python) {
    Write-Host "Python 3.12 isn't installed. Downloading it (about 15 MB) to $PythonDir"
    $tmp = Join-Path ([IO.Path]::GetTempPath()) ("python312_" + [guid]::NewGuid())
    New-Item -ItemType Directory $tmp | Out-Null
    try {
        Get-CheckedDownload $PythonUrl $PythonSha "$tmp\python.zip"
        Expand-Archive "$tmp\python.zip" "$tmp\unzipped"
        New-Item -ItemType Directory -Force $PythonDir | Out-Null
        Copy-Item "$tmp\unzipped\tools\*" $PythonDir -Recurse -Force
    } finally {
        Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue
    }
    $python = @("$PythonDir\python.exe")
    if (-not (Test-Python312 -Command $python)) { throw "Python was downloaded but doesn't run." }
}
Write-Host "Using Python: $($python -join ' ')"

# 2. This profile's Python setup and the shortcut
Write-Host "Building this profile's Python setup in $VenvDir (a few minutes the first time)"
$exe, $rest = $python
& $exe @rest -m venv $VenvDir
if ($LASTEXITCODE -ne 0) { throw "Couldn't build the Python setup." }
& "$VenvDir\Scripts\python.exe" -m pip install -q --disable-pip-version-check -r "$Root\requirements.txt"
if ($LASTEXITCODE -ne 0) { throw "Couldn't install the program's packages." }

Write-Host "Making the Incomplete Calculator shortcut on the desktop"
$shortcut = (New-Object -ComObject WScript.Shell).CreateShortcut("$DesktopDir\Incomplete Calculator.lnk")
$shortcut.TargetPath = "$VenvDir\Scripts\python.exe"
$shortcut.Arguments = 'scripts\start.py'
$shortcut.WorkingDirectory = $Root
$shortcut.Save()

Write-Host ''
Write-Host 'Done. Next time, open Incomplete Calculator from your desktop.'
if (-not $DontOpen) {
    Write-Host 'Opening it now, in your browser. Leave the small window that comes with it open.'
    Start-Process "$DesktopDir\Incomplete Calculator.lnk"
}
