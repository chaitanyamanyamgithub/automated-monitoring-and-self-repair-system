from urllib.parse import urlencode

import requests
from flask import Flask, jsonify, redirect, render_template_string, request, url_for

from config import (
    CONTROL_MODE,
    DASHBOARD_PORT,
    MONITORED_APP_URL,
    MONITOR_METRICS_PORT,
    PUBLIC_APP_URL,
    REQUEST_TIMEOUT_SECONDS,
)
from logger_utils import read_log, write_log


app = Flask(__name__)


PAGE = """
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta http-equiv="refresh" content="10">
  <title>Mini SRE Control Center</title>
  <style>
    :root {
      --bg: #0f1720;
      --panel: #151f2b;
      --panel-2: #1b2836;
      --text: #e6edf3;
      --muted: #93a4b7;
      --border: #2d4054;
      --ok: #37c871;
      --warn: #f4b740;
      --bad: #ff5d5d;
      --accent: #4ea1ff;
      --accent-2: #8bd3ff;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: Arial, Helvetica, sans-serif;
      background: var(--bg);
      color: var(--text);
    }
    header {
      border-bottom: 1px solid var(--border);
      background: #111b26;
      padding: 18px 28px;
      display: flex;
      justify-content: space-between;
      gap: 16px;
      align-items: center;
      flex-wrap: wrap;
    }
    h1 { margin: 0; font-size: 24px; letter-spacing: 0; }
    h2 { margin: 0 0 12px; font-size: 16px; }
    main {
      width: min(1320px, calc(100% - 32px));
      margin: 22px auto 44px;
    }
    .status-pill {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      border: 1px solid var(--border);
      border-radius: 999px;
      padding: 8px 12px;
      color: var(--muted);
      background: var(--panel);
      font-size: 14px;
    }
    .dot {
      width: 10px;
      height: 10px;
      border-radius: 999px;
      background: var(--bad);
      display: inline-block;
    }
    .dot.ok { background: var(--ok); }
    .dot.warn { background: var(--warn); }
    .flash {
      border: 1px solid {{ '#2f855a' if message_type == 'ok' else '#9b2c2c' }};
      background: {{ '#123525' if message_type == 'ok' else '#3b1717' }};
      color: var(--text);
      border-radius: 8px;
      padding: 12px 14px;
      margin-bottom: 16px;
    }
    .topline {
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 14px;
      margin-bottom: 16px;
    }
    .panel {
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 16px;
    }
    .label { color: var(--muted); font-size: 13px; }
    .metric {
      font-size: 30px;
      font-weight: 800;
      margin-top: 8px;
      color: var(--text);
    }
    .ok-text { color: var(--ok); }
    .bad-text { color: var(--bad); }
    .warn-text { color: var(--warn); }
    .actions {
      display: grid;
      grid-template-columns: 1fr auto;
      gap: 14px;
      align-items: start;
      margin-bottom: 16px;
    }
    .button-row {
      display: flex;
      gap: 10px;
      flex-wrap: wrap;
    }
    button, a.button {
      border: 1px solid var(--accent);
      background: var(--accent);
      color: #06121f;
      border-radius: 7px;
      padding: 10px 13px;
      font-weight: 800;
      text-decoration: none;
      cursor: pointer;
      min-height: 40px;
    }
    a.secondary, button.secondary {
      background: var(--panel-2);
      color: var(--accent-2);
      border-color: var(--border);
    }
    button.danger {
      background: #ff6b6b;
      border-color: #ff6b6b;
      color: #230909;
    }
    .links {
      display: flex;
      gap: 10px;
      flex-wrap: wrap;
      justify-content: flex-end;
    }
    .logs {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 16px;
    }
    pre {
      margin: 0;
      min-height: 230px;
      max-height: 380px;
      overflow: auto;
      white-space: pre-wrap;
      font-size: 13px;
      line-height: 1.45;
      background: #08111d;
      color: #d9e8ff;
      padding: 12px;
      border-radius: 6px;
      border: 1px solid #1e3348;
    }
    @media (max-width: 980px) {
      .topline, .logs, .actions { grid-template-columns: 1fr; }
      .links { justify-content: flex-start; }
    }
  </style>
</head>
<body>
  <header>
    <div>
      <h1>Mini SRE Control Center</h1>
      <div class="label">Incident detection, metrics, alerts, and remediation</div>
    </div>
    <div class="status-pill">
      <span class="dot {{ 'ok' if healthy else 'warn' if container_state == 'exited' else '' }}"></span>
      {{ 'Healthy' if healthy else 'Stopped' if container_state == 'exited' else 'Unhealthy' }}
    </div>
  </header>
  <main>
    {% if message %}
      <div class="flash">{{ message }}</div>
    {% endif %}

    <section class="topline">
      <div class="panel">
        <div class="label">Target App</div>
        <div class="metric {{ 'ok-text' if healthy else 'bad-text' }}">{{ 'UP' if healthy else 'DOWN' }}</div>
      </div>
      <div class="panel">
        <div class="label">Container State</div>
        <div class="metric {{ 'ok-text' if container_state == 'running' else 'warn-text' }}">{{ container_state|upper }}</div>
      </div>
      <div class="panel">
        <div class="label">Incidents</div>
        <div class="metric">{{ incidents|length }}</div>
      </div>
      <div class="panel">
        <div class="label">Remediations</div>
        <div class="metric">{{ remediations|length }}</div>
      </div>
    </section>

    <section class="actions panel">
      <div class="button-row">
        <form method="post" action="{{ url_for('start') }}"><button type="submit">Start</button></form>
        <form method="post" action="{{ url_for('restart') }}"><button type="submit">Restart</button></form>
        <form method="post" action="{{ url_for('stop') }}"><button class="danger" type="submit">Stop</button></form>
        <a class="button secondary" href="{{ url_for('dashboard') }}">Refresh</a>
      </div>
      <div class="links">
        <a class="button secondary" href="{{ public_app_url }}" target="_blank">App</a>
        <a class="button secondary" href="{{ public_app_url }}/slow" target="_blank">Slow</a>
        <a class="button secondary" href="{{ public_app_url }}/crash" target="_blank">Crash</a>
        <a class="button secondary" href="{{ public_app_url }}/metrics" target="_blank">App Metrics</a>
        <a class="button secondary" href="http://127.0.0.1:{{ monitor_metrics_port }}/metrics" target="_blank">Monitor Metrics</a>
        <a class="button secondary" href="http://127.0.0.1:9090/targets" target="_blank">Prometheus</a>
        <a class="button secondary" href="http://127.0.0.1:3000" target="_blank">Grafana</a>
      </div>
    </section>

    <section class="logs">
      <div class="panel"><h2>Incidents</h2><pre>{{ incidents_text }}</pre></div>
      <div class="panel"><h2>Alerts</h2><pre>{{ alerts_text }}</pre></div>
      <div class="panel"><h2>Remediation</h2><pre>{{ remediations_text }}</pre></div>
      <div class="panel"><h2>Monitor</h2><pre>{{ monitor_text }}</pre></div>
    </section>
  </main>
</body>
</html>
"""


