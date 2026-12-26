"""FastAPI application for the Last Box reservation service."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, StrictInt, StrictStr

from service import BusinessError, ReservationService

DEFAULT_CONFIG = Path("examples/config.json")


class ReservationInput(BaseModel):
    """Validated request body for creating a reservation."""

    model_config = ConfigDict(extra="ignore")

    id: Annotated[StrictStr, Field(min_length=1, pattern=r"^[A-Za-z0-9_-]+$")]
    sku: StrictStr
    quantity: StrictInt


def load_stock(config_path: str | Path) -> dict[str, int]:
    """Read and validate the initial stock configuration."""
    path = Path(config_path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Cannot read configuration file: {path}") from exc

    if not isinstance(data, dict) or not isinstance(data.get("stock"), dict):
        raise RuntimeError('Configuration must contain an object named "stock"')
    stock = data["stock"]
    for sku, quantity in stock.items():
        if not isinstance(sku, str) or type(quantity) is not int or quantity < 0:
            raise RuntimeError("Each stock value must be a non-negative integer")
    return stock


def create_app(config_path: str | Path | None = None) -> FastAPI:
    """Create an application; useful for tests with temporary configurations."""
    selected_path = config_path or os.getenv("APP_CONFIG", str(DEFAULT_CONFIG))
    service = ReservationService(load_stock(selected_path))
    application = FastAPI(title="Последняя коробка", version="1.0.0")
    application.state.reservation_service = service

    @application.exception_handler(BusinessError)
    async def business_error_handler(
        _request: Request, exc: BusinessError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.code},
        )

    @application.post("/reservations", status_code=201)
    def create_reservation(payload: ReservationInput) -> dict[str, str]:
        service.create_reservation(payload.id, payload.sku, payload.quantity)
        return {"id": payload.id}

    @application.delete("/reservations/{reservation_id}", status_code=204)
    def cancel_reservation(reservation_id: str) -> Response:
        service.cancel_reservation(reservation_id)
        return Response(status_code=204)

    @application.get("/state")
    def get_state() -> dict[str, object]:
        return service.get_state()

    return application


app = create_app()
