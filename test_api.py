"""HTTP contract tests for the FastAPI application."""

import json

from fastapi.testclient import TestClient
import pytest

from app import create_app


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app())


def test_initial_state(client: TestClient) -> None:
    response = client.get("/state")
    assert response.status_code == 200
    assert response.json() == {"available": {"A": 5}, "active_ids": []}


def test_successful_create_and_cancel(client: TestClient) -> None:
    created = client.post(
        "/reservations", json={"id": "api1", "sku": "A", "quantity": 2}
    )
    assert created.status_code == 201
    assert created.json() == {"id": "api1"}
    assert client.get("/state").json() == {
        "available": {"A": 3},
        "active_ids": ["api1"],
    }

    cancelled = client.delete("/reservations/api1")
    assert cancelled.status_code == 204
    assert cancelled.content == b""
    assert client.get("/state").json() == {"available": {"A": 5}, "active_ids": []}


def test_control_scenario_from_assignment(client: TestClient) -> None:
    first = client.post(
        "/reservations", json={"id": "r1", "sku": "A", "quantity": 5}
    )
    assert first.status_code == 201
    assert first.json() == {"id": "r1"}

    rejected = client.post(
        "/reservations", json={"id": "r2", "sku": "A", "quantity": 1}
    )
    assert rejected.status_code == 409
    assert rejected.json() == {"detail": "insufficient_stock"}
    assert client.get("/state").json() == {
        "available": {"A": 0},
        "active_ids": ["r1"],
    }

    assert client.delete("/reservations/r1").status_code == 204
    second = client.post(
        "/reservations", json={"id": "r2", "sku": "A", "quantity": 1}
    )
    assert second.status_code == 201
    assert client.get("/state").json() == {
        "available": {"A": 4},
        "active_ids": ["r2"],
    }


def test_each_business_error_over_http(client: TestClient) -> None:
    assert client.post(
        "/reservations", json={"id": "dup", "sku": "A", "quantity": 1}
    ).status_code == 201
    duplicate = client.post(
        "/reservations", json={"id": "dup", "sku": "A", "quantity": 1}
    )
    assert (duplicate.status_code, duplicate.json()) == (
        409, {"detail": "duplicate_id"}
    )

    unknown = client.post(
        "/reservations", json={"id": "unknown", "sku": "Z", "quantity": 1}
    )
    assert (unknown.status_code, unknown.json()) == (404, {"detail": "unknown_sku"})

    invalid = client.post(
        "/reservations", json={"id": "invalid", "sku": "A", "quantity": 0}
    )
    assert (invalid.status_code, invalid.json()) == (
        422, {"detail": "invalid_quantity"}
    )

    insufficient = client.post(
        "/reservations", json={"id": "too-much", "sku": "A", "quantity": 6}
    )
    assert (insufficient.status_code, insufficient.json()) == (
        409,
        {"detail": "insufficient_stock"},
    )

    inactive = client.delete("/reservations/not-active")
    assert (inactive.status_code, inactive.json()) == (404, {"detail": "not_active"})


def test_business_error_does_not_change_state_and_rejected_id_is_free(
    client: TestClient,
) -> None:
    before = client.get("/state").json()
    failed = client.post(
        "/reservations", json={"id": "retry-me", "sku": "A", "quantity": 99}
    )
    assert failed.status_code == 409
    assert client.get("/state").json() == before

    retried = client.post(
        "/reservations", json={"id": "retry-me", "sku": "A", "quantity": 1}
    )
    assert retried.status_code == 201


def test_id_remains_used_after_cancellation(client: TestClient) -> None:
    assert client.post(
        "/reservations", json={"id": "keep-id", "sku": "A", "quantity": 1}
    ).status_code == 201
    assert client.delete("/reservations/keep-id").status_code == 204
    duplicate = client.post(
        "/reservations", json={"id": "keep-id", "sku": "A", "quantity": 1}
    )
    assert (duplicate.status_code, duplicate.json()) == (
        409,
        {"detail": "duplicate_id"},
    )


def test_missing_required_field_returns_fastapi_422(client: TestClient) -> None:
    response = client.post("/reservations", json={"id": "missing", "sku": "A"})
    assert response.status_code == 422
    assert "detail" in response.json()


def test_malformed_json_returns_fastapi_422(client: TestClient) -> None:
    response = client.post(
        "/reservations",
        content=b'{"id":',
        headers={"content-type": "application/json"},
    )
    assert response.status_code == 422
    assert "detail" in response.json()


def test_invalid_id_format_returns_422(client: TestClient) -> None:
    response = client.post(
        "/reservations", json={"id": "not valid", "sku": "A", "quantity": 1}
    )
    assert response.status_code == 422


def test_app_config_environment_variable(tmp_path, monkeypatch) -> None:
    config = tmp_path / "custom.json"
    config.write_text(json.dumps({"stock": {"B": 8}}), encoding="utf-8")
    monkeypatch.setenv("APP_CONFIG", str(config))
    custom_client = TestClient(create_app())
    assert custom_client.get("/state").json() == {
        "available": {"B": 8},
        "active_ids": [],
    }
