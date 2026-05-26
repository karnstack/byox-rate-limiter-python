"""FakeClock helper used by every stage test.

Tests never sleep. They construct a FakeClock, hand its .now method to the
limiter via the clock= keyword, and call .advance(seconds) to move time
forward deterministically.
"""

from __future__ import annotations

import threading


class FakeClock:
    """Thread-safe controllable clock for tests."""

    def __init__(self, start: float = 1_700_000_000.0) -> None:
        self._lock = threading.Lock()
        self._t = start

    def now(self) -> float:
        with self._lock:
            return self._t

    def advance(self, seconds: float) -> None:
        with self._lock:
            self._t += seconds
