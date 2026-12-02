"""Privacy-safe turn metrics: latency percentiles per path, and content-free logging."""
import os
from collections import defaultdict, deque
from threading import Lock


def preview(text: str, limit: int = 60) -> str:
    """Caller speech is personal data. It is logged only when LOG_CONTENT=1."""
    if os.getenv("LOG_CONTENT") != "1":
        return f"<{len(text)} chars>"
    return repr(text[:limit])


def _pct(sorted_values: list[float], q: float) -> float:
    return sorted_values[round(q * (len(sorted_values) - 1))]


class TurnStats:
    """Rolling window of turn latencies (seconds), grouped by processing path."""

    def __init__(self, window: int = 500):
        self._data: dict[str, deque] = defaultdict(lambda: deque(maxlen=window))
        self._lock = Lock()

    def record(self, path: str | None, seconds: float) -> None:
        with self._lock:
            self._data[path or "unknown"].append(float(seconds))

    def summary(self) -> dict[str, dict[str, float]]:
        with self._lock:
            snapshot = {k: sorted(v) for k, v in self._data.items() if v}

        out: dict[str, dict[str, float]] = {}
        everything: list[float] = []

        for path, values in snapshot.items():
            out[path] = {
                "count": len(values),
                "p50": round(_pct(values, 0.5), 3),
                "p95": round(_pct(values, 0.95), 3),
            }
            everything += values

        if everything:
            everything.sort()
            out["all"] = {
                "count": len(everything),
                "p50": round(_pct(everything, 0.5), 3),
                "p95": round(_pct(everything, 0.95), 3),
            }
        return out

    def reset(self) -> None:
        with self._lock:
            self._data.clear()


STATS = TurnStats()
