"""Business logic for the Last Box reservation service."""

from __future__ import annotations


class BusinessError(Exception):
    """An expected business-rule rejection with an HTTP-ready error code."""

    def __init__(self, status_code: int, code: str) -> None:
        self.status_code = status_code
        self.code = code
        super().__init__(code)


class ReservationService:
    """Manage available stock and reservations independently of HTTP."""

    def __init__(self, initial_stock: dict[str, int]) -> None:
        if not isinstance(initial_stock, dict):
            raise ValueError("stock must be an object")

        for sku, quantity in initial_stock.items():
            if not isinstance(sku, str) or type(quantity) is not int or quantity < 0:
                raise ValueError("stock must map SKU strings to non-negative integers")

        self._initial_skus = set(initial_stock)
        self._available = initial_stock.copy()
        self._active: dict[str, tuple[str, int]] = {}
        self._used_ids: set[str] = set()

    def create_reservation(self, reservation_id: str, sku: str, quantity: int) -> None:
        """Create a reservation or raise the first applicable business error."""
        if reservation_id in self._used_ids:
            raise BusinessError(409, "duplicate_id")
        if sku not in self._initial_skus:
            raise BusinessError(404, "unknown_sku")
        if quantity < 1:
            raise BusinessError(422, "invalid_quantity")
        if self._available[sku] < quantity:
            raise BusinessError(409, "insufficient_stock")

        self._available[sku] -= quantity
        self._active[reservation_id] = (sku, quantity)
        self._used_ids.add(reservation_id)

    def cancel_reservation(self, reservation_id: str) -> None:
        """Cancel an active reservation and return its items to available stock."""
        reservation = self._active.pop(reservation_id, None)
        if reservation is None:
            raise BusinessError(404, "not_active")

        sku, quantity = reservation
        self._available[sku] += quantity

    def get_state(self) -> dict[str, object]:
        """Return a detached snapshot of the current service state."""
        return {
            "available": self._available.copy(),
            "active_ids": sorted(self._active),
        }
