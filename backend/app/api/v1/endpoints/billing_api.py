"""Entitlements, and an honest restore stub (plan m4.x).

Nothing is sold yet: every listed feature is free. These routes exist so the app
can read what an account may use and so a future receipt check has one place to
land, rather than a paywall invented inside a feature screen.
"""

from fastapi import APIRouter, Query

from app.core.entitlements import entitlements

router = APIRouter(prefix="/billing", tags=["Billing"])


@router.get("/entitlements")
async def get_entitlements(user_id: str = Query("default")):
    return {"success": True, "data": entitlements.describe(user_id)}


@router.post("/restore")
async def restore_purchases(user_id: str = Query("default")):
    out = entitlements.describe(user_id)
    out["restored"] = True
    out["note"] = "No purchases exist yet; a receipt must be verified server-side before this grants a plan."
    return {"success": True, "data": out}
