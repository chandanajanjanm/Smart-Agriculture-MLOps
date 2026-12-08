from datetime import date
from typing import Any

from .model_service import predict


def estimate_yield(
    crop: str,
    area_hectares: float,
    planting_date: date | str,
    soil_type: str,
    fertilizer_used: str,
    irrigation_type: str,
) -> float:
    result: Any = predict(
        "random_forest_model.pkl",
        {
            "Crop Type": crop,
            "Field Size (hectares)": area_hectares,
            "Planting Date": planting_date.isoformat()
            if isinstance(planting_date, date)
            else planting_date,
            "Soil Type": soil_type,
            "Fertilizer Used": fertilizer_used,
            "Irrigation Type": irrigation_type,
        },
    )
    return float(result)
