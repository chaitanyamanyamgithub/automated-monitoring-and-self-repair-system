# Runbook: App Down

## Signal

The monitor cannot connect to `http://127.0.0.1:5000/health`.

## Likely Causes

- Target app process stopped.
- Port 5000 is unavailable.
- The app is stuck during startup.

## Automated Action

The remediation engine restarts only the managed PID stored in `app.pid`.

## Manual Checks

```powershell
Get-Content logs\incident.log -Tail 20
Get-Content logs\remediation.log -Tail 20
python monitor.py --once
```
