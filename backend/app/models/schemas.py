from datetime import datetime
from enum import StrEnum
from typing import Any, TypeVar

from pydantic import BaseModel, Field

from app.core.health_validation import PHYSIOLOGICAL_RANGES

T = TypeVar("T")


class FitnessLevel(StrEnum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class PrimaryGoal(StrEnum):
    HYPERTROPHY = "hypertrophy"
    STRENGTH = "strength"
    ENDURANCE = "endurance"
    FAT_LOSS = "fat_loss"
    GENERAL_FITNESS = "general_fitness"


class ReadinessState(StrEnum):
    OPTIMAL = "OPTIMAL"
    MODERATE = "MODERATE"
    REDUCED = "REDUCED"
    DEPLETED = "DEPLETED"


class ACWRStatus(StrEnum):
    UNDER_TRAINING = "UNDER_TRAINING"
    SWEET_SPOT = "SWEET_SPOT"
    CAUTION = "CAUTION"
    DANGER_ZONE = "DANGER_ZONE"


# --- User & Baseline ---
class UserProfileCreate(BaseModel):
    # Ignored when set: the profile takes the signed-in account's email.
    email: str | None = Field(None, examples=["athlete@example.com"])
    name: str | None = Field(None, examples=["Alex Johnson"])
    fitness_level: FitnessLevel = Field(FitnessLevel.INTERMEDIATE, examples=["intermediate"])
    primary_goal: PrimaryGoal = Field(PrimaryGoal.HYPERTROPHY, examples=["hypertrophy"])
    preferred_days_per_week: int = Field(4, ge=1, le=7, examples=[4])
    equipment_access: list[str] = Field(
        ["bodyweight", "dumbbells", "barbell"], examples=[["bodyweight", "dumbbells", "barbell"]]
    )
    health_connect_enabled: bool = Field(False, examples=[True])
    age: int | None = Field(None, ge=13, le=100, examples=[28])
    gender: str | None = Field(None, examples=["female"])
    height_cm: float | None = Field(None, ge=100, le=250, examples=[175])
    work_start: str | None = Field(None, examples=["09:00"])
    work_end: str | None = Field(None, examples=["17:00"])

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "email": "athlete@example.com",
                    "name": "Alex Johnson",
                    "fitness_level": "intermediate",
                    "primary_goal": "hypertrophy",
                }
            ]
        }
    }


class UserProfileUpdate(BaseModel):
    name: str | None = None
    fitness_level: FitnessLevel | None = None
    primary_goal: PrimaryGoal | None = None
    preferred_days_per_week: int | None = Field(None, ge=1, le=7)
    equipment_access: list[str] | None = None
    health_connect_enabled: bool | None = None
    age: int | None = Field(None, ge=13, le=100)
    gender: str | None = None
    height_cm: float | None = Field(None, ge=100, le=250)
    work_start: str | None = None
    work_end: str | None = None


class UserProfileResponse(BaseModel):
    id: str
    email: str
    name: str | None = None
    fitness_level: str
    primary_goal: str
    preferred_days_per_week: int
    equipment_access: list[str]
    created_at: str | None = None
    age: int | None = None
    gender: str | None = None
    height_cm: float | None = None
    work_start: str | None = None
    work_end: str | None = None


class UserBaseline(BaseModel):
    user_id: str
    hrv_mean_rmssd: float = 50.0
    hrv_std_rmssd: float = 10.0
    rhr_baseline: float = 65.0
    sleep_target_hours: float = 8.0
    chronic_load_28d: float = 500.0


# --- Telemetry & Ingestion ---
class WearableBiometrics(BaseModel):
    sleep_duration_hours: float | None = Field(
        None, ge=PHYSIOLOGICAL_RANGES["sleep_duration_hours"][0], le=PHYSIOLOGICAL_RANGES["sleep_duration_hours"][1]
    )
    sleep_efficiency_pct: float | None = Field(
        None, ge=PHYSIOLOGICAL_RANGES["sleep_efficiency_pct"][0], le=PHYSIOLOGICAL_RANGES["sleep_efficiency_pct"][1]
    )
    hrv_rmssd: float | None = Field(
        None, ge=PHYSIOLOGICAL_RANGES["hrv_rmssd"][0], le=PHYSIOLOGICAL_RANGES["hrv_rmssd"][1]
    )
    resting_heart_rate: int | None = Field(
        None, ge=PHYSIOLOGICAL_RANGES["resting_heart_rate"][0], le=PHYSIOLOGICAL_RANGES["resting_heart_rate"][1]
    )
    steps: int | None = Field(None, ge=PHYSIOLOGICAL_RANGES["steps"][0], le=PHYSIOLOGICAL_RANGES["steps"][1])
    active_calories: float | None = Field(
        None, ge=PHYSIOLOGICAL_RANGES["active_calories"][0], le=PHYSIOLOGICAL_RANGES["active_calories"][1]
    )


class SubjectiveCheckin(BaseModel):
    soreness: int = Field(ge=1, le=10, description="1 (extremely sore) to 10 (fresh)")
    fatigue: int = Field(ge=1, le=10, description="1 (exhausted) to 10 (energized)")
    stress: int = Field(ge=1, le=10, description="1 (relaxed) to 10 (extreme stress)")
    sore_muscle_groups: list[str] = []
    pain_flagged: bool = False
    illness_flagged: bool = False


