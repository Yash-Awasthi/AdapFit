"""Peer Support Matching & Accountability Partner Service.

Based on 2025 peer support research:
- AI-powered peer matching algorithm
- Support circles with shared goals
- Anonymous sharing and daily check-ins
- Crisis escalation to professional help
- Accountability partner system
- Progress sharing and encouragement
"""

import random
import time
import uuid
from typing import Any

from app.services.safety_policy import CRISIS_LINES


class PeerSupportService:
    """Peer support matching and accountability partnerships."""

    def __init__(self):
        self.profiles: dict[str, dict] = {}
        self.matches: dict[str, list] = {}
        self.circles: dict[str, dict] = {}
        self.check_ins: dict[str, list] = {}
        # circle_id -> messages, and one row per report so moderation has a trail.
        self.messages: dict[str, list] = {}
        self.reports: dict[str, dict] = {}

    def create_profile(self, user_id: str, data: dict[str, Any]) -> dict[str, Any]:
        """Create peer support profile."""
        self.profiles[user_id] = {
            "user_id": user_id,
            "goals": data.get("goals", ["mental_health"]),
            "challenges": data.get("challenges", []),
            "communication_style": data.get("style", "supportive"),
            "availability": data.get("availability", "flexible"),
            "preferences": data.get("preferences", {}),
            "anonymous_name": data.get("anonymous_name", f"User_{random.randint(1000, 9999)}"),
            "created_at": time.time(),
        }
        return self.profiles[user_id]

    def find_peer(self, user_id: str) -> dict[str, Any]:
        """Find a compatible peer match using AI matching."""
        profile = self.profiles.get(user_id, {})
        goals = set(profile.get("goals", []))

        # Simulate AI matching — find similar goals
        candidates = []
        for uid, p in self.profiles.items():
            if uid != user_id:
                common = len(goals.intersection(set(p.get("goals", []))))
                if common > 0:
                    candidates.append(
                        {
                            "user_id": uid,
                            "anonymous_name": p.get("anonymous_name", "Anonymous"),
                            "compatibility_score": min(100, 50 + common * 15),
                            "shared_goals": list(goals.intersection(set(p.get("goals", [])))),
                        }
                    )

        candidates.sort(key=lambda x: x["compatibility_score"], reverse=True)
        best_match = candidates[0] if candidates else None

        if best_match:
            if user_id not in self.matches:
                self.matches[user_id] = []
            self.matches[user_id].append(
                {"partner": best_match["user_id"], "matched_at": time.time(), "status": "active"}
            )

        return {
            "match_found": best_match is not None,
            "match": best_match,
            "message": f"Found a match: {best_match['anonymous_name']}"
            if best_match
            else "No matches available right now — we'll notify you when someone compatible joins",
        }

    def check_in(self, user_id: str, data: dict[str, Any]) -> dict[str, Any]:
        """Daily check-in with peer."""
        if user_id not in self.check_ins:
            self.check_ins[user_id] = []

        entry = {
            "date": data.get("date", time.strftime("%Y-%m-%d")),
            "mood": data.get("mood", 5),
            "energy": data.get("energy", 5),
            "gratitude": data.get("gratitude", ""),
            "challenge_today": data.get("challenge", ""),
            "completed_goal": data.get("completed", False),
            "message_for_partner": data.get("message", ""),
            "anonymous": True,
            "timestamp": time.time(),
        }
        self.check_ins[user_id].append(entry)

        streak = len(self.check_ins.get(user_id, []))
        return {
            "check_in_logged": True,
            "streak": streak,
            "encouragement": f"Day {streak} of daily check-ins! Consistency is key."
            if streak > 1
            else "First check-in! Welcome to your support journey.",
            "partner_notified": True,
        }

    def create_circle(self, creator_id: str, data: dict[str, Any]) -> dict[str, Any]:
        """Create a support circle."""
        # A second-granular id let two circles created in the same second share
        # one messages list, so a stranger saw another circle's posts.
        circle_id = f"circle_{uuid.uuid4().hex[:12]}"
        self.circles[circle_id] = {
            "circle_id": circle_id,
            "name": data.get("name", "Support Circle"),
            "topic": data.get("topic", "general"),
            "members": [creator_id],
            "created_by": creator_id,
            "max_members": data.get("max_members", 8),
            "created_at": time.time(),
            "daily_prompt": data.get("prompt", "What's one thing you're grateful for today?"),
        }
        return self.circles[circle_id]

    def join_circle(self, user_id: str, circle_id: str) -> dict[str, Any]:
        """Join a support circle."""
        circle = self.circles.get(circle_id)
        if not circle:
            return {"error": "Circle not found"}
        if len(circle["members"]) >= circle["max_members"]:
            return {"error": "Circle is full"}
        circle["members"].append(user_id)
        return {"joined": True, "circle_name": circle["name"], "members": len(circle["members"])}

    def list_circles(self) -> list[dict[str, Any]]:
        """Public circles, without member ids: who is in a circle is not browseable."""
        return [
            {
                "circle_id": c["circle_id"],
                "name": c["name"],
                "topic": c["topic"],
                "members": len(c["members"]),
                "max_members": c["max_members"],
                "daily_prompt": c["daily_prompt"],
                "created_at": c["created_at"],
            }
            for c in self.circles.values()
        ]

    def _hidden_authors(self, viewer_id: str | None) -> set[str]:
        """People this viewer blocked or muted in Community: one list, so it holds in messages too."""
        if not viewer_id:
            return set()
        try:
            from app.api.v1.endpoints.community import community_blocks, community_mutes
        except Exception:  # pragma: no cover - the community module is optional at import time
            return set()
        return set(community_blocks.get(viewer_id) or []) | set(community_mutes.get(viewer_id) or [])

    def send_message(self, user_id: str, circle_id: str, text: str, anonymous: bool = True) -> dict[str, Any]:
        """Post a message to a circle. Empty or over-long text is refused, not truncated."""
        circle = self.circles.get(circle_id)
        if circle is None:
            return {"error": "Circle not found"}
        if user_id not in circle["members"]:
            return {"error": "Join the circle before posting"}
        body = (text or "").strip()
        if not body:
            return {"error": "Message is empty"}
        if len(body) > 1000:
            return {"error": "Message is longer than 1000 characters"}
        profile = self.profiles.get(user_id, {})
        message = {
            "id": f"msg_{uuid.uuid4().hex[:12]}",
            "circle_id": circle_id,
            "from": "anonymous" if anonymous else user_id,
            # Kept for block filtering; removed before the message reaches a client.
            "author_id": user_id,
            "name": profile.get("anonymous_name", "Anonymous") if anonymous else "You",
            "text": body,
            "created_at": time.time(),
        }
        self.messages.setdefault(circle_id, []).append(message)
        return {k: v for k, v in message.items() if k != "author_id"}

    def get_messages(self, circle_id: str, limit: int = 50, viewer_id: str | None = None) -> list[dict[str, Any]]:
        """Circle posts a viewer may see, newest last. A blocked author disappears here too."""
        hidden = self._hidden_authors(viewer_id)
        visible = [m for m in self.messages.get(circle_id, []) if m.get("author_id") not in hidden]
        return [{k: v for k, v in message.items() if k != "author_id"} for message in visible[-limit:]]

    def report_member(
        self, reporter_id: str, reported_id: str, reason: str, circle_id: str | None = None
    ) -> dict[str, Any]:
        """Record a report. Idempotent per (reporter, reported, circle): a second tap does not double-count."""
        if reporter_id == reported_id:
            return {"error": "You cannot report yourself"}
        reason_text = (reason or "").strip()
        if not reason_text:
            return {"error": "A reason is required"}
        for existing in self.reports.values():
            if (
                existing["reporter_id"] == reporter_id
                and existing["reported_id"] == reported_id
                and existing.get("circle_id") == circle_id
            ):
                return {"reported": True, "duplicate": True, "report_id": existing["id"]}
        report = {
            "id": f"report_{uuid.uuid4().hex[:12]}",
            "reporter_id": reporter_id,
            "reported_id": reported_id,
            "circle_id": circle_id,
            "reason": reason_text[:500],
            "status": "open",
            "created_at": time.time(),
        }
        self.reports[report["id"]] = report
        return {"reported": True, "duplicate": False, "report_id": report["id"]}

    def escalate_crisis(self, user_id: str, data: dict[str, Any]) -> dict[str, Any]:
        """Escalate to professional help when crisis detected."""
        return {
            "escalated": True,
            "resources": [
                *CRISIS_LINES,
            ],
            "message": "You're not alone. Professional help is available 24/7. Please reach out.",
        }

    def get_partner_messages(self, user_id: str) -> list[dict]:
        """Get recent messages from support partner."""
        partner_checks = []
        for partner_id, checks in self.check_ins.items():
            if partner_id != user_id:
                for check in checks[-3:]:
                    partner_checks.append(
                        {
                            "from": partner_id,
                            "date": check["date"],
                            "mood": check["mood"],
                            "message": check.get("message_for_partner", ""),
                            "gratitude": check.get("gratitude", ""),
                        }
                    )
        return partner_checks


from app.core.durable import shared  # noqa: E402

peer_support_service = shared(
    "app.services.peer_support.peer_support_service",
    PeerSupportService(),
    state=("profiles", "matches", "circles", "check_ins", "messages", "reports"),
)
