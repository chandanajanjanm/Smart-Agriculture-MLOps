from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import importlib

from . import config  # noqa: F401
from .api.routes import auth, crop, fields, fertilizer, irrigation, price, weather

yield_route = importlib.import_module(".api.routes.yield", package=__package__)

app = FastAPI(title="TerraVera Field Intelligence API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:5174",
    "http://127.0.0.1:5174",
],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(crop.router)
app.include_router(fertilizer.router)
app.include_router(irrigation.router)
app.include_router(price.router)
app.include_router(yield_route.router)
app.include_router(weather.router)
app.include_router(auth.router)
app.include_router(fields.router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
