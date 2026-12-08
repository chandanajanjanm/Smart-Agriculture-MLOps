import math
from datetime import date
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, Field, field_validator

from ...database import database_connection
from ...yield_service import estimate_yield
from .auth import require_user

router = APIRouter(prefix="/api/fields", tags=["fields"])

Crop = Literal["Wheat", "Rice", "Cotton", "Maize", "Soybean"]
Soil = Literal["Clay", "Loamy", "Sandy", "Silty"]
Fertilizer = Literal["Urea", "MOP", "DAP", "NPK"]
Irrigation = Literal[
    "Rainfed",
    "Drip Irrigation",
    "Furrow/Canal Irrigation",
    "Sprinkler Irrigation",
    "Flood Irrigation",
]


class FieldCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    crop: Crop
    area_hectares: float = Field(gt=0, le=100_000)
    planting_date: date
    soil_type: Soil
    fertilizer_used: Fertilizer
    irrigation_type: Irrigation

    @field_validator("name")
    @classmethod
    def trim_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Field name cannot be blank.")
        return value


def _serialize_field(row: Any) -> dict[str, Any]:
    return {
        "id": row["id"],
        "name": row["name"],
        "crop": row["crop"],
        "area_hectares": row["area_hectares"],
        "planting_date": row["planting_date"],
        "soil_type": row["soil_type"],
        "fertilizer_used": row["fertilizer_used"],
        "irrigation_type": row["irrigation_type"],
        "yield_t_per_ha": row["yield_t_per_ha"],
        "estimated_production_tonnes": row["yield_t_per_ha"] * row["area_hectares"],
        "created_at": row["created_at"],
    }


@router.get("")
def list_fields(user: dict[str, Any] = Depends(require_user)) -> list[dict[str, Any]]:
    with database_connection() as connection:
        rows = connection.execute(
            "SELECT * FROM fields WHERE user_id = ? ORDER BY id DESC", (user["id"],)
        ).fetchall()
    return [_serialize_field(row) for row in rows]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_field(
    request: FieldCreate,
    user: dict[str, Any] = Depends(require_user),
) -> dict[str, Any]:
    try:
        predicted_yield = estimate_yield(
            request.crop,
            request.area_hectares,
            request.planting_date,
            request.soil_type,
            request.fertilizer_used,
            request.irrigation_type,
        )
    except FileNotFoundError as error:
        raise HTTPException(status_code=503, detail="The yield model is unavailable.") from error
    except (ValueError, TypeError) as error:
        raise HTTPException(status_code=422, detail="The yield model could not process these field details.") from error

    if not math.isfinite(predicted_yield):
        raise HTTPException(status_code=502, detail="The yield model returned an invalid estimate.")

    with database_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO fields (
                user_id, name, crop, area_hectares, planting_date, soil_type,
                fertilizer_used, irrigation_type, yield_t_per_ha
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user["id"],
                request.name,
                request.crop,
                request.area_hectares,
                request.planting_date.isoformat(),
                request.soil_type,
                request.fertilizer_used,
                request.irrigation_type,
                predicted_yield,
            ),
        )
        row = connection.execute(
            "SELECT * FROM fields WHERE id = ? AND user_id = ?",
            (cursor.lastrowid, user["id"]),
        ).fetchone()
    return _serialize_field(row)


@router.delete("/{field_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_field(
    field_id: int,
    response: Response,
    user: dict[str, Any] = Depends(require_user),
) -> Response:
    with database_connection() as connection:
        cursor = connection.execute(
            "DELETE FROM fields WHERE id = ? AND user_id = ?", (field_id, user["id"])
        )
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail="Field not found.")
    response.status_code = status.HTTP_204_NO_CONTENT
    return response
