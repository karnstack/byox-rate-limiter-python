"""Tests for Stage 1: token bucket.

Read the stage on karnstack.com/build/rate-limiter/01-token-bucket
before debugging failures.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

from ratelimit import TokenBucket

from ._clock import FakeClock


def test_stage01_full_bucket_allows_capacity():
    """First `capacity` calls admit; the next denies."""
    clk = FakeClock()
    tb = TokenBucket(10, 1.0, clock=clk.now)
    for i in range(10):
        d = tb.allow("alice")
        assert d.allowed, f"allow #{i}: allowed=False, want True"
    d = tb.allow("alice")
    assert not d.allowed, "11th allow: allowed=True, want False"


def test_stage01_denial_carries_retry_after():
    """Every denial returns a positive retry_after."""
    clk = FakeClock()
    tb = TokenBucket(1, 10.0, clock=clk.now)
    assert tb.allow("k").allowed
    d = tb.allow("k")
    assert not d.allowed
    assert d.retry_after > 0, f"denial retry_after={d.retry_after}, want > 0"


def test_stage01_refill_restores_tokens():
    """Advancing the clock by one refill interval restores a token."""
    clk = FakeClock()
    tb = TokenBucket(1, 10.0, clock=clk.now)
    assert tb.allow("k").allowed
    assert not tb.allow("k").allowed
    clk.advance(0.1)
    d = tb.allow("k")
    assert d.allowed, "after refill: allowed=False, want True"


def test_stage01_per_key_isolated():
    """Two distinct keys do not share state."""
    clk = FakeClock()
    tb = TokenBucket(2, 1.0, clock=clk.now)
    for _ in range(2):
        assert tb.allow("alice").allowed
    assert not tb.allow("alice").allowed
    for i in range(2):
        d = tb.allow("bob")
        assert d.allowed, f"bob #{i}: allowed=False, want True (isolated)"


def test_stage01_concurrent_allow_grants_at_most_capacity():
    """100 threads cannot drain more than `capacity` tokens.

    Catches check-then-act races. Informative-only under the GIL but
    still useful: a missing lock makes this flaky even with the GIL
    because the lazy refill executes Python bytecode between the read
    and the write.
    """
    clk = FakeClock()
    tb = TokenBucket(50, 0.0001, clock=clk.now)
    allowed = 0
    lock = __import__("threading").Lock()

    def worker():
        nonlocal allowed
        d = tb.allow("hot")
        if d.allowed:
            with lock:
                allowed += 1

    with ThreadPoolExecutor(max_workers=32) as ex:
        list(ex.map(lambda _: worker(), range(100)))
    assert allowed == 50, f"allowed={allowed}, want exactly 50 (capacity)"
