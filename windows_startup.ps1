[CmdletBinding()]
param(
    [ValidateSet('Enable', 'Disable', 'Status')][string]$Action = 'Enable',
    [string]$DataDirectory,
    [ValidateRange(1, 65535)][int]$Port = 8765
)
$ErrorActionPreference = 'Stop'
$taskIdentity = [Security.Principal.WindowsIdentity]::GetCurrent()
$taskUser = $taskIdentity.User.Value
$taskName = "ProjectBench Backend-$taskUser"
$statePath = Join-Path $env:LOCALAPPDATA 'ProjectBench\startup.json'
$previous = if (Test-Path -LiteralPath $statePath) { Get-Content -LiteralPath $statePath -Raw | ConvertFrom-Json } else { $null }
$task = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue

if ($Action -eq 'Status') {
    [pscustomobject]@{
        TaskName = $taskName
        State = if ($task) { [string]$task.State } else { 'NotInstalled' }
        Enabled = if ($task) { $task.Settings.Enabled } else { $false }
        DataDirectory = if ($previous) { $previous.DataDirectory } else { $null }
        Port = if ($previous) { $previous.Port } else { $null }
    }
    return
}

function Stop-ProjectBenchTask {
    param($RegisteredTask, [string]$StoredDirectory)
    if ($RegisteredTask) { Disable-ScheduledTask -TaskName $taskName | Out-Null }
    if ($StoredDirectory -and (Test-Path -LiteralPath $StoredDirectory -PathType Container)) {
        [IO.File]::WriteAllText((Join-Path $StoredDirectory 'backend.stop'), 'stop')
    }
    if ($RegisteredTask) {
        $taskDeadline = (Get-Date).AddSeconds(15)
        while ((Get-ScheduledTask -TaskName $taskName).State -eq 'Running' -and (Get-Date) -lt $taskDeadline) {
            Start-Sleep -Milliseconds 250
        }
        if ((Get-ScheduledTask -TaskName $taskName).State -eq 'Running') {
            throw 'El backend no se ha detenido; revisa su registro antes de continuar.'
        }
    }
}

if ($Action -eq 'Disable') {
    Stop-ProjectBenchTask -RegisteredTask $task -StoredDirectory $(if ($previous) { $previous.DataDirectory } else { $null })
    if ($previous) {
        $previous.Enabled = $false
        $previous | ConvertTo-Json | Set-Content -LiteralPath $statePath -Encoding UTF8
    }
    Write-Output 'Inicio automatico desactivado. Los datos se conservan.'
    return
}

$projectPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
$projectPythonw = Join-Path $PSScriptRoot '.venv\Scripts\pythonw.exe'
if (-not (Test-Path -LiteralPath $projectPythonw -PathType Leaf)) {
    throw 'Falta el entorno Python. Ejecuta setup.ps1 primero.'
}
if (-not $DataDirectory) {
    $DataDirectory = & $projectPython -c 'from projectbench.config import default_data_dir; print(default_data_dir())'
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo determinar el directorio de datos.' }
}
$DataDirectory = [IO.Path]::GetFullPath($DataDirectory)
if ($DataDirectory.Contains('"')) { throw 'La ruta contiene comillas no admitidas.' }
if ($previous -and (($previous.DataDirectory -ne $DataDirectory) -or ($previous.Port -ne $Port))) {
    Stop-ProjectBenchTask -RegisteredTask $task -StoredDirectory $previous.DataDirectory
}
New-Item -ItemType Directory -Path $DataDirectory -Force | Out-Null
$stopFile = Join-Path $DataDirectory 'backend.stop'
if (Test-Path -LiteralPath $stopFile) { Remove-Item -LiteralPath $stopFile }
$taskArguments = '-m projectbench.background --data-dir "{0}" --port {1}' -f $DataDirectory, $Port
$taskAction = New-ScheduledTaskAction -Execute $projectPythonw -Argument $taskArguments -WorkingDirectory $PSScriptRoot
$taskPrincipal = New-ScheduledTaskPrincipal -UserId $taskUser -LogonType Interactive -RunLevel Limited
$logonTrigger = New-ScheduledTaskTrigger -AtLogOn -User $taskUser
$retryTrigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 1)
$taskSettings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)
Register-ScheduledTask -TaskName $taskName -Action $taskAction -Trigger @($logonTrigger, $retryTrigger) -Settings $taskSettings -Principal $taskPrincipal -Description 'Backend de ProjectBench para este usuario. Sin ventanas ni navegador. Recuperacion automatica.' -Force | Out-Null
New-Item -ItemType Directory -Path (Split-Path -Parent $statePath) -Force | Out-Null
[ordered]@{
    Enabled = $true
    TaskName = $taskName
    ProjectDirectory = $PSScriptRoot
    DataDirectory = $DataDirectory
    Port = $Port
} | ConvertTo-Json | Set-Content -LiteralPath $statePath -Encoding UTF8
Start-ScheduledTask -TaskName $taskName
Write-Output "Inicio automatico activado para tu sesion de Windows. Web: http://127.0.0.1:$Port/"
