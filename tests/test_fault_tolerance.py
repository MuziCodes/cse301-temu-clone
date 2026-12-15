"""Black-box acceptance tests for Track D Fault Tolerance (Lab 6)."""

from pathlib import Path
import tempfile
import unittest

from backend.resilience.exceptions import (
    AuthenticationError,
    AuthorizationError,
    CheckpointError,
    InvalidCouponError,
    OutOfStockError,
    PaymentGatewayError,
    ResourceNotFoundError,
    SimulatedBatchFailureError,
    TemuAppError,
    ValidationError,
)
from backend.resilience.primary_processor import (
    BatchOrderRecord,
    PrimaryOrderProcessor,
)
from backend.resilience.recovery_manager import RecoveryManager
from backend.resilience.retry import (
    RetryAttemptLog,
    RetryOutcome,
    execute_with_retry,
)
from backend.resilience.settlement_controller import SettlementController


def _make_batch(count: int = 20) -> list[BatchOrderRecord]:
    """Build deterministic batch order records for settlement tests."""
    return [
        BatchOrderRecord(
            order_id=f"BATCH-{idx + 1:03d}",
            amount_cents=1000 + idx * 100,
        )
        for idx in range(count)
    ]


class TestExceptionHierarchy(unittest.TestCase):
    """Tests for TemuAppError subclasses and HTTP status codes."""

    def test_status_codes_and_inheritance(self) -> None:
        cases = [
            (ValidationError, 400),
            (AuthenticationError, 401),
            (AuthorizationError, 403),
            (ResourceNotFoundError, 404),
            (OutOfStockError, 409),
            (InvalidCouponError, 400),
            (PaymentGatewayError, 402),
            (SimulatedBatchFailureError, 500),
            (CheckpointError, 500),
        ]
        for exc_cls, expected_status in cases:
            err = exc_cls("test message")
            self.assertIsInstance(err, TemuAppError)
            self.assertEqual(err.status_code, expected_status)
            self.assertEqual(err.message, "test message")
            self.assertTrue(err.code)


class TestRetryMechanism(unittest.TestCase):
    """Tests for execute_with_retry() and fallback behavior."""

    def test_succeeds_after_transient_failures(self) -> None:
        calls = {"n": 0}

        def flaky() -> str:
            calls["n"] += 1
            if calls["n"] < 3:
                raise RuntimeError("transient error")
            return "settled"

        outcome = execute_with_retry(
            flaky,
            retries=3,
            delay_seconds=0.0,
            retryable_exceptions=(RuntimeError,),
            fallback="fallback-val",
        )
        self.assertIsInstance(outcome, RetryOutcome)
        self.assertTrue(outcome.succeeded)
        self.assertFalse(outcome.used_fallback)
        self.assertEqual(outcome.value, "settled")
        self.assertEqual(len(outcome.attempts), 3)
        self.assertTrue(
            all(isinstance(a, RetryAttemptLog) for a in outcome.attempts)
        )

    def test_exhausts_retries_and_returns_fallback(self) -> None:
        def always_fails() -> str:
            raise ValueError("permanent failure")

        outcome = execute_with_retry(
            always_fails,
            retries=2,
            delay_seconds=0.0,
            retryable_exceptions=(ValueError,),
            fallback="safe-default",
        )
        self.assertFalse(outcome.succeeded)
        self.assertTrue(outcome.used_fallback)
        self.assertEqual(outcome.value, "safe-default")
        self.assertEqual(len(outcome.attempts), 3)


class TestBatchSettlementRecovery(unittest.TestCase):
    """Tests for 3-file Primary, RecoveryManager, and SettlementController."""

    def test_settlement_controller_recovers_zero_duplicates(self) -> None:
        records = _make_batch(20)
        expected_total_cents = sum(r.amount_cents for r in records)

        with tempfile.TemporaryDirectory() as tmpdir:
            ckpt = Path(tmpdir) / "settlement_ckpt.json"
            controller = SettlementController()

            result = controller.run_batch_settlement(
                records=records,
                fail_at_index=7,
                checkpoint_path=ckpt,
            )
            self.assertEqual(result["total_orders"], 20)
            self.assertEqual(result["processed_count"], 20)
            self.assertEqual(result["primary_processed"], 7)
            self.assertEqual(result["recovered_count"], 13)
            self.assertEqual(result["duplicate_count"], 0)
            self.assertEqual(result["lost_count"], 0)
            self.assertEqual(result["failure_injected_at"], 7)
            self.assertEqual(
                result["total_settled_cents"], expected_total_cents
            )
            self.assertTrue(result["events"])

            second_run = controller.run_batch_settlement(
                records=records,
                fail_at_index=7,
                checkpoint_path=ckpt,
            )
            self.assertEqual(second_run["processed_count"], 20)
            self.assertEqual(second_run["primary_processed"], 7)
            self.assertEqual(second_run["recovered_count"], 13)
            self.assertEqual(second_run["duplicate_count"], 0)
            self.assertEqual(second_run["lost_count"], 0)

    def test_recovery_manager_resumes_from_partial_checkpoint(self) -> None:
        records = _make_batch(20)
        expected_total_cents = sum(r.amount_cents for r in records)

        with tempfile.TemporaryDirectory() as tmpdir:
            ckpt = Path(tmpdir) / "partial_ckpt.json"
            primary = PrimaryOrderProcessor()
            with self.assertRaises(SimulatedBatchFailureError):
                primary.process_batch(
                    records=records,
                    checkpoint_path=ckpt,
                    fail_at_index=7,
                )
            self.assertTrue(ckpt.exists())

            recovery = RecoveryManager()
            res = recovery.recover_and_resume(
                records=records,
                checkpoint_path=ckpt,
            )
            self.assertEqual(res["processed_count"], 20)
            self.assertEqual(res["recovered_count"], 13)
            self.assertEqual(res["duplicate_count"], 0)
            self.assertEqual(res["lost_count"], 0)
            self.assertEqual(
                res["total_settled_cents"], expected_total_cents
            )


if __name__ == "__main__":
    unittest.main()
