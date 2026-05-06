# Incident Detection & Auto-Remediation System

A mini SRE project that monitors a Flask app, detects incidents, writes alerts, restarts the managed app when it is down, exports Prometheus metrics, and shows everything on a dashboard.

## Flow

```text
Target App -> Monitor -> Detect Issue -> Alert -> Auto Fix -> Log -> Dashboard
                       -> Prometheus Metrics -> Grafana
```

## Setup

```powershell
python -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
pip install -r requirements.txt
```

## Run Everything With Docker

This starts the target app, SRE monitor, Prometheus, and Grafana as Docker containers:

```powershell
docker compose up --build -d
```

Docker Desktop should show six running containers:

- `mini-sre-target-app`
- `mini-sre-monitor`
- `mini-sre-dashboard`
- `mini-sre-traffic-generator`
- `mini-sre-prometheus`
- `mini-sre-grafana`

Open:

- Target app: <http://127.0.0.1:5000>
- App metrics: <http://127.0.0.1:5000/metrics>
- Monitor metrics: <http://127.0.0.1:9100/metrics>
- SRE dashboard: <http://127.0.0.1:8000>
- Prometheus: <http://127.0.0.1:9090>
- Grafana: <http://127.0.0.1:3000>

Grafana login:

```text
username: admin
password: admin
```

In Docker mode, Prometheus scrapes the app and monitor by Compose service name:

```text
target-app:5000
sre-monitor:9100
```

The Docker monitor currently runs with `--no-remediation` because restarting Docker containers from inside another container requires Docker socket access. Use local Python mode for the managed-PID auto-remediation demo.

## Run Everything Locally

```powershell
python run_system.py
```

Open:

- Target app: <http://127.0.0.1:5000>
- Dashboard: <http://127.0.0.1:8000>
- App metrics: <http://127.0.0.1:5000/metrics>
- Monitor metrics: <http://127.0.0.1:9100/metrics>

## Are We Using Prometheus and Grafana?

Yes, the project now supports them.

- Prometheus format metrics are exposed by the app and the monitor.
- `prometheus.yml` is included to scrape those metrics.
- `docker-compose.yml` starts the app, monitor, Prometheus, and Grafana.
- Grafana provisioning files create a Prometheus datasource and a ready dashboard.

The system still works without Docker. The custom Flask dashboard is useful for a simple demo, while Prometheus and Grafana make it look and behave more like a real SRE platform.

## Alternative: Prometheus and Grafana Against Local Python

Run the Python system first (app + monitor):

```powershell
python run_system.py
```

In another terminal:

```powershell
docker compose up -d
```

For this alternative mode, `prometheus.yml` must use `host.docker.internal:5000` and `host.docker.internal:9100`. The default project configuration now uses Docker service names for full Docker mode.

Open:

- Prometheus: <http://127.0.0.1:9090>
- Grafana: <http://127.0.0.1:3000>

Grafana login:

```text
username: admin
password: admin
```

Provisioned dashboards:

- `SRE Command Center`
- `SRE Reliability Deep Dive`
- `Mini SRE Incident Detection`

## Run Components Separately

Terminal 1:

```powershell
python app.py
```

Terminal 2:

```powershell
python monitor.py
```

Terminal 3:

```powershell
python dashboard.py
```

## Test Cases

Quick full test:

```powershell
python smoke_test.py
```

### Normal

Open <http://127.0.0.1:5000/>

Expected result: app returns healthy output, monitor logs status, no incident alert.

### Slow Response

Run one latency check against the slow route:

```powershell
python monitor.py --once --url http://127.0.0.1:5000/slow
```

Expected result: incident is written to `logs/incident.log`, alert is written to `logs/alerts.log`.

### Crash / Server Error

Run one failure check against the crash route:

```powershell
python monitor.py --once --url http://127.0.0.1:5000/crash
```

Expected result: HTTP 500 incident, alert, and restart remediation.

### App Down Auto-Remediation

Stop the app from the dashboard or run:

```powershell
python -c "from remediation import stop_app; stop_app()"
python monitor.py --once
```

Expected result: monitor detects the app is unreachable and restarts it.

## Project Structure

```text
.
├── app.py              # Target Flask app being monitored
├── monitor.py          # Health checks, incident detection, alert trigger
├── remediation.py      # Start, stop, restart only the managed app process
├── alerting.py         # Alert writer
├── dashboard.py        # Flask dashboard for logs and controls
├── incident_rules.py   # Severity, category, runbook, and SLO logic
├── run_system.py       # Starts app, monitor, and dashboard
├── smoke_test.py       # End-to-end verification
├── prometheus.yml      # Prometheus scrape config
├── docker-compose.yml  # Optional Prometheus + Grafana stack
├── grafana/            # Grafana datasource and dashboard provisioning
├── runbooks/           # Incident response playbooks
├── config.py           # Shared configuration
├── logger_utils.py     # Log helpers
├── requirements.txt
└── logs/
    ├── incident.log
    ├── alerts.log
    ├── remediation.log
    └── monitor.log
```

## Why This Is Safer

The remediation engine does not kill every `python.exe` process. It stores the managed target app PID in `app.pid` and only stops that process.

## Advanced Concepts Included

- Prometheus metrics from both the target app and monitor.
- Grafana dashboard provisioning.
- Incident severity classification.
- Runbooks linked from incidents and alerts.
- SLO-style error budget failure-rate tracking.
- Safe auto-remediation using a managed process PID.
- Separate logs for monitor, incidents, alerts, and remediation.
- Smoke test for end-to-end validation.
