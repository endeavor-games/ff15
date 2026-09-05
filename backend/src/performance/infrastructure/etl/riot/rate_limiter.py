"""Rate limiter de intervalo mínimo entre chamadas — sem token bucket, o
volume desta ETL (fixture pequeno) não justifica mais que isso. `now`/
`sleep` são injetáveis pra ser testável sem esperar de verdade."""
from __future__ import annotations

import time
from collections.abc import Callable


class RateLimiter:
    def __init__(
        self,
        min_interval_seconds: float,
        *,
        now: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._min_interval = min_interval_seconds
        self._now = now
        self._sleep = sleep
        self._last_call: float | None = None

    def wait(self) -> None:
        if self._last_call is not None:
            remaining = self._min_interval - (self._now() - self._last_call)
            if remaining > 0:
                self._sleep(remaining)
        self._last_call = self._now()
