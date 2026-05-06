from logger_utils import write_log


def send_alert(message, severity="warning"):
    alert = f"{severity.upper()} | {message}"
    print(f"ALERT: {alert}")
    write_log("alerts.log", alert)

