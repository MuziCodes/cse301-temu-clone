"""Fault-tolerant retry and fallback execution utilities (Lab 6)."""

from __future__ import annotations

from dataclasses import dataclass
import time
from typing import Callable, Generic, TypeVar

T = TypeVar("T")


@dataclass(frozen=True)
class RetryAttemptLog:
    """Immutable log record for a single execution attempt."""

    attempt_number: int
    succeeded: bool
    error_type: str | None = None
    error_message: str | None = None
    elapsed_ms: float = 0.0


@dataclass(frozen=True)
class RetryOutcome(Generic[T]):
    """Outcome summary produced by :func:`execute_with_retry`."""

    succeeded: bool
    used_fallback: bool
    value: T | None
    attempts: tuple[RetryAttemptLog, ...]
    last_error: str | None = None


def execute_with_retry(
    operation: Callable[[], T],
    retries: int = 3,
    delay_seconds: float = 0.1,
    retryable_exceptions: tuple[type[BaseException], ...] = (Exception,),
    fallback: T | None = None,
) -> RetryOutcome[T]:
    """Execute *operation* with bounded retries and safe fallback return.

    Attempts ``operation()`` up to ``retries + 1`` times using a complete
    ``try`` / ``except`` / ``else`` / ``finally`` structure. If all attempts
    raise an exception listed in ``retryable_exceptions``, returns a
    ``RetryOutcome`` populated with ``fallback`` and full attempt logs.
    """
    if retries < 0:
        raise ValueError("retries must be non-negative")
    if delay_seconds < 0.0:
        raise ValueError("delay_seconds must be non-negative")

    attempts: list[RetryAttemptLog] = []
    last_error: str | None = None

    for attempt_idx in range(retries + 1):
        start_time = time.monotonic()
        attempt_ok = False
        err_type: str | None = None
        err_msg: str | None = None
        result: T | None = None

        try:
            result = operation()
        except retryable_exceptions as exc:
            err_type = type(exc).__name__
            err_msg = str(exc)
            last_error = f"{err_type}: {err_msg}"
        else:
            attempt_ok = True
            elapsed_ms = (time.monotonic() - start_time) * 1000.0
            attempts.append(
                RetryAttemptLog(
                    attempt_number=attempt_idx + 1,
                    succeeded=True,
                    elapsed_ms=elapsed_ms,
                )
            )
            return RetryOutcome(
                succeeded=True,
                used_fallback=False,
                value=result,
                attempts=tuple(attempts),
                last_error=None,
            )
        finally:
            if not attempt_ok:
                elapsed_ms = (time.monotonic() - start_time) * 1000.0
                attempts.append(
                    RetryAttemptLog(
                        attempt_number=attempt_idx + 1,
                        succeeded=False,
                        error_type=err_type,
                        error_message=err_msg,
                        elapsed_ms=elapsed_ms,
                    )
                )

        if attempt_idx < retries and delay_seconds > 0.0:
            time.sleep(delay_seconds)

    return RetryOutcome(
        succeeded=False,
        used_fallback=True,
        value=fallback,
        attempts=tuple(attempts),
        last_error=last_error,
    )
