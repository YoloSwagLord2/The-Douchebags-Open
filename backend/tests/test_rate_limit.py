from app.services.rate_limit import FailureLimiter


class _Clock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def test_blocks_after_max_failures_and_recovers_after_window() -> None:
    clock = _Clock()
    limiter = FailureLimiter(3, 60, clock=clock)

    for _ in range(2):
        limiter.record_failure("ip|joost")
    assert limiter.retry_after("ip|joost") == 0

    limiter.record_failure("ip|joost")
    assert limiter.retry_after("ip|joost") > 0
    assert limiter.retry_after("ip|someone-else") == 0

    clock.now = 61
    assert limiter.retry_after("ip|joost") == 0


def test_reset_clears_failures() -> None:
    limiter = FailureLimiter(1, 60, clock=_Clock())
    limiter.record_failure("key")
    assert limiter.retry_after("key") > 0

    limiter.reset("key")
    assert limiter.retry_after("key") == 0


def test_key_table_stays_bounded() -> None:
    clock = _Clock()
    limiter = FailureLimiter(5, 60, clock=clock, max_keys=3)
    for index in range(10):
        limiter.record_failure(f"key-{index}")

    assert len(limiter._failures) <= 3
