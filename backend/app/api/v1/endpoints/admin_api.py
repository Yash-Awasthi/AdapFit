"""Admin API — User management, system stats, analytics overview"""

from fastapi import APIRouter, Header, HTTPException, Query

from app.core.auth import decode_token, user_manager
from app.core.storage import storage

router = APIRouter()


async def _require_admin(authorization: str | None = None) -> dict:
    """Verify admin role from Authorization header."""
    if not authorization:
        raise HTTPException(status_code=401, detail="Authentication required")
    token = authorization.replace("Bearer ", "")
    payload = decode_token(token)
    if not payload or payload.get("type") != "access":
        raise HTTPException(status_code=401, detail="Invalid token")
    user = await user_manager.get_user(payload["sub"])
    if not user or user.get("role") not in ("admin", "superadmin"):
        raise HTTPException(status_code=403, detail="Admin access required")
    return user


@router.post("/demo/{user_id}")
async def mark_demo_account(user_id: str):
    """Flag a seeded account so product metrics never count it (plan m2.6)."""
    from app.core import demo_accounts

    demo_accounts.mark(user_id)
    return {"user_id": user_id, "demo": True}


@router.get("/stats")
async def get_system_stats(authorization: str | None = Header(None)):
    """Get system-wide statistics."""
    await _require_admin(authorization)
    db_stats = await storage.get_stats()
    users = await user_manager.list_users(limit=10000)
    return {
        "total_users": len(users),
        "active_users": sum(1 for u in users if u.get("is_active")),
        "admin_users": sum(1 for u in users if u.get("role") in ("admin", "superadmin")),
        "database": db_stats,
        "api_version": "2.0.0",
    }


@router.get("/users")
async def list_users(limit: int = Query(50, ge=1, le=200), offset: int = 0, authorization: str | None = Header(None)):
    """List all users (admin only)."""
    await _require_admin(authorization)
    users = await user_manager.list_users(limit=limit)
    return {"users": users, "total": len(users)}


@router.get("/users/{user_id}")
async def get_user_detail(user_id: str, authorization: str | None = Header(None)):
    """Get user details (admin only)."""
    await _require_admin(authorization)
    user = await user_manager.get_user(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return {"user": user}


@router.post("/users/{user_id}/suspend")
async def suspend_user(user_id: str, authorization: str | None = Header(None)):
    """Suspend a user account (admin only)."""
    admin = await _require_admin(authorization)
    if admin["id"] == user_id:
        raise HTTPException(status_code=400, detail="Cannot suspend yourself")
    result = await user_manager.suspend_user(user_id)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


@router.delete("/users/{user_id}")
async def delete_user(user_id: str, authorization: str | None = Header(None)):
    """Delete a user account (admin only)."""
    admin = await _require_admin(authorization)
    if admin["id"] == user_id:
        raise HTTPException(status_code=400, detail="Cannot delete yourself")
    result = await user_manager.delete_user(user_id)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


@router.get("/analytics")
async def get_analytics(authorization: str | None = Header(None)):
    """Get health analytics overview (admin only)."""
    await _require_admin(authorization)
    db_stats = await storage.get_stats()
    users = await user_manager.list_users(limit=10000)
    return {
        "users": {
            "total": len(users),
            "active": sum(1 for u in users if u.get("is_active")),
            "new_this_week": sum(1 for u in users if u.get("created_at", 0) > __import__("time").time() - 604800),
        },
        "data": db_stats,
        "feature_usage": {
            "workouts": db_stats.get("total_workouts", 0),
            "workout_logs": db_stats.get("total_workout_logs", 0),
            "recovery_logs": db_stats.get("total_recovery_logs", 0),
        },
    }


@router.get("/health")
async def admin_health():
    """Admin health check (no auth required)."""
    db_stats = await storage.get_stats()
    return {"status": "healthy", "database": db_stats, "version": "2.0.0"}
