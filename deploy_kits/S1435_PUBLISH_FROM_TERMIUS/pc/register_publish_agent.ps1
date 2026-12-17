# register_publish_agent.ps1 -- S1435: registers the task ClinicPublishFromPhone (every minute, no window, only while this user is logged on).
# Run through SETUP_AND_PUBLISH.bat (double-click).
$ErrorActionPreference = 'Stop'
try {
  $here = Split-Path -Parent $MyInvocation.MyCommand.Path
  $py = (& python -c "import sys; print(sys.executable)").Trim()
  $pyw = Join-Path (Split-Path -Parent $py) 'pythonw.exe'
  if (-not (Test-Path $pyw)) { throw "pythonw.exe was not found beside $py" }
  $a = New-ScheduledTaskAction -Execute $pyw -Argument ('-B "{0}"' -f (Join-Path $here 'publish_agent.py')) -WorkingDirectory $here
  $t = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 1) -RepetitionDuration (New-TimeSpan -Days 3650)
  $s = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 20)
  Register-ScheduledTask -TaskName 'ClinicPublishFromPhone' -Action $a -Trigger $t -Settings $s -Force | Out-Null
  $st = (Get-ScheduledTask -TaskName 'ClinicPublishFromPhone').State
  Write-Host "  The task ClinicPublishFromPhone is registered: $st"
  exit 0
} catch {
  Write-Host "  !! NOT registered: $($_.Exception.Message)"
  exit 1
}
