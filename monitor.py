import argparse
import time

from prometheus_client import Counter, Gauge, Histogram, start_http_server
import requests

from alerting import send_alert
from config import CHECK_INTERVAL_SECONDS, HEALTH_URL, MONITOR_METRICS_PORT, REQUEST_TIMEOUT_SECONDS
from incident_rules import ErrorBudgetTracker, classify_http_result, classify_unreachable
from logger_utils import ensure_log_files, write_log


CHECKS_TOTAL = Counter("sre_monitor_checks_total", "Total checks executed by the monitor", ["result"])
INCIDENTS_TOTAL = Counter("sre_incidents_total", "Total incidents detected", ["severity", "category"])
REMEDIATIONS_TOTAL = Counter("sre_remediations_total", "Total remediation actions requested", ["reason"])
RESPONSE_TIME = Histogram("sre_monitor_response_time_seconds", "Observed response time from monitored URL")
APP_UP = Gauge("sre_app_up", "1 when the monitored app is healthy, 0 otherwise")
ERROR_BUDGET_BURN_RATE = Gauge("sre_error_budget_failure_rate", "Recent failure rate across monitor checks")

ERROR_BUDGET = ErrorBudgetTracker()
_METRICS_STARTED = False


def start_metrics_server_once(port=MONITOR_METRICS_PORT):
    global _METRICS_STARTED
    if not _METRICS_STARTED:
        start_http_server(port, addr="0.0.0.0")
        _METRICS_STARTED = True
        write_log("monitor.log", f"Prometheus metrics exposed on http://0.0.0.0:{port}/metrics")


def record_incident(incident):
    event = (
        f"{incident.severity.upper()} | {incident.category} | {incident.title} "
        f"| runbook={incident.runbook}"
    )
    print(f"INCIDENT: {event}")
    write_log("incident.log", event)
    send_alert(f"{incident.title} | runbook={incident.runbook}", severity=incident.severity)
    INCIDENTS_TOTAL.labels(incident.severity, incident.category).inc()


def record_budget(ok):
    ERROR_BUDGET.record(ok)
    ERROR_BUDGET_BURN_RATE.set(ERROR_BUDGET.failure_rate())
    if ERROR_BUDGET.is_burning_fast():
        write_log(
            "incident.log",
            f"WARNING | slo | Error budget burning fast | failure_rate={ERROR_BUDGET.failure_rate():.2f}",
        )


def check_once(url=HEALTH_URL, remediate=True):
    start_metrics_server_once()
    start = time.time()
    try:
        response = requests.get(url, timeout=REQUEST_TIMEOUT_SECONDS)
        response_time = time.time() - start
        RESPONSE_TIME.observe(response_time)
        status_message = f"Status={response.status_code} | Time={response_time:.3f}s | URL={url}"
        print(status_message)
        write_log("monitor.log", status_message)

        incident = classify_http_result(url, response.status_code, response_time)
        ok = incident is None
        APP_UP.set(1 if response.status_code < 500 else 0)
        CHECKS_TOTAL.labels("success" if ok else "incident").inc()
        record_budget(ok)

        if incident:
            record_incident(incident)
            if remediate and incident.should_remediate:
                from remediation import restart_app

                REMEDIATIONS_TOTAL.labels(incident.category).inc()
                restart_app(reason=f"http_{response.status_code}")
            return False

        return True

    except requests.RequestException as exc:
        APP_UP.set(0)
        CHECKS_TOTAL.labels("unreachable").inc()
        record_budget(False)
        incident = classify_unreachable(url, exc)
        record_incident(incident)
        if remediate:
            from remediation import restart_app

            REMEDIATIONS_TOTAL.labels("unreachable").inc()
            restart_app(reason="unreachable")
        return False


def run_monitor(url=HEALTH_URL, interval=CHECK_INTERVAL_SECONDS, remediate=True, ensure_app=False):
    ensure_log_files()
    start_metrics_server_once()
    if ensure_app:
        from remediation import start_app

        start_app()

    write_log("monitor.log", f"Monitor started | url={url} | interval={interval}s | remediate={remediate}")
    while True:
        check_once(url=url, remediate=remediate)
        time.sleep(interval)


def parse_args():
    parser = argparse.ArgumentParser(description="Monitor the target Flask app and trigger remediation.")
    parser.add_argument("--url", default=HEALTH_URL, help="URL to monitor")
    parser.add_argument("--interval", type=int, default=CHECK_INTERVAL_SECONDS, help="Seconds between checks")
    parser.add_argument("--no-remediation", action="store_true", help="Detect and alert without restarting")
    parser.add_argument("--ensure-app", action="store_true", help="Start the managed app if it is not already running")
    parser.add_argument("--once", action="store_true", help="Run one health check and exit")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    ensure_log_files()
    if args.ensure_app:
        from remediation import start_app

        start_app()
    if args.once:
        check_once(url=args.url, remediate=not args.no_remediation)
    else:
        run_monitor(
            url=args.url,
            interval=args.interval,
            remediate=not args.no_remediation,
            ensure_app=False,
        )
