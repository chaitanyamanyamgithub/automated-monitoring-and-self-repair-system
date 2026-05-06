from datetime import datetime, timezone
from pathlib import Path

from config import LOG_DIR


def ensure_log_files():
    LOG_DIR.mkdir(exist_ok=True)
    for name in ("incident.log", "alerts.log", "remediation.log", "monitor.log"):
        (LOG_DIR / name).touch(exist_ok=True)


def timestamp():
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def write_log(filename, message):
    ensure_log_files()
    path = LOG_DIR / filename
    with path.open("a", encoding="utf-8") as file:
        file.write(f"{timestamp()} | {message}\n")


def read_log(filename, limit=100):
    ensure_log_files()
    path = LOG_DIR / filename
    lines = path.read_text(encoding="utf-8").splitlines()
    return lines[-limit:]