class RecoveryCalculationRequest(BaseModel):
    user_id: str = Field(..., examples=["user-123"])
    log_date: str = Field(..., examples=["2026-01-15"])
    wearable_data: WearableBiometrics | None = Field(
        None, examples=[{"hrv_rmssd": 48, "sleep_duration_hours": 7.5, "sleep_efficiency_pct": 88}]
    )
    subjective_checkin: SubjectiveCheckin | None = Field(None, examples=[{"soreness": 7, "fatigue": 8, "stress": 3}])
    current_acute_load: float | None = Field(None, examples=[520])
    current_chronic_load: float | None = Field(None, examples=[500])

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "user_id": "user-123",
                    "log_date": "2026-01-15",
                    "wearable_data": {"hrv_rmssd": 48, "sleep_duration_hours": 7.5},
                    "subjective_checkin": {"soreness": 7, "fatigue": 8, "stress": 3},
                    "current_acute_load": 520,
                    "current_chronic_load": 500,
                }
            ]
        }
    }


class RecoveryMetricsBreakdown(BaseModel):
    hrv_z_score: float | None = None
    sleep_score: float
    subjective_score: float
    acwr: float | None = None
    acwr_status: ACWRStatus


class RecoveryCalculationResponse(BaseModel):
    recovery_score: int = Field(ge=0, le=100)
    readiness_state: ReadinessState
    metrics_breakdown: RecoveryMetricsBreakdown
    recommendation_directive: str
    ml_insights: dict[str, Any] | None = None
    agent_recommendations: dict[str, Any] | None = None
    injury_risk: dict[str, Any] | None = None


# --- Exercise & Workout ---
class ExerciseItem(BaseModel):
    id: str
    name: str
    category: str
    primary_muscles: list[str]
    secondary_muscles: list[str] = []
    equipment: str
    mechanic: str | None = "compound"
    instructions: list[str] = []
    gif_url: str | None = None
    axial_loading_rating: int = 1


class PrescribedExercise(BaseModel):
    exercise_id: str
    name: str
    target_muscle: str
    sets: int
    target_reps: str
    target_rpe: float
    rest_seconds: int
    gif_url: str | None = None
    notes: str | None = None


class WarmupCooldownItem(BaseModel):
    name: str
    duration_sec: int | None = None
    reps: str | None = None
    sets: int | None = None


class WorkoutGenerateRequest(BaseModel):
    user_id: str
    target_date: str
    target_duration_minutes: int = 45
    override_focus_muscle: str | None = None


class WorkoutGenerateResponse(BaseModel):
    workout_id: str
    title: str
    readiness_state: ReadinessState
    adaptation_rationale: str
    target_duration_minutes: int
    warmup: list[WarmupCooldownItem]
    exercises: list[PrescribedExercise]
    cooldown: list[WarmupCooldownItem]
    ml_insights: dict[str, Any] | None = None
    agent_memory_insights: dict[str, Any] | None = None


# --- Workout Logging & Feedback ---
class CompletedSet(BaseModel):
    set_number: int
    weight_kg: float
    reps_completed: int
    rpe: float


class CompletedExerciseLog(BaseModel):
    exercise_id: str
    name: str
    sets: list[CompletedSet]


class WorkoutCompleteRequest(BaseModel):
    user_id: str
    actual_duration_minutes: int
    session_rpe: int = Field(ge=1, le=10)
    logged_exercises: list[CompletedExerciseLog]
    user_feedback_notes: str | None = None
    # When the session ended on the device; an offline completion syncs later than it happened.
    completed_at: datetime | None = None


class WorkoutCompleteResponse(BaseModel):
    log_id: str
    session_load: float
    # None until four weeks of sessions give a chronic load.
    acute_load_7d: float | None = None
    chronic_load_28d: float | None = None
    acwr: float | None = None
    acwr_status: ACWRStatus | None = None
    deload_recommended: bool
    message: str
    nlp_sentiment: dict[str, Any] | None = None
    injury_risk: dict[str, Any] | None = None


# --- Semantic Search ---
class SemanticSearchRequest(BaseModel):
    query: str
    top_k: int = 5
    filter_equipment: list[str] | None = None
    filter_muscles: list[str] | None = None
    exclude_muscles: list[str] | None = None


class ExerciseSubstitutionRequest(BaseModel):
    exercise_id: str
    top_k: int = 3
    exclude_muscles: list[str] | None = None


# --- NLP ---
class NLPFeedbackRequest(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    exercise_id: str | None = None


class GoalParsingRequest(BaseModel):
    text: str = Field(min_length=1, max_length=2000)


class SentimentRequest(BaseModel):
    text: str = Field(min_length=1, max_length=2000)


# --- Pagination ---
class PaginatedResponse[T](BaseModel):
    items: list[T]
    total: int
    page: int
    page_size: int
    pages: int


# --- Errors ---
class ErrorResponse(BaseModel):
    detail: str
    error_code: str | None = None
    suggestion: str | None = None


# --- Agent ---
class AgentInsightsResponse(BaseModel):
    personalization: dict[str, Any]
    strategy_shift: dict[str, Any]
    weekly_summary: str | None = None
