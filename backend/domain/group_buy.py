"""Group-Buy Factory Drops ('Squad Deals') OOP domain model (Lab 3 & Twist).

Demonstrates private encapsulation, immutable parameter objects, thread-safe
slot locking, and composition with Lab 4's pure functional tier-pricing engine.
"""

from __future__ import annotations

from dataclasses import dataclass
import threading
import time
from typing import Any

from backend.domain.functional_pipeline import (
    DEFAULT_SQUAD_TIERS,
    SquadTierRule,
    apply_squad_discount_cents,
    evaluate_squad_tier,
)
from backend.domain.money import Money
from backend.resilience.exceptions import SquadDropError


@dataclass(frozen=True)
class SquadMember:
    """Immutable snapshot of a buyer participating in a factory squad drop."""

    member_id: str
    display_name: str
    joined_at: int
    is_simulated: bool = False


@dataclass(frozen=True)
class SquadDropSpec:
    """Immutable parameter object describing a Group-Buy Factory Drop."""

    drop_id: str
    sku: str
    title: str
    manufacturer: str
    base_cents: int
    original_cents: int
    max_slots: int = 10
    expires_epoch: int = 0
    image_path: str = "/assets/products/electronics.svg"
    tiers: tuple[SquadTierRule, ...] = DEFAULT_SQUAD_TIERS
    status: str = "OPEN"


class GroupBuyCampaign:
    """Encapsulated Group-Buy Factory Drop campaign with tiered pricing."""

    def __init__(
        self,
        spec: SquadDropSpec,
        initial_members: tuple[SquadMember, ...] = (),
    ) -> None:
        """Validate invariants and initialize thread-safe member roster."""
        if not spec.drop_id.strip():
            raise ValueError("drop_id must not be empty.")
        if spec.base_cents <= 0:
            raise ValueError("base_cents must be positive.")
        if spec.max_slots < 3:
            raise ValueError("max_slots must be at least 3.")

        self._spec = spec
        self.__base_price = Money(spec.base_cents)
        self.__members: list[SquadMember] = list(initial_members)
        self.__lock = threading.Lock()

    @property
    def drop_id(self) -> str:
        """Return unique squad drop identifier."""
        return self._spec.drop_id

    @property
    def sku(self) -> str:
        """Return target catalog SKU."""
        return self._spec.sku

    @property
    def max_slots(self) -> int:
        """Return maximum buyer capacity for this factory drop."""
        return self._spec.max_slots

    @property
    def base_price(self) -> Money:
        """Return standard storefront price before squad discount."""
        return self.__base_price

    def member_count(self) -> int:
        """Return current number of locked-in squad buyers."""
        with self.__lock:
            return len(self.__members)

    def members_snapshot(self) -> tuple[SquadMember, ...]:
        """Return an immutable tuple of joined squad members."""
        with self.__lock:
            return tuple(self.__members)

    def is_expired(self, now_epoch: int | None = None) -> bool:
        """Return True when the factory drop window has elapsed."""
        if self._spec.expires_epoch <= 0:
            return False
        current = int(time.time()) if now_epoch is None else now_epoch
        return current >= self._spec.expires_epoch

    def has_member(self, member_id: str) -> bool:
        """Return True if ``member_id`` already holds a slot."""
        clean = member_id.strip()
        with self.__lock:
            return any(m.member_id == clean for m in self.__members)

    def unlocked_tier(self) -> tuple[int, str | None, SquadTierRule | None]:
        """Evaluate current discount %, tier label, and next tier milestone."""
        return evaluate_squad_tier(self.member_count(), self._spec.tiers)

    def unlocked_unit_price(self) -> Money:
        """Compute current per-unit wholesale price for squad members."""
        discount_pct, _, _ = self.unlocked_tier()
        cents = apply_squad_discount_cents(
            self.__base_price.cents,
            discount_pct,
        )
        return Money(cents)

    def join_member(
        self,
        member_id: str,
        display_name: str,
        is_simulated: bool = False,
        now_epoch: int | None = None,
    ) -> SquadMember:
        """Reserve one slot atomically or raise SquadDropError on conflict."""
        clean_id = member_id.strip()
        clean_name = display_name.strip() or "Squad Buyer"
        if not clean_id:
            raise SquadDropError("Member identifier is required.")
        if self.is_expired(now_epoch):
            raise SquadDropError(
                f"Squad Drop '{self.drop_id}' has expired."
            )

        with self.__lock:
            if any(m.member_id == clean_id for m in self.__members):
                raise SquadDropError(
                    "You have already joined this Factory Squad Drop."
                )
            if len(self.__members) >= self._spec.max_slots:
                raise SquadDropError(
                    f"Squad Drop '{self.drop_id}' is already full "
                    f"({self._spec.max_slots}/{self._spec.max_slots})."
                )
            joined_at = int(time.time()) if now_epoch is None else now_epoch
            member = SquadMember(
                member_id=clean_id,
                display_name=clean_name,
                joined_at=joined_at,
                is_simulated=is_simulated,
            )
            self.__members.append(member)
            return member

    def to_dict(self, viewer_id: str | None = None) -> dict[str, Any]:
        """Serialize live campaign state and tier milestones for JSON API."""
        members = self.members_snapshot()
        count = len(members)
        discount_pct, tier_label, next_tier = evaluate_squad_tier(
            count, self._spec.tiers
        )
        unit_cents = apply_squad_discount_cents(
            self.__base_price.cents,
            discount_pct,
        )
        savings_cents = max(0, self.__base_price.cents - unit_cents)
        viewer_joined = (
            any(m.member_id == viewer_id for m in members)
            if viewer_id
            else False
        )
        return {
            "drop_id": self._spec.drop_id,
            "sku": self._spec.sku,
            "title": self._spec.title,
            "manufacturer": self._spec.manufacturer,
            "image_path": self._spec.image_path,
            "original_cents": self._spec.original_cents,
            "base_cents": self.__base_price.cents,
            "squad_unit_cents": unit_cents,
            "squad_savings_cents": savings_cents,
            "unlocked_discount_pct": discount_pct,
            "unlocked_tier_label": tier_label or "Forming Squad",
            "member_count": count,
            "max_slots": self._spec.max_slots,
            "slots_remaining": max(0, self._spec.max_slots - count),
            "is_full": count >= self._spec.max_slots,
            "status": "FULL" if count >= self._spec.max_slots else "OPEN",
            "expires_epoch": self._spec.expires_epoch,
            "viewer_joined": viewer_joined,
            "next_tier": (
                {
                    "min_members": next_tier.min_members,
                    "discount_pct": next_tier.discount_pct,
                    "label": next_tier.label,
                    "needed_members": max(0, next_tier.min_members - count),
                }
                if next_tier is not None
                else None
            ),
            "tiers": [
                {
                    "min_members": tier.min_members,
                    "discount_pct": tier.discount_pct,
                    "label": tier.label,
                    "unlocked": count >= tier.min_members,
                    "unit_cents": apply_squad_discount_cents(
                        self.__base_price.cents,
                        tier.discount_pct,
                    ),
                }
                for tier in self._spec.tiers
            ],
            "members": [
                {
                    "member_id": m.member_id,
                    "display_name": m.display_name,
                    "joined_at": m.joined_at,
                    "is_simulated": m.is_simulated,
                }
                for m in members
            ],
        }
