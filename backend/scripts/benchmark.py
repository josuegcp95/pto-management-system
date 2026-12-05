"""Measure API response times against a running deployment.

Logs in as a demo employee, calls the main read endpoints and the AI chatbot
several times each, and prints the median and slowest response for each.
Read-only: it never submits, approves, or cancels anything.

Run from backend/ (uses only the Python standard library):
    python -m scripts.benchmark                                # live API on Render
    python -m scripts.benchmark --base-url http://localhost:8000
"""

import argparse
import json
import statistics
import time
import urllib.request

DEFAULT_BASE_URL = "https://pto-api-m5lw.onrender.com"


def call(base_url: str, method: str, path: str, token: str | None = None, body: dict | None = None):
    """Send one request and return (seconds, parsed JSON)."""
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(base_url + path, data=data, method=method)
    request.add_header("Content-Type", "application/json")
    if token:
        request.add_header("Authorization", f"Bearer {token}")

    start = time.perf_counter()
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = response.read()
    elapsed = time.perf_counter() - start
    return elapsed, json.loads(payload) if payload else None


def measure(label: str, runs: int, fn) -> tuple[str, int, float, float]:
    times_ms = [fn() * 1000 for _ in range(runs)]
    return label, runs, statistics.median(times_ms), max(times_ms)


def main() -> None:
    parser = argparse.ArgumentParser(description="Measure PTO API response times.")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--runs", type=int, default=20, help="Requests per endpoint (default 20)")
    parser.add_argument("--chat-runs", type=int, default=5, help="Chatbot requests (default 5)")
    args = parser.parse_args()
    base = args.base_url.rstrip("/")

    call(base, "GET", "/health")  # warm-up, not counted
    _, login = call(base, "POST", "/api/v1/auth/login",
                    body={"email": "bob@example.com", "password": "bob-pass-123"})
    token = login["access_token"]

    results = [
        measure("GET /health", args.runs, lambda: call(base, "GET", "/health")[0]),
        measure("POST /api/v1/auth/login", args.runs, lambda: call(
            base, "POST", "/api/v1/auth/login",
            body={"email": "bob@example.com", "password": "bob-pass-123"})[0]),
        measure("GET /api/v1/pto/balance", args.runs,
                lambda: call(base, "GET", "/api/v1/pto/balance", token)[0]),
        measure("GET /api/v1/pto/requests", args.runs,
                lambda: call(base, "GET", "/api/v1/pto/requests", token)[0]),
        measure("POST /api/v1/ai/chat", args.chat_runs, lambda: call(
            base, "POST", "/api/v1/ai/chat", token,
            body={"message": "How many PTO hours carry over into next year?"})[0]),
    ]

    print(f"Base URL: {base}\n")
    print("| Endpoint | Requests | Median | Slowest |")
    print("|---|---|---|---|")
    for label, runs, median_ms, max_ms in results:
        print(f"| `{label}` | {runs} | {median_ms:.0f} ms | {max_ms:.0f} ms |")


if __name__ == "__main__":
    main()
