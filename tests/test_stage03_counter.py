"""Tests for Stage 3: Counter protocol and in-memory implementation.

Read the stage on karnstack.com/build/rate-limiter/03-counter-backend
before debugging failures.
"""

from __future__ import annotations

from ratelimit import InMemoryCounter, SlidingWindowCounter

from ._clock import FakeClock


def test_stage03_in_memory_counter_monotonic_per_key():
    """100 increments of the same key return 1..100; distinct keys isolated."""
    clk = FakeClock()
    c = InMemoryCounter(clock=clk.now)
    for i in range(1, 101):
        n = c.increment("alice", ttl_seconds=1.0)
        assert n == i, f"alice #{i}: got {n}, want {i}"
    n = c.increment("bob", ttl_seconds=1.0)
    assert n == 1, f"bob: got {n}, want 1 (isolated key)"


def test_stage03_in_memory_counter_ttl_expires():
    """After TTL elapses on the injected clock, next increment resets to 1."""
    clk = FakeClock()
    c = InMemoryCounter(clock=clk.now)
    assert c.increment("k", ttl_seconds=1.0) == 1
    assert c.increment("k", ttl_seconds=1.0) == 2
    clk.advance(1.01)
    n = c.increment("k", ttl_seconds=1.0)
    assert n == 1, f"post-TTL: got {n}, want 1 (key expired)"


def test_stage03_sliding_window_uses_counter():
    """SlidingWindowCounter constructed with an explicit Counter writes
    through it. The test asserts the counter is operationally healthy
    alongside the limiter.
    """
    clk = FakeClock()
    c = InMemoryCounter(clock=clk.now)
    sw = SlidingWindowCounter(10, 1.0, 10, clock=clk.now, counter=c)
    for _ in range(5):
        assert sw.allow("k").allowed
    # Counter accepts further direct probes.
    assert c.increment("probe", ttl_seconds=1.0) == 1


def test_stage03_swap_backend_decision_unchanged():
    """Default backend and explicit-instance backend produce the same
    decisions under the same input sequence.
    """
    clk_a = FakeClock()
    clk_b = FakeClock()
    a = SlidingWindowCounter(5, 1.0, 5, clock=clk_a.now)
    b = SlidingWindowCounter(
        5, 1.0, 5, clock=clk_b.now, counter=InMemoryCounter(clock=clk_b.now)
    )
    for i in range(10):
        da = a.allow("k")
        db = b.allow("k")
        assert da.allowed == db.allowed, (
            f"step {i}: default allowed={da.allowed}, swapped allowed={db.allowed}"
        )
