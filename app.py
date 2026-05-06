from flask import Flask, Response, jsonify, request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
import random
import time


app = Flask(__name__)

REQUEST_COUNT = Counter(
    "target_app_requests_total",
    "Total HTTP requests handled by the target app",
    ["method", "endpoint", "status"],
)
REQUEST_LATENCY = Histogram(
    "target_app_request_duration_seconds",
    "Target app request duration in seconds",
    ["endpoint"],
)


@app.before_request
def before_request():
    request._start_time = time.time()


@app.after_request
def after_request(response):
    endpoint = request.endpoint or "unknown"
    duration = time.time() - getattr(request, "_start_time", time.time())
    REQUEST_COUNT.labels(request.method, endpoint, response.status_code).inc()
    REQUEST_LATENCY.labels(endpoint).observe(duration)
    return response


@app.route("/")
def home():
    return jsonify(
        service="target-app",
        status="running",
        message="App is running fine!",
    )


@app.route("/health")
def health():
    return jsonify(status="ok"), 200


@app.route("/metrics")
def metrics():
    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)


@app.route("/slow")
def slow():
    time.sleep(3)
    return jsonify(status="slow", message="Slow response simulated"), 200


@app.route("/unstable")
def unstable():
    if random.random() < 0.5:
        return jsonify(status="error", message="Random failure simulated"), 500
    return jsonify(status="ok", message="Random check passed"), 200


@app.route("/crash")
def crash():
    raise RuntimeError("Simulated application crash")


if __name__ == "__main__":
    # Bind to all interfaces so Prometheus (in Docker) can scrape /metrics.
    app.run(host="0.0.0.0", port=5000, debug=False, use_reloader=False)