def app_is_healthy(container_state=None):
    if CONTROL_MODE == "docker" and container_state not in (None, "running"):
        return False
    try:
        timeout = min(REQUEST_TIMEOUT_SECONDS, 1.5)
        response = requests.get(f"{MONITORED_APP_URL}/health", timeout=timeout)
        return response.status_code == 200
    except requests.RequestException:
        return False


def get_container_state():
    if CONTROL_MODE != "docker":
        return "local"
    try:
        from docker_control import container_state

        return container_state()
    except Exception as exc:
        write_log("remediation.log", f"Docker state check failed | error={exc}")
        return "unknown"


def control_app(action):
    if CONTROL_MODE == "docker":
        from docker_control import start_container, stop_container, restart_container

        actions = {
            "start": start_container,
            "stop": stop_container,
            "restart": restart_container,
        }
        actions[action]()
        return f"Docker {action} requested for target app."

    from remediation import restart_app, start_app, stop_app

    actions = {
        "start": start_app,
        "stop": stop_app,
        "restart": lambda: restart_app(reason="dashboard_manual"),
    }
    actions[action]()
    return f"Local {action} requested for target app."


def redirect_with_message(message, message_type="ok"):
    return redirect(url_for("dashboard") + "?" + urlencode({"message": message, "type": message_type}))


@app.route("/")
def dashboard():
    incidents = read_log("incident.log")
    alerts = read_log("alerts.log")
    remediations = read_log("remediation.log")
    monitor = read_log("monitor.log")
    state = get_container_state()
    healthy = app_is_healthy(state)
    return render_template_string(
        PAGE,
        healthy=healthy,
        container_state=state,
        public_app_url=PUBLIC_APP_URL,
        monitor_metrics_port=MONITOR_METRICS_PORT,
        incidents=incidents,
        alerts=alerts,
        remediations=remediations,
        incidents_text="\n".join(incidents) or "No incidents yet.",
        alerts_text="\n".join(alerts) or "No alerts yet.",
        remediations_text="\n".join(remediations) or "No remediation actions yet.",
        monitor_text="\n".join(monitor) or "Monitor has not written logs yet.",
        message=request.args.get("message", ""),
        message_type=request.args.get("type", "ok"),
    )


@app.get("/api/status")
def api_status():
    state = get_container_state()
    return jsonify(
        healthy=app_is_healthy(state),
        container_state=state,
        incidents=len(read_log("incident.log")),
        alerts=len(read_log("alerts.log")),
        remediations=len(read_log("remediation.log")),
    )


@app.route("/start", methods=["GET", "POST"])
def start():
    try:
        return redirect_with_message(control_app("start"))
    except Exception as exc:
        return redirect_with_message(str(exc), "error")


@app.route("/restart", methods=["GET", "POST"])
def restart():
    try:
        return redirect_with_message(control_app("restart"))
    except Exception as exc:
        return redirect_with_message(str(exc), "error")


@app.route("/stop", methods=["GET", "POST"])
def stop():
    try:
        return redirect_with_message(control_app("stop"))
    except Exception as exc:
        return redirect_with_message(str(exc), "error")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=DASHBOARD_PORT, debug=False, threaded=True)
