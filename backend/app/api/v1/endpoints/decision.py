"""Today's training decision — the single answer the home screen shows."""

from datetime import date

from fastapi import APIRouter, Path, Query

from app.core import decision_cache
from app.core.decision_log import decision_log
from app.core.storage import storage
from app.core.workout_metrics import HISTORY_ENTRIES, acwr_ratio
from app.services.daily_decision import DailyDecision, DecisionSignals, decide, signals_from_logs

router = APIRouter()


async def decision_for(user_id: str, recovery_log: dict) -> DailyDecision:
    """The decision for a stored check-in; the workout generator reads the same one."""
    workload = await storage.get_workload_history(user_id, HISTORY_ENTRIES)
    try:
        workout_logs = await storage.get_workout_logs(user_id, 7)
    except Exception:
        workout_logs = []
    return decide(signals_from_logs(recovery_log, None, acwr_ratio(workload), workout_logs))


async def _latest(getter, *args) -> dict:
    try:
        items = await getter(*args)
    except Exception:
        return {}
    return items[-1] if items else {}


@router.get("/today")
async def decision_today(
    user_id: str = Query("default"),
    day: str | None = Query(
        None, pattern=r"^\d{4}-\d{2}-\d{2}$", description="The phone's local date; defaults to the server's"
    ),
):
    """
    One decision, the reasons behind it, and how confident it is.

    Everything here is computed from stored signals; no field is invented when
    the data is missing, because a fabricated reading is indistinguishable
    from a real one once it reaches the screen.
    """
    recovery_log = await _latest(storage.get_recovery_logs, user_id, 1)
    # Yesterday's check-in says nothing about today; without today's there is no decision to make.
    if str(recovery_log.get("log_date", ""))[:10] != (day or date.today().isoformat()):
        return {
            "user_id": user_id,
            "decision": None,
            "headline": "Check in to see today's plan",
            "reasons": ["No check-in yet today."],
            "cautions": [],
            "confidence": None,
            "intensity_ceiling_pct": None,
            "safety_override": None,
        }
    local_day = day or date.today().isoformat()
    cached = decision_cache.get(user_id, local_day, recovery_log)
    if cached is not None:
        return cached
    payload = (await decision_for(user_id, recovery_log)).to_dict()
    payload["user_id"] = user_id
    decision_cache.put(user_id, local_day, recovery_log, payload)
    # The inputs are stored with the answer, so this day is explainable later
    # even after the check-in or the rule thresholds have moved.
    decision_log.record(
        user_id,
        local_day,
        payload,
        {
            "recovery_log": recovery_log,
            "signals": payload.get("signals_used", {}),
        },
    )
    return payload


@router.get("/{day}")
async def decision_on_day(user_id: str = Query("default"), day: str = Path(..., pattern=r"^\d{4}-\d{2}-\d{2}$")):
    """Re-explain a day the user already saw, from the inputs stored that day."""
    stored = decision_log.get(user_id, day)
    if stored is None:
        return {
            "user_id": user_id,
            "day": day,
            "stored": False,
            "decision": None,
            "note": "No decision was recorded for that day.",
        }
    return {"user_id": user_id, "day": day, "stored": True, "inputs": stored["inputs"], "decision": stored["decision"]}


@router.post("/simulate")
async def decision_simulate(signals: dict):
    """Run the rules against supplied signals. Used for testing and tuning."""
    allowed = {f for f in DecisionSignals.__dataclass_fields__}
    return decide(DecisionSignals(**{k: v for k, v in signals.items() if k in allowed})).to_dict()
