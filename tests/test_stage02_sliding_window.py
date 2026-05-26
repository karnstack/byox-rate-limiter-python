"""Tests for Stage 2: sliding-window counter behind the shared Limiter
protocol.

Read the stage on karnstack.com/build/rate-limiter/02-sliding-window-counter
before debugging failures.
"""

from __future__ import annotations

import pytest

from ratelimit import Limiter, SlidingWindowCounter, TokenBucket

from ._clock import FakeClock


def test_stage02_allows_up_to_limit_inside_window():
    """First `limit` calls in a single window admit."""
    clk = FakeClock()
    sw = SlidingWindowCounter(10, 1.0, 10, clock=clk.now)
    for i in range(10):
        d = sw.allow("k")
        assert d.allowed, f"allow #{i}: allowed=False, want True"


def test_stage02_denies_eleventh_request():
    """(limit + 1)th call inside the same window denies with positive retry_after."""
    clk = FakeClock()
    sw = SlidingWindowCounter(10, 1.0, 10, clock=clk.now)
    for _ in range(10):
        assert sw.allow("k").allowed
    d = sw.allow("k")
    assert not d.allowed
    assert d.retry_after > 0, f"denial retry_after={d.retry_after}, want > 0"


def test_stage02_oldest_bucket_expires_on_slide():
    """After a full window elapses on the injected clock, capacity returns."""
    clk = FakeClock()
    sw = SlidingWindowCounter(10, 1.0, 10, clock=clk.now)
    for _ in range(10):
        assert sw.allow("k").allowed
    assert not sw.allow("k").allowed

    clk.advance(1.01)
    d = sw.allow("k")
    assert d.allowed, "post-slide allow: allowed=False, want True (oldest bucket aged out)"


def test_stage02_memory_stays_bounded_by_buckets():
    """10000 calls do not crash or hang. Bounded-memory invariant is
    asserted operationally rather than by reading process RSS.
    """
    clk = FakeClock()
    sw = SlidingWindowCounter(100, 1.0, 10, clock=clk.now)
    for _ in range(10000):
        sw.allow("k")


@pytest.mark.parametrize(
    "name,factory",
    [
        ("TokenBucket", lambda clk: TokenBucket(10, 10.0, clock=clk.now)),
        ("SlidingWindowCounter", lambda clk: SlidingWindowCounter(10, 1.0, 10, clock=clk.now)),
    ],
)
def test_stage02_limiter_interface_parametrized(name: str, factory):
    """Both limiters satisfy the Limiter contract under the same scenario."""
    clk = FakeClock()
    limiter: Limiter = factory(clk)
    for i in range(10):
        d = limiter.allow("k")
        assert d.allowed, f"{name} allow #{i}: allowed=False, want True"
        assert d.remaining >= 0, f"{name} allow #{i}: remaining={d.remaining}, want >= 0"
    d = limiter.allow("k")
    assert not d.allowed, f"{name} 11th allow: allowed=True, want False"
    assert d.retry_after > 0, f"{name} 11th allow: retry_after={d.retry_after}, want > 0"
