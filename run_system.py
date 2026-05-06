import subprocess
import sys
import time

from config import BASE_DIR, DASHBOARD_PORT
from logger_utils import ensure_log_files, write_log
from remediation import start_app


def main():
    ensure_log_files()
    start_app()

    monitor = subprocess.Popen([sys.executable, "monitor.py"], cwd=str(BASE_DIR))
    write_log("monitor.log", f"Monitor process started with PID {monitor.pid}")

    print("Mini SRE system is running.")
    print("Target app: http://127.0.0.1:5000")
    print(f"Dashboard: http://127.0.0.1:{DASHBOARD_PORT}")
    print("Press Ctrl+C to stop the monitor and dashboard.")

    try:
        subprocess.run([sys.executable, "dashboard.py"], cwd=str(BASE_DIR), check=False)
    except KeyboardInterrupt:
        pass
    finally:
        monitor.terminate()
        try:
            monitor.wait(timeout=5)
        except subprocess.TimeoutExpired:
            monitor.kill()
        time.sleep(0.2)
        write_log("monitor.log", "System runner stopped")


if __name__ == "__main__":
    main()
