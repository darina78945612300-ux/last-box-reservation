"""Direct tests for the reservation business logic."""

import pytest

from service import BusinessError, ReservationService


def test_create_reservation_decreases_available_stock() -> None:
    service = ReservationService({"A": 5})
    service.create_reservation("r1", "A", 5)
    assert service.get_state() == {"available": {"A": 0}, "active_ids": ["r1"]}


def test_cancel_reservation_returns_stock() -> None:
    service = ReservationService({"A": 5})
    service.create_reservation("r1", "A", 3)
    service.cancel_reservation("r1")
    assert service.get_state() == {"available": {"A": 5}, "active_ids": []}


def test_cancelled_id_remains_used() -> None:
    service = ReservationService({"A": 5})
    service.create_reservation("r1", "A", 1)
    service.cancel_reservation("r1")
    with pytest.raises(BusinessError, match="duplicate_id"):
        service.create_reservation("r1", "A", 1)


@pytest.mark.parametrize(
    ("reservation_id", "sku", "quantity", "status", "code"),
    [
        ("r1", "A", 1, 409, "duplicate_id"),
        ("r2", "missing", 1, 404, "unknown_sku"),
        ("r2", "A", 0, 422, "invalid_quantity"),
        ("r2", "A", 6, 409, "insufficient_stock"),
    ],
)
def test_business_errors_and_state_unchanged(
    reservation_id: str,
    sku: str,
    quantity: int,
    status: int,
    code: str,
) -> None:
    service = ReservationService({"A": 5})
    service.create_reservation("r1", "A", 1)
    before = service.get_state()
    with pytest.raises(BusinessError) as error:
        service.create_reservation(reservation_id, sku, quantity)
    assert (error.value.status_code, error.value.code) == (status, code)
    assert service.get_state() == before


def test_rejected_id_can_be_used_later() -> None:
    service = ReservationService({"A": 5})
    with pytest.raises(BusinessError, match="insufficient_stock"):
        service.create_reservation("r2", "A", 6)
    service.create_reservation("r2", "A", 5)
    assert service.get_state() == {"available": {"A": 0}, "active_ids": ["r2"]}


def test_duplicate_id_check_has_highest_priority() -> None:
    service = ReservationService({"A": 5})
    service.create_reservation("r1", "A", 1)
    with pytest.raises(BusinessError, match="duplicate_id"):
        service.create_reservation("r1", "unknown", 0)


def test_unknown_sku_precedes_invalid_quantity() -> None:
    service = ReservationService({"A": 5})
    with pytest.raises(BusinessError, match="unknown_sku"):
        service.create_reservation("r1", "unknown", 0)


def test_cancel_unknown_reservation() -> None:
    service = ReservationService({"A": 5})
    with pytest.raises(BusinessError) as error:
        service.cancel_reservation("missing")
    assert (error.value.status_code, error.value.code) == (404, "not_active")


def test_state_is_a_detached_snapshot() -> None:
    service = ReservationService({"A": 5})
    snapshot = service.get_state()
    snapshot["available"]["A"] = 999  # type: ignore[index]
    assert service.get_state()["available"] == {"A": 5}

def test_ci_demo_failure() -> None:
    assert False
