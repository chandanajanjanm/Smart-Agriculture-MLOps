from datetime import date
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ...yield_service import estimate_yield

router = APIRouter(prefix="/api/yield", tags=["yield"])


class YieldRequest(BaseModel):
    Crop_Type: str
    Field_Size_hectares: float
    Planting_Date: date
    Soil_Type: str
    Fertilizer_Used: str
    Irrigation_Type: str


@router.post("/predict")
def predict_yield(request: YieldRequest) -> dict[str, Any]:
    try:
        result = estimate_yield(
            request.Crop_Type,
            request.Field_Size_hectares,
            request.Planting_Date,
            request.Soil_Type,
            request.Fertilizer_Used,
            request.Irrigation_Type,
        )
    except FileNotFoundError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    return {"prediction": result}
