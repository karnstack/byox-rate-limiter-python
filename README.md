# karnstack/byox-rate-limiter-python

Starter template (Python) for the [Rate Limiter](https://karnstack.com/build/rate-limiter) primitive on karnstack.

Five stages. Paper- and engineering-backed tests. You implement the interface; karnstack tells you what to read at each stage.

## Prerequisites

[mise](https://mise.jdx.dev/) is the only thing you need installed globally. It pins Python 3.14 for this repo, creates a `.venv`, and runs the stage tasks.

Install mise:

```bash
curl https://mise.run | sh
```

## Quick start

```bash
mise trust              # allow this repo's .mise.toml (one time)
mise install            # installs Python 3.14 and creates .venv
mise run setup          # installs the ratelimit package + pytest
mise run stage 1        # runs the tests for stage 1 (they fail until you implement)
```

Open [stage 1 on karnstack](https://karnstack.com/build/rate-limiter/01-token-bucket). Implement `ratelimit/__init__.py` until `mise run stage 1` passes. Then move on:

```bash
mise run stage 2
```

`mise run all` runs every stage in one go.

## Layout

```
.
├── .mise.toml                                 # toolchain + tasks
├── pyproject.toml
├── ratelimit/
│   └── __init__.py                            # you implement here
└── tests/
    ├── _clock.py                              # FakeClock helper
    ├── test_stage01_token_bucket.py
    ├── test_stage02_sliding_window.py
    ├── test_stage03_counter.py
    ├── test_stage04_burst_retry_after.py
    └── test_stage05_jitter.py
```

## Stages

1. Token bucket (single-process)
2. Sliding-window counter behind a shared Limiter protocol
3. Pluggable Counter backend (in-memory; Redis Lua documented)
4. Burst budget and Retry-After math
5. Client jitter strategies (full, equal, decorrelated)

Each stage is described on karnstack. Read first, then implement.

## What you are building

A rate limiter with two interchangeable algorithms behind a single protocol, a swappable counter backend so multi-process production wiring is a constructor change, exact and conservative `Retry-After` math, and the three client-side jitter strategies that prevent the next thundering-herd.

## Papers and engineering references

- IETF (1999). [RFC 2698: A Two Rate Three Color Marker](https://www.rfc-editor.org/rfc/rfc2698).
- IETF (2022). [RFC 9110: HTTP Semantics, section 10.2.3 Retry-After](https://www.rfc-editor.org/rfc/rfc9110.html#section-10.2.3).
- Brooker, M. (2015). [Exponential Backoff and Jitter](https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/). AWS Architecture Blog.
- Cloudflare (2017). [How we built rate limiting capable of scaling to millions of domains](https://blog.cloudflare.com/counting-things-a-lot-of-different-things/).
- Tarjan, P. (2017). [Scaling your API with rate limiters](https://stripe.com/blog/rate-limiters). Stripe Engineering Blog.

## License

MIT. See [LICENSE](LICENSE). Your fork is yours.
