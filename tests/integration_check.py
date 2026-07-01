import json
import time
import urllib.request


def wait_for_json(url: str, expected: dict | None = None) -> dict:
    last_error: Exception | None = None
    for _ in range(30):
        try:
            with urllib.request.urlopen(url, timeout=5) as response:
                payload = json.loads(response.read().decode("utf-8"))
            if expected is None or payload == expected:
                return payload
        except Exception as exc:
            last_error = exc
        time.sleep(1)
    raise AssertionError(
        f"{url} did not return expected JSON"
    ) from last_error


def wait_for_status(url: str, expected_status: int = 200) -> None:
    last_error: Exception | None = None
    for _ in range(30):
        try:
            with urllib.request.urlopen(url, timeout=5) as response:
                if response.status == expected_status:
                    return
        except Exception as exc:
            last_error = exc
        time.sleep(1)
    raise AssertionError(
        f"{url} did not return {expected_status}"
    ) from last_error


health = wait_for_json("http://localhost:8000/health", {"status": "ok"})
metrics = wait_for_json("http://localhost:8000/metrics")
wait_for_status("http://localhost:8501")

assert health == {"status": "ok"}
assert "cpu_percent" in metrics
assert "memory_percent" in metrics
assert "disk_percent" in metrics
