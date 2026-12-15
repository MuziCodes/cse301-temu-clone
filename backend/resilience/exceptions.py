"""Domain and infrastructure exception hierarchy for the Temu clone (Lab 6)."""

from __future__ import annotations

from typing import Any


class TemuAppError(Exception):
    """Base application exception mapped to structured HTTP error responses."""

    default_code: str = "TEMU_APP_ERROR"
    default_status_code: int = 500

    def __init__(
        self,
        message: str,
        code: str | None = None,
        status_code: int | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        """Initialize a structured application exception."""
        super().__init__(message)
        self.message: str = message
        self.code: str = code if code is not None else self.default_code
        self.status_code: int = (
            status_code
            if status_code is not None
            else self.default_status_code
        )
        self.details: dict[str, Any] = (
            dict(details) if details is not None else {}
        )

    def to_dict(self) -> dict[str, Any]:
        """Serialize error payload for API JSON responses."""
        return {
            "error": {
                "code": self.code,
                "message": self.message,
                "details": dict(self.details),
            }
        }


class ValidationError(TemuAppError):
    """Raised when client input or domain invariants fail validation."""

    default_code = "VALIDATION_ERROR"
    default_status_code = 400


class AuthenticationError(TemuAppError):
    """Raised when user credentials or session tokens are invalid."""

    default_code = "AUTHENTICATION_ERROR"
    default_status_code = 401


class AuthorizationError(TemuAppError):
    """Raised when an authenticated actor lacks required permissions."""

    default_code = "AUTHORIZATION_ERROR"
    default_status_code = 403


class ResourceNotFoundError(TemuAppError):
    """Raised when a requested entity cannot be found."""

    default_code = "RESOURCE_NOT_FOUND"
    default_status_code = 404


class OutOfStockError(TemuAppError):
    """Raised when requested order quantity exceeds available inventory."""

    default_code = "OUT_OF_STOCK"
    default_status_code = 409


class InvalidCouponError(TemuAppError):
    """Raised when a coupon code is unknown, used, or below min spend."""

    default_code = "INVALID_COUPON"
    default_status_code = 400


class PaymentGatewayError(TemuAppError):
    """Raised when payment authorization or wallet debit fails."""

    default_code = "PAYMENT_GATEWAY_ERROR"
    default_status_code = 402


class SimulatedBatchFailureError(TemuAppError):
    """Raised to simulate a mid-batch crash during primary settlement."""

    default_code = "SIMULATED_BATCH_FAILURE"
    default_status_code = 500


class CheckpointError(TemuAppError):
    """Raised when reading, validating, or persisting checkpoints fails."""

    default_code = "CHECKPOINT_ERROR"
    default_status_code = 500


class SquadDropError(TemuAppError):
    """Raised when a Group-Buy Squad Drop invariant or slot lock fails."""

    default_code = "SQUAD_DROP_ERROR"
    default_status_code = 409
