"""Karnstack BYOX: Rate Limiter, Python variant.

The interface below is the contract karnstack tests target. Do not rename
the public methods. Implementation lives in this module across five
stages:

    Stage 1: Token bucket with per-key state and an injected clock.
    Stage 2: Sliding-window counter behind a shared Limiter protocol.
    Stage 3: Counter protocol + in-memory implementation; SlidingWindow
             reads/writes through Counter so a Redis backend slots in.
    Stage 4: Separate sustained rate from burst; exact and upper-bound
             Retry-After math; RFC 9110-shaped seconds accessor.
    Stage 5: Client jitter strategies (full, equal, decorrelated).

Read the stage on karnstack.com/build/rate-limiter before implementing.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Protocol


# ---------------------------------------------------------------------------
# Decision: the value returned by every Limiter.allow call.
# ---------------------------------------------------------------------------


@dataclass
class Decision:
    """Result of one allow call.

    allowed is True if the call admits, False if rejected.
    retry_after is 0 on admit; positive seconds on reject. For token bucket
    the value is exact; for sliding-window counter it is an upper bound.
    remaining is the capacity left in the current window. Never negative.
    """

    allowed: bool
    retry_after: float
    remaining: int

    @property
    def retry_after_http_seconds(self) -> int:
        """Smallest integer second value >= retry_after, floor of 1 on any denial.

        Per RFC 9110, `Retry-After: 0` on a rejection is incoherent.

        Stage 4: implement this.
        """
        # TODO(stage4).
        return 0


# ---------------------------------------------------------------------------
# Limiter / Counter protocols.
# ---------------------------------------------------------------------------


class Limiter(Protocol):
    """Shared interface for every rate-limiting algorithm.

    Stage 2: define this and have TokenBucket + SlidingWindowCounter
    satisfy it.
    """

    def allow(self, key: str) -> Decision: ...


class Counter(Protocol):
    """Storage primitive shared rate limiters use.

    The only operation is an atomic increment that also sets a TTL on the
    key the first time the counter goes from zero to one. Production swaps
    in a Redis-backed implementation that runs the Lua script in
    .karnstack/redis-counter.lua.

    Stage 3: define this and have InMemoryCounter satisfy it.
    """

    def increment(self, key: str, ttl_seconds: float) -> int: ...


# ---------------------------------------------------------------------------
# Stage 1: TokenBucket.
# ---------------------------------------------------------------------------


class TokenBucket:
    """Per-key token bucket rate limiter."""

    def __init__(
        self,
        capacity: int,
        refill_per_sec: float,
        *,
        burst: int | None = None,
        clock: Callable[[], float] | None = None,
    ) -> None:
        """Construct a token bucket.

        capacity is the sustained capacity; burst (stage 4) is the maximum
        the bucket can ever hold (defaults to capacity).

        Stage 1: implement this for the basic single-process bucket.
        Stage 4: respect burst when provided.
        """
        # TODO(stage1/stage4): per-key state, capacity, refill rate, clock, lock.
        self._capacity = capacity
        self._refill_per_sec = refill_per_sec
        self._burst = burst if burst is not None else capacity
        self._clock = clock

    def allow(self, key: str) -> Decision:
        """Decide one unit-cost call. Lazy refill on this call; no background
        ticker.

        Stage 1: implement.
        """
        # TODO(stage1).
        del key
        return Decision(allowed=False, retry_after=0.0, remaining=0)


# ---------------------------------------------------------------------------
# Stage 2: SlidingWindowCounter.
# ---------------------------------------------------------------------------


class SlidingWindowCounter:
    """Bucketed sliding-window counter limiter."""

    def __init__(
        self,
        limit: int,
        window_seconds: float,
        buckets: int,
        *,
        clock: Callable[[], float] | None = None,
        counter: Counter | None = None,
    ) -> None:
        """Construct a sliding-window counter.

        limit calls per window_seconds; window split into buckets bins.
        counter (stage 3) overrides the default in-memory backing store.

        Stage 2: implement with a private per-key map.
        Stage 3: refactor to read/write through counter when provided.
        """
        # TODO(stage2/stage3).
        self._limit = limit
        self._window_seconds = window_seconds
        self._buckets = buckets
        self._clock = clock
        self._counter = counter

    def allow(self, key: str) -> Decision:
        """Decide one call. Returns a conservative (upper-bound) retry_after.

        Stage 2: implement.
        """
        # TODO(stage2/stage3).
        del key
        return Decision(allowed=False, retry_after=0.0, remaining=0)


# ---------------------------------------------------------------------------
# Stage 3: InMemoryCounter.
# ---------------------------------------------------------------------------


class InMemoryCounter:
    """Per-process Counter for tests and single-process services."""

    def __init__(self, *, clock: Callable[[], float] | None = None) -> None:
        """Construct an in-memory counter with optional clock injection.

        Stage 3: implement.
        """
        # TODO(stage3).
        self._clock = clock

    def increment(self, key: str, ttl_seconds: float) -> int:
        """Add one to the counter for key. If the key was absent or expired,
        reset to one and set expires_at = now + ttl_seconds.

        Stage 3: implement.
        """
        # TODO(stage3).
        del key, ttl_seconds
        return 0


# ---------------------------------------------------------------------------
# Stage 5: Client jitter strategies.
# ---------------------------------------------------------------------------


def full_jitter(base_seconds: float, attempt: int) -> float:
    """Uniformly random in [0, base_seconds * 2 ** attempt].

    Recommended default in the Brooker 2015 AWS post.

    Stage 5: implement.
    """
    # TODO(stage5).
    del base_seconds, attempt
    return 0.0


def equal_jitter(base_seconds: float, attempt: int) -> float:
    """Uniformly random in [envelope / 2, envelope] where
    envelope = base_seconds * 2 ** attempt.

    Stage 5: implement.
    """
    # TODO(stage5).
    del base_seconds, attempt
    return 0.0


def decorrelated_jitter(
    base_seconds: float, prev_seconds: float, max_seconds: float
) -> float:
    """Uniformly random in [base_seconds, min(max_seconds, prev_seconds * 3)].

    Stateful: callers thread prev_seconds through successive retry attempts.

    Stage 5: implement.
    """
    # TODO(stage5).
    del base_seconds, prev_seconds, max_seconds
    return 0.0
