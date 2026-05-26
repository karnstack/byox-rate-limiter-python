"""Tests for Stage 5: client jitter strategies.

Read the stage on karnstack.com/build/rate-limiter/05-jitter-strategies
before debugging failures.
"""

from __future__ import annotations

from ratelimit import decorrelated_jitter, equal_jitter, full_jitter


DRAWS = 10000


def test_stage05_full_jitter_range():
    """10000 draws of full_jitter fall in [0, envelope]; mean near midpoint."""
    base = 0.1
    attempt = 4
    envelope = base * (1 << attempt)

    samples = [full_jitter(base, attempt) for _ in range(DRAWS)]
    for s in samples:
        assert 0.0 <= s <= envelope, f"draw={s} out of [0, {envelope}]"
    mean = sum(samples) / len(samples)
    midpoint = envelope / 2
    assert abs(mean - midpoint) <= envelope / 10, (
        f"mean={mean} far from midpoint {midpoint}; RNG likely not random"
    )


def test_stage05_equal_jitter_range():
    """10000 draws of equal_jitter fall in [envelope/2, envelope]."""
    base = 0.1
    attempt = 4
    envelope = base * (1 << attempt)
    floor = envelope / 2
    for _ in range(DRAWS):
        s = equal_jitter(base, attempt)
        assert floor <= s <= envelope, f"draw={s} out of [{floor}, {envelope}]"


def test_stage05_decorrelated_jitter_range():
    """Draws of decorrelated_jitter fall in [base, min(max, prev*3)]."""
    base = 0.1
    prev = 0.5
    max_s = 10.0
    upper = min(max_s, prev * 3)
    for _ in range(DRAWS):
        s = decorrelated_jitter(base, prev, max_s)
        assert base <= s <= upper, f"draw={s} out of [{base}, {upper}]"


def test_stage05_full_jitter_lower_variance_than_no_jitter():
    """1000 simulated clients backing off with full_jitter span at least
    half the envelope. With no jitter the span is zero.
    """
    base = 0.1
    attempt = 4
    envelope = base * (1 << attempt)
    samples = [full_jitter(base, attempt) for _ in range(1000)]
    spread = max(samples) - min(samples)
    assert spread >= envelope / 2, (
        f"full-jitter spread={spread} too small; want >= {envelope / 2}"
    )
