from collections import deque
from dataclasses import dataclass

from config import ERROR_BUDGET_FAILURE_RATE, ERROR_BUDGET_WINDOW_CHECKS, LATENCY_THRESHOLD_SECONDS


@dataclass(frozen=True)
class Incident:
    title: str
    severity: str
    category: str
    runbook: str
    should_remediate: bool


class ErrorBudgetTracker:
    def __init__(self, window_size=ERROR_BUDGET_WINDOW_CHECKS):
        self.results = deque(maxlen=window_size)

    def record(self, ok):
        self.results.append(bool(ok))

    def failure_rate(self):
        if not self.results:
            return 0.0
        failures = sum(1 for result in self.results if not result)
        return failures / len(self.results)

    def is_burning_fast(self):
        return len(self.results) == self.results.maxlen and self.failure_rate() >= ERROR_BUDGET_FAILURE_RATE


def classify_http_result(url, status_code, response_time):
    if status_code >= 500:
        return Incident(
            title=f"Application returned HTTP {status_code} at {url}",
            severity="critical",
            category="availability",
            runbook="runbooks/http-5xx.md",
            should_remediate=True,
        )

    if response_time > LATENCY_THRESHOLD_SECONDS:
        return Incident(
            title=f"High latency detected: {response_time:.3f}s at {url}",
            severity="warning",
            category="latency",
            runbook="runbooks/high-latency.md",
            should_remediate=False,
        )

    return None


def classify_unreachable(url, error):
    return Incident(
        title=f"App is down or unreachable at {url}: {error}",
        severity="critical",
        category="availability",
        runbook="runbooks/app-down.md",
        should_remediate=True,
    )
