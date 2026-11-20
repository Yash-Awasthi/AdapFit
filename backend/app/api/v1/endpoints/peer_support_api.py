"""Peer Support API endpoints."""

from typing import Any

from fastapi import APIRouter, Query
from pydantic import BaseModel

from app.services.peer_support import peer_support_service

router = APIRouter(prefix="/peer-support", tags=["Peer Support & Accountability"])


class ProfileRequest(BaseModel):
    user_id: str
    data: dict[str, Any]


class CheckInRequest(BaseModel):
    user_id: str
    data: dict[str, Any]


class CircleRequest(BaseModel):
    user_id: str
    data: dict[str, Any]


class MessageRequest(BaseModel):
    user_id: str
    circle_id: str
    text: str
    anonymous: bool = True


class ReportRequest(BaseModel):
    reporter_id: str
    reported_id: str
    reason: str
    circle_id: str | None = None


@router.post("/profile")
async def create_profile(req: ProfileRequest):
    return {"success": True, "data": peer_support_service.create_profile(req.user_id, req.data)}


@router.get("/find-peer/{user_id}")
async def find_peer(user_id: str):
    return {"success": True, "data": peer_support_service.find_peer(user_id)}


@router.post("/check-in")
async def check_in(req: CheckInRequest):
    return {"success": True, "data": peer_support_service.check_in(req.user_id, req.data)}


@router.post("/circle")
async def create_circle(req: CircleRequest):
    return {"success": True, "data": peer_support_service.create_circle(req.user_id, req.data)}


@router.post("/circle/{circle_id}/join")
async def join_circle(user_id: str, circle_id: str):
    return {"success": True, "data": peer_support_service.join_circle(user_id, circle_id)}


@router.post("/crisis")
async def escalate_crisis(user_id: str):
    return {"success": True, "data": peer_support_service.escalate_crisis(user_id, {})}


@router.get("/circles")
async def list_circles():
    """Circles anyone can join; member ids stay out of the response."""
    return {"success": True, "data": peer_support_service.list_circles()}


@router.get("/circles/{circle_id}/messages")
async def circle_messages(circle_id: str, limit: int = Query(50, ge=1, le=200), viewer_id: str | None = None):
    return {"success": True, "data": peer_support_service.get_messages(circle_id, min(max(limit, 1), 200), viewer_id)}


@router.post("/messages")
async def send_message(req: MessageRequest):
    from app.api.v1.endpoints.community import _refuse_if_tripped

    _refuse_if_tripped(req.user_id)
    result = peer_support_service.send_message(req.user_id, req.circle_id, req.text, req.anonymous)
    if "error" in result:
        return {"success": False, "error": result["error"]}
    return {"success": True, "data": result}


@router.post("/report")
async def report_member(req: ReportRequest):
    result = peer_support_service.report_member(req.reporter_id, req.reported_id, req.reason, req.circle_id)
    if "error" in result:
        return {"success": False, "error": result["error"]}
    return {"success": True, "data": result}


@router.get("/messages/{user_id}")
async def get_messages(user_id: str):
    return {"success": True, "data": peer_support_service.get_partner_messages(user_id)}
