[CmdletBinding()]
param([switch]$Dev, [switch]$NoAutoStart)
$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    $projectPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $projectPython)) {
        python -m venv .venv
        if ($LASTEXITCODE -ne 0) { throw 'No se pudo crear el entorno Python.' }
    }
    $lockFile = if ($Dev) { 'requirements-dev.lock.txt' } else { 'requirements.lock.txt' }
    & $projectPython -m pip install -r $lockFile
    if ($LASTEXITCODE -ne 0) { throw 'No se pudieron instalar las dependencias.' }
    & $projectPython -m pip install --no-deps -e .
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo instalar ProjectBench.' }
    & $projectPython -m projectbench init
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo preparar la base de datos.' }
    if (-not $NoAutoStart) {
        & (Join-Path $PSScriptRoot 'windows_startup.ps1') -Action Enable
    }
} finally {
    Pop-Location
}
