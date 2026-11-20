"""Body composition tracking: weight, measurements, body fat, and trends."""

import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from app.core.durable import durable_dict

router = APIRouter()


class BodyMeasurement(BaseModel):
    weight_kg: float | None = Field(None, ge=20, le=300, examples=[78.5])
    body_fat_pct: float | None = Field(None, ge=1, le=60, examples=[15.2])
    muscle_mass_kg: float | None = Field(None, ge=10, le=150, examples=[35.0])
    chest_cm: float | None = Field(None, ge=40, le=200, examples=[98.0])
    waist_cm: float | None = Field(None, ge=40, le=200, examples=[80.0])
    hips_cm: float | None = Field(None, ge=40, le=200, examples=[95.0])
    bicep_cm: float | None = Field(None, ge=15, le=80, examples=[35.0])
    thigh_cm: float | None = Field(None, ge=25, le=100, examples=[55.0])
    notes: str | None = Field(None, max_length=200)


class MeasurementResponse(BaseModel):
    id: str
    date: str
    weight_kg: float | None
    body_fat_pct: float | None
    muscle_mass_kg: float | None
    measurements: dict
    logged_at: str


class CompositionTrend(BaseModel):
    period: str  # "7d", "30d", "90d"
    weight_change: float | None = None
    body_fat_change: float | None = None
    muscle_change: float | None = None
    waist_change: float | None = None


# In-memory storage
measurements = durable_dict("app.api.v1.endpoints.body_composition.measurements")  # user_id -> list


def _calc_trend(entries: list, days: int) -> CompositionTrend:
    """Change over the period, per measure, between the first and last entries that recorded it."""
    cutoff = (datetime.now(UTC) - timedelta(days=days)).isoformat()
    recent = [e for e in entries if e["logged_at"] >= cutoff]

    def change(get) -> float | None:
        vals = [v for v in (get(e) for e in recent) if v is not None]
        return round(vals[-1] - vals[0], 1) if len(vals) >= 2 else None

    return CompositionTrend(
        period=f"{days}d",
        weight_change=change(lambda e: e.get("weight_kg")),
        body_fat_change=change(lambda e: e.get("body_fat_pct")),
        muscle_change=change(lambda e: e.get("muscle_mass_kg")),
        waist_change=change(lambda e: e.get("measurements", {}).get("waist")),
    )


@router.get("/measurements", response_model=list[MeasurementResponse])
async def list_measurements(user_id: str = Query("default"), days: int = Query(30, ge=1, le=365)):
    """List body measurements."""
    entries = measurements.get(user_id, [])[-days:]
    return [
        MeasurementResponse(
            id=e["id"],
            date=e["date"],
            weight_kg=e.get("weight_kg"),
            body_fat_pct=e.get("body_fat_pct"),
            muscle_mass_kg=e.get("muscle_mass_kg"),
            measurements=e.get("measurements", {}),
            logged_at=e["logged_at"],
        )
        for e in entries
    ]


@router.post("/measurements", response_model=MeasurementResponse, status_code=201)
async def log_measurement(m: BodyMeasurement, user_id: str = Query("default")):
    """Log a body measurement."""
    if not any([m.weight_kg, m.body_fat_pct, m.muscle_mass_kg, m.chest_cm, m.waist_cm]):
        raise HTTPException(status_code=400, detail="Provide at least one measurement")

    today = datetime.now(UTC).strftime("%Y-%m-%d")
    entry = {
        "id": str(uuid.uuid4())[:8],
        "date": today,
        "weight_kg": m.weight_kg,
        "body_fat_pct": m.body_fat_pct,
        "muscle_mass_kg": m.muscle_mass_kg,
        "measurements": {
            k: v
            for k, v in {
                "chest": m.chest_cm,
                "waist": m.waist_cm,
                "hips": m.hips_cm,
                "bicep": m.bicep_cm,
                "thigh": m.thigh_cm,
            }.items()
            if v is not None
        },
        "notes": m.notes,
        "logged_at": datetime.now(UTC).isoformat(),
    }
    measurements.setdefault(user_id, []).append(entry)
    return MeasurementResponse(
        id=entry["id"],
        date=today,
        weight_kg=entry["weight_kg"],
        body_fat_pct=entry["body_fat_pct"],
        muscle_mass_kg=entry["muscle_mass_kg"],
        measurements=entry["measurements"],
        logged_at=entry["logged_at"],
    )


@router.get("/trends", response_model=dict)
async def get_trends(user_id: str = Query("default")):
    """Get body composition trends for 7d, 30d, 90d."""
    user_data = measurements.get(user_id, [])
    return {
        "7d": _calc_trend(user_data, 7).model_dump(),
        "30d": _calc_trend(user_data, 30).model_dump(),
        "90d": _calc_trend(user_data, 90).model_dump(),
    }


@router.delete("/measurements/{measurement_id}")
async def delete_measurement(measurement_id: str, user_id: str = Query("default")):
    """Delete a measurement."""
    user_data = measurements.get(user_id, [])
    for i, e in enumerate(user_data):
        if e["id"] == measurement_id:
            user_data.pop(i)
            return {"deleted": True}
    raise HTTPException(status_code=404, detail="Measurement not found")
