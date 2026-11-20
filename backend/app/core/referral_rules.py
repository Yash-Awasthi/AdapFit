"""When a feature needs a professional, which one and how soon (plan m5.1.3).

The same table feeds the feature copy and the docs. A row without a timeframe is
not a referral, it is a shrug, so the table refuses one — and a test walks every
feature in the API and fails when one has no row.
"""

from __future__ import annotations

from dataclasses import dataclass

# Trigger wording is deliberately about what the app measured, never about a
# suspected disease.
RULES: dict[str, dict[str, str]] = {
    "vitals": {
        "professional": "general physician",
        "timeframe": "same day",
        "trigger": "resting heart rate 7+ bpm above your baseline for 3 days, or SpO2 below 90% at rest",
    },
    "blood_pressure": {
        "professional": "general physician",
        "timeframe": "same day if 180/110 or higher, else within a week",
        "trigger": "a reading at or above the stage-2 threshold, or two raised readings a week apart",
    },
    "skin": {
        "professional": "dermatologist",
        "timeframe": "within 2 weeks",
        "trigger": "a lesion that grew, changed colour or bled, or a rash that has not settled in 4 weeks",
    },
    "imaging": {
        "professional": "the doctor who ordered the scan",
        "timeframe": "before acting on anything in the report",
        "trigger": "any report wording that you would have to guess at",
    },
    "genomics": {
        "professional": "clinical geneticist or genetic counsellor",
        "timeframe": "within 4 weeks",
        "trigger": "a variant marked pathogenic or likely pathogenic",
    },
    "cardiac": {
        "professional": "cardiologist",
        "timeframe": "same day for chest pain, else within a week",
        "trigger": "chest pain, breathlessness at rest, or a session that felt wrong",
    },
    "mental_health": {
        "professional": "psychologist or psychiatrist",
        "timeframe": "within a week",
        "trigger": "two weeks of low mood or sleep change, or any thought of self-harm (same day)",
    },
    "sleep": {
        "professional": "sleep physician",
        "timeframe": "within 4 weeks",
        "trigger": "loud snoring with witnessed pauses, or sleepiness that affects driving",
    },
    "nutrition": {
        "professional": "dietitian",
        "timeframe": "within 4 weeks",
        "trigger": "unplanned weight change of 5% in a month, or a restricted diet you cannot balance",
    },
    "fitness": {
        "professional": "physiotherapist",
        "timeframe": "within a week",
        "trigger": "pain that changes how you move, or that lasts beyond 2 weeks",
    },
}


@dataclass(frozen=True)
class Referral:
    feature: str
    professional: str
    timeframe: str
    trigger: str


def for_feature(feature: str) -> Referral | None:
    row = RULES.get(feature)
    if row is None:
        return None
    return Referral(feature=feature, **row)


def all_referrals() -> list[Referral]:
    return [for_feature(name) for name in RULES if for_feature(name) is not None]
