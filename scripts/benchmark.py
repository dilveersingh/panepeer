"""Reproducible small-bus timings with isolated synthetic data."""

import json
import platform
import statistics
import tempfile
import time
from pathlib import Path

from panepeer.core import Relay
from panepeer.dashboard import snapshot


def measure(fn, count=50):
    samples = []
    for i in range(count):
        start = time.perf_counter_ns()
        fn()
        samples.append((time.perf_counter_ns() - start) / 1e6)
    return {
        "median_ms": round(statistics.median(samples), 3),
        "p95_ms": round(sorted(samples)[int(count * 0.95) - 1], 3),
    }


with tempfile.TemporaryDirectory() as folder:
    a, b = [Relay(s, Path(folder)) for s in "ab"]
    a.call("register", name="api")
    b.call("register", name="web")
    print(
        json.dumps(
            {
                "platform": platform.system(),
                "python": platform.python_version(),
                "samples": 50,
                "send": measure(lambda: a.call("send", to="web", message="x" * 256)),
                "inbox": measure(lambda: b.call("inbox")),
                "summary": measure(lambda: b.call("summary")),
                "dashboard": measure(lambda: snapshot(a)),
            },
            indent=2,
        )
    )
