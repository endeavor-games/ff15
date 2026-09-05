from __future__ import annotations

import pytest

from src.performance.infrastructure.etl.riot.rate_limiter import RateLimiter


def _fake_clock(start: float = 0.0):
    state = {"t": start}

    def now() -> float:
        return state["t"]

    return state, now


def test_first_call_never_sleeps():
    state, now = _fake_clock()
    slept = []
    limiter = RateLimiter(1.2, now=now, sleep=slept.append)

    limiter.wait()

    assert slept == []


def test_second_call_sleeps_for_remaining_interval():
    state, now = _fake_clock()
    slept = []

    def sleep(seconds: float) -> None:
        slept.append(seconds)
        state["t"] += seconds

    limiter = RateLimiter(1.2, now=now, sleep=sleep)
    limiter.wait()
    state["t"] += 0.5  # só 0.5s se passaram desde a última chamada
    limiter.wait()

    assert slept == pytest.approx([0.7])


def test_call_after_interval_elapsed_does_not_sleep():
    state, now = _fake_clock()
    slept = []
    limiter = RateLimiter(1.2, now=now, sleep=slept.append)

    limiter.wait()
    state["t"] += 2.0  # bem mais que o intervalo mínimo
    limiter.wait()

    assert slept == []
