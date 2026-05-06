import json
import socket

from config import DOCKER_SOCKET, TARGET_CONTAINER_NAME
from logger_utils import write_log


class DockerControlError(RuntimeError):
    pass


def _docker_request(method, path):
    request = (
        f"{method} {path} HTTP/1.1\r\n"
        "Host: docker\r\n"
        "User-Agent: mini-sre-dashboard\r\n"
        "Connection: close\r\n"
        "Content-Length: 0\r\n"
        "\r\n"
    ).encode("utf-8")

    try:
        client = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        client.settimeout(8)
        client.connect(DOCKER_SOCKET)
        client.sendall(request)
        chunks = []
        while True:
            data = client.recv(65536)
            if not data:
                break
            chunks.append(data)
    except OSError as exc:
        raise DockerControlError(f"Docker socket error: {exc}") from exc
    finally:
        try:
            client.close()
        except Exception:
            pass

    raw = b"".join(chunks)
    header, _, body = raw.partition(b"\r\n\r\n")
    status_line = header.splitlines()[0].decode("utf-8", errors="replace")
    parts = status_line.split()
    status = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 0
    return status, body


def container_state(container_name=TARGET_CONTAINER_NAME):
    status, body = _docker_request("GET", f"/containers/{container_name}/json")
    if status == 404:
        return "missing"
    if status >= 400:
        return "unknown"
    text = body.decode("utf-8", errors="replace")
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1:
        return "unknown"
    payload = json.loads(text[start : end + 1])
    return payload.get("State", {}).get("Status", "unknown")


def start_container(container_name=TARGET_CONTAINER_NAME):
    status, _ = _docker_request("POST", f"/containers/{container_name}/start")
    if status not in (204, 304):
        raise DockerControlError(f"Unable to start container {container_name}; Docker returned HTTP {status}")
    write_log("remediation.log", f"Docker start requested | container={container_name} | status={status}")


def stop_container(container_name=TARGET_CONTAINER_NAME):
    status, _ = _docker_request("POST", f"/containers/{container_name}/stop?t=5")
    if status not in (204, 304):
        raise DockerControlError(f"Unable to stop container {container_name}; Docker returned HTTP {status}")
    write_log("remediation.log", f"Docker stop requested | container={container_name} | status={status}")


def restart_container(container_name=TARGET_CONTAINER_NAME):
    status, _ = _docker_request("POST", f"/containers/{container_name}/restart?t=5")
    if status != 204:
        raise DockerControlError(f"Unable to restart container {container_name}; Docker returned HTTP {status}")
    write_log("remediation.log", f"Docker restart requested | container={container_name} | status={status}")
