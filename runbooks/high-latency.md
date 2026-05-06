# Runbook: High Latency

## Signal

The monitored endpoint responds slower than the configured threshold.

## Likely Causes

- Slow downstream dependency.
- CPU or memory pressure.
- Expensive application code path.

## Automated Action

The project alerts and logs the incident. It does not restart automatically for latency because restarting can hide the real bottleneck.

## Manual Checks

```powershell
python monitor.py --once --url http://127.0.0.1:5000/slow
Get-Content logs\monitor.log -Tail 20
```
