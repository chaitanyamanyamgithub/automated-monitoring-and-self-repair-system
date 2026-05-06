# Runbook: HTTP 5xx

## Signal

The application returns a server-side error such as HTTP 500.

## Likely Causes

- Unhandled exception.
- Bad deployment.
- Broken dependency.

## Automated Action

The monitor records a critical incident, sends an alert, and restarts the managed app.

## Manual Checks

```powershell
python monitor.py --once --url http://127.0.0.1:5000/crash
Get-Content logs\alerts.log -Tail 20
```
