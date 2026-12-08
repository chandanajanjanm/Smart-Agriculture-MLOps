from typing import Any

from fastapi import APIRouter, HTTPException
import pandas as pd
from pydantic import BaseModel, Field, field_validator

from ...model_service import predict

router = APIRouter(prefix="/api/price", tags=["price"])


class PriceRequest(BaseModel):
    month: str = Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    commodity_name: str
    state_name: str
    district_name: str
    avg_modal_price: float
    avg_min_price: float
    avg_max_price: float
    calculationType: str
    change: float

    @field_validator("month")
    @classmethod
    def validate_month(cls, value: str) -> str:
        try:
            pd.to_datetime(value, format="%Y-%m", errors="raise")
        except (TypeError, ValueError) as error:
            raise ValueError("Month must be a valid YYYY-MM value.") from error
        return value


@router.post("/predict")
def predict_price(request: PriceRequest) -> dict[str, Any]:
    try:
        result = predict("price_prediction_model.pkl", request.model_dump())
    except FileNotFoundError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    return {"prediction": result}
