import subprocess
import sys
import time

import psutil
import requests

from config import APP_URL, BASE_DIR, HEALTH_URL, PID_FILE, REQUEST_TIMEOUT_SECONDS
from logger_utils import write_log


def _read_pid():
    if not PID_FILE.exists():
        return None
    try:
        return int(PID_FILE.read_text(encoding="utf-8").strip())
    except ValueError:
        return None


def _write_pid(pid):
    PID_FILE.write_text(str(pid), encoding="utf-8")


def _is_managed_process_running():
    pid = _read_pid()
    if pid is None:
        return False
    return psutil.pid_exists(pid)


def start_app():
    if _is_managed_process_running():
        write_log("remediation.log", f"Start skipped; app already running with PID {_read_pid()}")
        return _read_pid()

    process = subprocess.Popen(
        [sys.executable, "app.py"],
        cwd=str(BASE_DIR),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if sys.platform.startswith("win") else 0,
    )
    _write_pid(process.pid)
    write_log("remediation.log", f"Started app with PID {process.pid}")
    return process.pid


def stop_app():
    pid = _read_pid()
    if pid is None or not psutil.pid_exists(pid):
        write_log("remediation.log", "Stop skipped; no managed app process found")
        return

    process = psutil.Process(pid)
    process.terminate()
    try:
        process.wait(timeout=5)
    except psutil.TimeoutExpired:
        process.kill()
        process.wait(timeout=5)

    write_log("remediation.log", f"Stopped app with PID {pid}")
    PID_FILE.unlink(missing_ok=True)


def wait_for_health(timeout_seconds=10):
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        try:
            response = requests.get(HEALTH_URL, timeout=REQUEST_TIMEOUT_SECONDS)
            if response.status_code == 200:
                return True
        except requests.RequestException:
            pass
        time.sleep(0.5)
    return False


def restart_app(reason="unknown"):
    print("Restarting managed app...")
    write_log("remediation.log", f"Restart requested | reason={reason}")
    stop_app()
    pid = start_app()
    healthy = wait_for_health()
    result = "healthy" if healthy else "unhealthy"
    write_log("remediation.log", f"Restart completed | pid={pid} | result={result} | url={APP_URL}")
    return healthy


if __name__ == "__main__":
    restart_app(reason="manual")
