"""Tests for Stage 4: burst budget separate from sustained rate, plus
Retry-After math.

Read the stage on karnstack.com/build/rate-limiter/04-burst-and-retry-after
before debugging failures.
"""

from __future__ import annotations

import pytest

from ratelimit import Decision, SlidingWindowCounter, TokenBucket

from ._clock import FakeClock


def test_stage04_token_bucket_burst_absorbed():
    """With burst > capacity, the initial bucket level allows the full burst."""
    clk = FakeClock()
    tb = TokenBucket(10, 1.0, burst=100, clock=clk.now)
    for i in range(100):
        d = tb.allow("k")
        assert d.allowed, f"allow #{i}: allowed=False, want True (burst budget)"
    assert not tb.allow("k").allowed, "101st allow: allowed=True, want False"


def test_stage04_sustained_rate_enforced():
    """After burst drains, the bucket refills at the sustained rate."""
    clk = FakeClock()
    tb = TokenBucket(1, 1.0, burst=1, clock=clk.now)
    assert tb.allow("k").allowed  # drain.
    admitted = 0
    for _ in range(100):
        clk.advance(1.0)
        if tb.allow("k").allowed:
            admitted += 1
    assert admitted == 100, f"after 100s at rate=1/s, admitted={admitted}, want 100"


def test_stage04_token_bucket_retry_after_exact():
    """RetryAfter for a denied token-bucket call matches the exact next-token wait."""
    clk = FakeClock()
    tb = TokenBucket(1, 10.0, clock=clk.now)
    assert tb.allow("k").allowed  # drain.
    clk.advance(0.05)
    d = tb.allow("k")
    assert not d.allowed
    assert abs(d.retry_after - 0.05) <= 0.002, (
        f"retry_after={d.retry_after}, want ~0.05 (within 2ms)"
    )


def test_stage04_sliding_window_retry_after_upper_bound():
    """SlidingWindowCounter retry_after is at least the token-bucket lower bound."""
    clk = FakeClock()
    sw = SlidingWindowCounter(10, 1.0, 10, clock=clk.now)
    for _ in range(10):
        assert sw.allow("k").allowed
    d = sw.allow("k")
    assert not d.allowed
    assert d.retry_after >= 0.05, (
        f"sliding-window retry_after={d.retry_after}, want >= 0.05 (upper bound)"
    )


@pytest.mark.parametrize(
    "retry,want",
    [
        (0.0, 0),
        (0.001, 1),
        (0.2, 1),
        (0.999, 1),
        (1.5, 2),
        (2.0, 2),
        (30.0, 30),
    ],
)
def test_stage04_retry_after_rounds_to_http_seconds(retry: float, want: int):
    """Decision.retry_after_http_seconds rounds up; floor of 1 on any denial."""
    d = Decision(allowed=(retry == 0.0), retry_after=retry, remaining=0)
    got = d.retry_after_http_seconds
    assert got == want, f"retry_after={retry}: got {got}, want {want}"
