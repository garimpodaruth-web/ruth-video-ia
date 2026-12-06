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
$Python = (& python -c "import sys; print(sys.executable)").Trim()
if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $Python)) {
    throw 'Python nao localizado.'
}
$Monitor = Join-Path $Root 'monitor_pro.py'
$Config = Join-Path $HOME '.ruth_flow_config.json'
if (-not (Test-Path -LiteralPath $Monitor)) { throw 'Monitor ausente.' }
if (-not (Test-Path -LiteralPath $Config)) { throw 'Execute configurar_drive.py antes.' }
& $Python -m py_compile $Monitor
if ($LASTEXITCODE -ne 0) { throw 'Falha na verificacao de sintaxe.' }
$User = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$Action = New-ScheduledTaskAction -Execute $Python -Argument ('-u "' + $Monitor + '"') -WorkingDirectory $Root
$Trigger = New-ScheduledTaskTrigger -AtLogOn -User $User
$Principal = New-ScheduledTaskPrincipal -UserId $User -LogonType Interactive -RunLevel Limited
$Settings = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -StartWhenAvailable -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 5) -ExecutionTimeLimit ([TimeSpan]::Zero) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Principal $Principal -Settings $Settings -Description 'Monitor local de previas privadas Ruth Video IA PRO' -Force | Out-Null
Start-ScheduledTask -TaskName $TaskName
Write-Host 'Tarefa registrada e inicio solicitado.'
Get-ScheduledTask -TaskName $TaskName | Select-Object TaskName,State
Write-Host "Log: $env:LOCALAPPDATA\RuthVideoIA\monitor.log"
