"""User domain hierarchy with encapsulation, abstraction, and RBAC."""

from __future__ import annotations

from abc import ABC, abstractmethod
import hashlib
import hmac

from backend.domain.money import Money

_PBKDF2_ITERATIONS = 120_000


class AbstractUser(ABC):
    """Abstract base class representing an authenticated platform user.

    Encapsulates credential hashes using private name-mangled attributes and
    defines role-based polymorphism for buyers and manufacturer admins.
    """

    def __init__(
        self,
        user_id: str,
        email: str,
        full_name: str,
        password_hash: str,
        salt: str,
    ) -> None:
        """Initialize core identity and credential attributes.

        Args:
            user_id: Unique user identifier.
            email: User email address.
            full_name: Display name for the user.
            password_hash: Hex-encoded PBKDF2-HMAC-SHA256 password digest.
            salt: Salt string associated with the password digest.
        """
        if not user_id or not email or not full_name:
            raise ValueError(
                "user_id, email, and full_name must be non-empty."
            )
        self._user_id: str = user_id
        self._email: str = email
        self._full_name: str = full_name
        self.__password_hash: str = password_hash
        self.__salt: str = salt

    @property
    def user_id(self) -> str:
        """Return the immutable user ID."""
        return self._user_id

    @property
    def email(self) -> str:
        """Return the user's email address."""
        return self._email

    @property
    def full_name(self) -> str:
        """Return the user's display name."""
        return self._full_name

    def verify_password(self, raw_password: str) -> bool:
        """Verify a raw password against the encapsulated PBKDF2 digest."""
        computed = hashlib.pbkdf2_hmac(
            "sha256",
            raw_password.encode("utf-8"),
            self.__salt.encode("utf-8"),
            _PBKDF2_ITERATIONS,
        ).hex()
        return hmac.compare_digest(computed, self.__password_hash)

    @abstractmethod
    def role(self) -> str:
        """Return the user's role identifier."""

    @abstractmethod
    def can_manage_catalog(self) -> bool:
        """Return True if the user may create or edit catalog products."""


class BuyerUser(AbstractUser):
    """Shopper user owning a Temu wallet balance and product wishlist."""

    def __init__(
        self,
        user_id: str,
        email: str,
        full_name: str,
        password_hash: str,
        salt: str,
        wallet_balance: Money | None = None,
        wishlist: list[str] | None = None,
    ) -> None:
        """Initialize a BuyerUser with optional wallet balance and wishlist."""
        super().__init__(
            user_id=user_id,
            email=email,
            full_name=full_name,
            password_hash=password_hash,
            salt=salt,
        )
        self._wallet_balance: Money = (
            wallet_balance if wallet_balance is not None else Money(0)
        )
        self._wishlist: list[str] = (
            list(wishlist) if wishlist is not None else []
        )

    def role(self) -> str:
        """Return ``buyer`` role string."""
        return "buyer"

    def can_manage_catalog(self) -> bool:
        """Buyers cannot manage the manufacturer catalog."""
        return False

    @property
    def wallet_balance(self) -> Money:
        """Return the current wallet balance."""
        return self._wallet_balance

    def credit_wallet(self, amount: Money) -> None:
        """Add positive ``amount`` to the buyer's wallet balance."""
        if amount.cents <= 0:
            raise ValueError("Credit amount must be positive.")
        self._wallet_balance = self._wallet_balance + amount

    def debit_wallet(self, amount: Money) -> None:
        """Deduct positive ``amount`` from the buyer's wallet balance."""
        if amount.cents <= 0:
            raise ValueError("Debit amount must be positive.")
        if amount > self._wallet_balance:
            raise ValueError("Insufficient wallet balance.")
        self._wallet_balance = self._wallet_balance - amount

    def add_to_wishlist(self, sku: str) -> None:
        """Add a product SKU to the buyer's wishlist if not already present."""
        if not sku:
            raise ValueError("SKU must be non-empty.")
        if sku not in self._wishlist:
            self._wishlist.append(sku)

    def remove_from_wishlist(self, sku: str) -> None:
        """Remove a product SKU from the wishlist when present."""
        if sku in self._wishlist:
            self._wishlist.remove(sku)

    @property
    def wishlist(self) -> list[str]:
        """Return a defensive copy of the buyer's wishlist SKUs."""
        return list(self._wishlist)


class ManufacturerAdminUser(AbstractUser):
    """Factory/manufacturer administrator authorized to manage catalog."""

    def __init__(
        self,
        user_id: str,
        email: str,
        full_name: str,
        password_hash: str,
        salt: str,
        factory_name: str,
    ) -> None:
        """Initialize a ManufacturerAdminUser with an associated factory."""
        super().__init__(
            user_id=user_id,
            email=email,
            full_name=full_name,
            password_hash=password_hash,
            salt=salt,
        )
        if not factory_name:
            raise ValueError("factory_name must be non-empty.")
        self._factory_name: str = factory_name

    def role(self) -> str:
        """Return ``admin`` role string."""
        return "admin"

    def can_manage_catalog(self) -> bool:
        """Manufacturer admins are permitted to manage catalog listings."""
        return True

    @property
    def factory_name(self) -> str:
        """Return the associated factory or supplier name."""
        return self._factory_name
