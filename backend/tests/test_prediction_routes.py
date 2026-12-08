import importlib
import unittest
from datetime import date
from unittest.mock import patch

from pydantic import ValidationError

from backend.app.api.routes import crop, fertilizer, irrigation, price

yield_route = importlib.import_module("backend.app.api.routes.yield")


class PredictionRouteTests(unittest.TestCase):
    def test_crop_prediction_uses_all_trained_features(self) -> None:
        request = crop.CropRequest(
            N=90,
            P=42,
            K=43,
            temperature=20.8,
            humidity=82,
            ph=6.5,
            rainfall=202.9,
        )
        with patch(
            "backend.app.api.routes.crop.predict", return_value="rice"
        ) as predict:
            result = crop.recommend_crop(request)

        self.assertEqual(result, {"prediction": "rice"})
        self.assertEqual(predict.call_args.args[0], "crop_recommendation_model.pkl")
        self.assertEqual(predict.call_args.args[1], request.model_dump())

    def test_fertilizer_prediction_passes_all_trained_features(self) -> None:
        request = fertilizer.FertilizerRequest(
            Soil_Type="Clay",
            Soil_pH=6.07,
            Soil_Moisture=34.98,
            Organic_Carbon=0.32,
            Electrical_Conductivity=1.87,
            Nitrogen_Level=61,
            Phosphorus_Level=44,
            Potassium_Level=84,
            Temperature=19.84,
            Humidity=83.31,
            Rainfall=1693.22,
            Crop_Type="Cotton",
            Crop_Growth_Stage="Harvest",
            Season="Kharif",
            Irrigation_Type="Canal",
            Previous_Crop="Wheat",
            Region="South",
            Fertilizer_Used_Last_Season=297.15,
            Yield_Last_Season=1.19,
        )
        with patch(
            "backend.app.api.routes.fertilizer.predict", return_value="MOP"
        ) as predict:
            result = fertilizer.predict_fertilizer(request)

        self.assertEqual(result, {"prediction": "MOP"})
        self.assertEqual(predict.call_args.args[0], "fertilizer_model.pkl")
        self.assertEqual(predict.call_args.args[1], request.model_dump())
        self.assertEqual(
            set(request.model_dump()),
            {
                "Soil_Type",
                "Soil_pH",
                "Soil_Moisture",
                "Organic_Carbon",
                "Electrical_Conductivity",
                "Nitrogen_Level",
                "Phosphorus_Level",
                "Potassium_Level",
                "Temperature",
                "Humidity",
                "Rainfall",
                "Crop_Type",
                "Crop_Growth_Stage",
                "Season",
                "Irrigation_Type",
                "Previous_Crop",
                "Region",
                "Fertilizer_Used_Last_Season",
                "Yield_Last_Season",
            },
        )

    def test_irrigation_prediction_passes_all_trained_features(self) -> None:
        request = irrigation.IrrigationRequest(
            Soil_Type="Clay",
            Soil_pH=6.14,
            Soil_Moisture=36.48,
            Organic_Carbon=0.42,
            Electrical_Conductivity=2.17,
            Temperature_C=21.9,
            Humidity=31.19,
            Rainfall_mm=1167.7,
            Sunlight_Hours=4.01,
            Wind_Speed_kmh=1.97,
            Crop_Type="Wheat",
            Crop_Growth_Stage="Vegetative",
            Season="Rabi",
            Irrigation_Type="Rainfed",
            Water_Source="Reservoir",
            Field_Area_hectare=4.73,
            Mulching_Used="Yes",
            Previous_Irrigation_mm=1.98,
            Region="South",
        )
        with patch(
            "backend.app.api.routes.irrigation.predict", return_value="Medium"
        ) as predict:
            result = irrigation.predict_irrigation(request)

        self.assertEqual(result, {"prediction": "Medium"})
        self.assertEqual(predict.call_args.args[0], "irrigation_model.pkl")
        self.assertEqual(predict.call_args.args[1], request.model_dump())
        self.assertEqual(
            set(request.model_dump()),
            {
                "Soil_Type",
                "Soil_pH",
                "Soil_Moisture",
                "Organic_Carbon",
                "Electrical_Conductivity",
                "Temperature_C",
                "Humidity",
                "Rainfall_mm",
                "Sunlight_Hours",
                "Wind_Speed_kmh",
                "Crop_Type",
                "Crop_Growth_Stage",
                "Season",
                "Irrigation_Type",
                "Water_Source",
                "Field_Area_hectare",
                "Mulching_Used",
                "Previous_Irrigation_mm",
                "Region",
            },
        )

    def test_price_prediction_excludes_target_and_validates_month(self) -> None:
        request = price.PriceRequest(
            month="2026-03",
            commodity_name="Maize",
            state_name="India",
            district_name="All",
            avg_min_price=2191.23,
            avg_max_price=2402.98,
            calculationType="Monthly",
            change=-14.43,
        )
        with patch(
            "backend.app.api.routes.price.predict", return_value=2334.72
        ) as predict:
            result = price.predict_price(request)

        self.assertEqual(result, {"prediction": 2334.72})
        self.assertEqual(predict.call_args.args[0], "price_prediction_model.pkl")
        self.assertEqual(predict.call_args.args[1], request.model_dump())
        self.assertEqual(
            set(request.model_dump()),
            {
                "month",
                "commodity_name",
                "avg_min_price",
                "avg_max_price",
                "state_name",
                "district_name",
                "calculationType",
                "change",
            },
        )
        self.assertNotIn("avg_modal_price", request.model_dump())
        with self.assertRaises(ValidationError):
            price.PriceRequest(**{**request.model_dump(), "month": "2026-13"})

    def test_yield_prediction_validates_date_before_model_call(self) -> None:
        request = yield_route.YieldRequest(
            Crop_Type="Rice",
            Field_Size_hectares=2.5,
            Planting_Date="2026-06-08",
            Soil_Type="Clay",
            Fertilizer_Used="Urea",
            Irrigation_Type="Rainfed",
        )
        with patch(
            "backend.app.api.routes.yield.estimate_yield", return_value=3.39
        ) as estimate_yield:
            result = yield_route.predict_yield(request)

        self.assertEqual(result, {"prediction": 3.39})
        self.assertEqual(
            estimate_yield.call_args.args,
            ("Rice", 2.5, date(2026, 6, 8), "Clay", "Urea", "Rainfed"),
        )
        with self.assertRaises(ValidationError):
            yield_route.YieldRequest(
                **{**request.model_dump(), "Planting_Date": "not-a-date"}
            )


if __name__ == "__main__":
    unittest.main()
