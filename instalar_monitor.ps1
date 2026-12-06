param([switch]$Remover)
$ErrorActionPreference = 'Stop'
$TaskName = 'RuthVideoIA-PRO'
if ($Remover) {
    if (Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue) {
        Stop-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
        Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
    }
    Write-Host 'Inicializacao automatica removida. Arquivos preservados.'
    return
}
$Root = $PSScriptRoot
# Resolve the executable without relying on console encoding of accented paths.
$Candidates = @()
$Cmd = Get-Command python.exe -ErrorAction SilentlyContinue
if ($Cmd) { $Candidates += $Cmd.Source }
$Candidates += (Join-Path $env:LOCALAPPDATA 'Programs\Python\Python314\python.exe')
$Python = $null
foreach ($Candidate in $Candidates) {
    if ($Candidate -and (Test-Path -LiteralPath $Candidate -PathType Leaf) -and $Candidate -notlike '*\Microsoft\WindowsApps\*') {
        & $Candidate -c "import sys; assert sys.version_info.major == 3"
        if ($LASTEXITCODE -eq 0) { $Python = $Candidate; break }
    }
}
if (-not $Python) { throw 'Python nao localizado. Execute Get-Command python.exe.' }
Write-Host "Python: $Python"
$Monitor = Join-Path $Root 'monitor_pro.py'
$Config = Join-Path $HOME '.ruth_flow_config.json'
if (-not (Test-Path -LiteralPath $Monitor)) { throw 'Monitor ausente.' }
if (-not (Test-Path -LiteralPath $Config)) { throw 'Execute configurar_drive.py antes.' }
& $Python -m py_compile $Monitor
if ($LASTEXITCODE -ne 0) { throw 'Falha na verificacao de sintaxe.' }
$User = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$PythonW = Join-Path (Split-Path -Parent $Python) 'pythonw.exe'
if (-not (Test-Path -LiteralPath $PythonW -PathType Leaf)) { throw 'pythonw.exe nao localizado.' }
$Launcher = Join-Path $Root 'monitor_sem_console.pyw'
if (-not (Test-Path -LiteralPath $Launcher)) { throw 'Launcher ausente.' }
$Action = New-ScheduledTaskAction -Execute $PythonW -Argument ('"' + $Launcher + '"') -WorkingDirectory $Root
Stop-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
$Trigger = New-ScheduledTaskTrigger -AtLogOn -User $User
$Principal = New-ScheduledTaskPrincipal -UserId $User -LogonType Interactive -RunLevel Limited
$Settings = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -StartWhenAvailable -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 5) -ExecutionTimeLimit ([TimeSpan]::Zero) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Principal $Principal -Settings $Settings -Description 'Monitor local de previas privadas Ruth Video IA PRO' -Force | Out-Null
Start-ScheduledTask -TaskName $TaskName
Write-Host 'Tarefa registrada e inicio solicitado.'
Get-ScheduledTask -TaskName $TaskName | Select-Object TaskName,State
Write-Host "Log: $env:LOCALAPPDATA\RuthVideoIA\monitor.log"
