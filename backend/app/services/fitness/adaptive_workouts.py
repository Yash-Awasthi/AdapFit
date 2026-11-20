"""
Adaptive Workout Engine

Difficulty adjustment based on user performance history,
accessibility-aware exercise alternatives (seated, low-impact, wheelchair),
and progression that respects physical limitations.
"""

import statistics
from dataclasses import dataclass, field


@dataclass
class Exercise:
    id: str
    name: str
    muscle_group: str
    difficulty: int  # 1-10
    equipment: list[str]
    accessibility: list[str]  # "standing", "seated", "wheelchair", "low_impact", "no_equipment"
    alternatives: list[str] = field(default_factory=list)  # IDs of accessible alternatives


@dataclass
class WorkoutPerformance:
    exercise_id: str
    sets_completed: int
    reps_completed: list[int]
    weight_kg: float | None = None
    rpe: int | None = None  # Rate of Perceived Exertion (1-10)
    completed: bool = True


@dataclass
class UserFitnessProfile:
    fitness_level: str  # "beginner", "intermediate", "advanced"
    limitations: list[str]  # "lower_back", "knee", "shoulder", "wheelchair", "pregnancy"
    max_heart_rate: int = 190
    preferred_intensity: str = "moderate"  # "light", "moderate", "vigorous"


# Accessibility alternatives mapping
ACCESSIBILITY_ALTERNATIVES = {
    # Standing exercises → seated alternatives
    "barbell_squat": ["seated_leg_press", "chair_squats", "leg_extension"],
    "deadlift": ["seated_row", "chest_supported_row", "lat_pulldown"],
    "overhead_press": ["seated_dumbbell_press", "machine_chest_press", "resistance_band_press"],
    "lunges": ["seated_leg_curl", "glute_bridge", "seated_hip_abduction"],
    "running": ["seated_arm_cycling", "wheelchair_rolling", "swimming"],
    # High-impact → low-impact alternatives
    "burpees": ["step_ups", "march_in_place", "seated_arm_raises"],
    "jump_squats": ["bodyweight_squats", "wall_sits", "glute_bridges"],
    "box_jumps": ["step_ups", "calf_raises", "seated_knee_extensions"],
    "jumping_lunges": ["walking_lunges", "split_squats", "leg_press"],
    # Equipment-dependent → no-equipment alternatives
    "barbell_bench_press": ["push_ups", "diamond_push_ups", "resistance_band_chest_press"],
    "cable_rows": ["resistance_band_rows", "inverted_rows", "doorframe_rows"],
    "leg_press_machine": ["bodyweight_squats", "wall_sits", "step_ups"],
}

# Limitation-based exercise exclusions
LIMITATION_EXCLUSIONS = {
    "lower_back": ["deadlift", "barbell_squat", "good_morning", "bent_over_row"],
    "knee": ["lunges", "jump_squats", "box_jumps", "deep_squats"],
    "shoulder": ["overhead_press", "behind_neck_press", "upright_row"],
    "pregnancy": ["burpees", "jump_squats", "deadlift", "heavy_compound"],
    "wheelchair": ["running", "jumping_lunges", "barbell_squat", "lunges"],
}


def _tokens(text: str) -> set:
    """Significant word stems of a name or id, so 'Barbell Back Squat' and 'barbell_squat' meet."""
    words = "".join(c.lower() if c.isalnum() else " " for c in text).split()
    return {w[:-1] if w.endswith("s") and len(w) > 3 else w for w in words}


def _matches_key(key: str, *texts: str) -> bool:
    """True when every stem of an exclusion/alternative key appears in one of the exercise's texts.

    The exclusion tables use canonical ids ('barbell_squat'); a client sends its own ids and names
    ('ex_004', 'Barbell Back Squat'). Matching on stems keeps limitation filtering working either way.
    """
    key_tokens = _tokens(key)
    return bool(key_tokens) and any(key_tokens <= _tokens(t) for t in texts if t)


def select_adaptive_workout(
    exercises: list[Exercise],
    profile: UserFitnessProfile,
    performance_history: list[WorkoutPerformance],
    target_exercises: int = 8,
) -> dict:
    """
    Select exercises adapted to user's fitness level, limitations, and history.

    Algorithm:
    1. Filter out exercises that conflict with limitations
    2. Score remaining exercises based on fitness level + history
    3. Select top exercises ensuring muscle group variety
    4. Assign difficulty based on recent performance
    """
    # Step 1: Filter by limitations. Match on stems of the exercise id and name, so a client's
    # own ids ('ex_004') are excluded as reliably as the canonical ones ('barbell_squat').
    excluded_keys = set()
    for limitation in profile.limitations:
        excluded_keys.update(LIMITATION_EXCLUSIONS.get(limitation, []))

    available = [e for e in exercises if not any(_matches_key(k, e.id, e.name) for k in excluded_keys)]

    # Step 2: Score by fitness level match
    level_map = {"beginner": 4, "intermediate": 6, "advanced": 8}
    target_difficulty = level_map.get(profile.fitness_level, 5)

    # Adjust based on recent performance
    recent_rpes = [p.rpe for p in performance_history[-10:] if p.rpe is not None]
    if recent_rpes:
        avg_rpe = statistics.mean(recent_rpes)
        if avg_rpe > 8:
            target_difficulty = max(1, target_difficulty - 1)
        elif avg_rpe < 4:
            target_difficulty = min(10, target_difficulty + 1)

    scored = []
    for e in available:
        diff_score = max(0, 10 - abs(e.difficulty - target_difficulty) * 2)
        acc_score = len(e.accessibility) * 2
        scored.append((e, diff_score + acc_score))

    scored.sort(key=lambda x: x[1], reverse=True)

    # Step 3: one exercise per muscle group first, then fill from the best of the rest.
    selected = []
    used_muscles = set()
    for exercise, _ in scored:
        if len(selected) < target_exercises and exercise.muscle_group not in used_muscles:
            selected.append(exercise)
            used_muscles.add(exercise.muscle_group)
    for exercise, _ in scored:
        if len(selected) >= target_exercises:
            break
        if exercise not in selected:
            selected.append(exercise)

    return {
        "exercises": [
            {
                "id": e.id,
                "name": e.name,
                "muscle_group": e.muscle_group,
                "difficulty": e.difficulty,
                "accessibility": e.accessibility,
            }
            for e in selected
        ],
        "target_difficulty": target_difficulty,
        "limitations_accommodated": profile.limitations,
        "exercise_count": len(selected),
    }


def _resolve_alternative(slug: str, all_exercises: list[Exercise]) -> tuple[Exercise, str] | None:
    """Find the catalog exercise a table slug refers to.

    The tables use canonical slugs ("barbell_squat") while a client sends its own
    ids ("ex_004") and names ("Barbell Back Squat"), so id equality is not enough:
    fall back to the same stem match the exclusion tables use.
    """
    for exercise in all_exercises:
        if exercise.id == slug:
            return exercise, slug
    for exercise in all_exercises:
        if _matches_key(slug, exercise.name, exercise.id):
            return exercise, slug
    return None


def get_accessible_alternatives(
    exercise_id: str,
    limitations: list[str],
    all_exercises: list[Exercise],
) -> dict:
    """Get accessible alternatives for an exercise based on user limitations.

    Every returned alternative names the table entry it came from, so the app can
    say why it is offered rather than presenting a swap with no reason.
    """
    exercise_map = {e.id: e for e in all_exercises}
    this = exercise_map.get(exercise_id)
    texts = [exercise_id] + ([this.name] if this else [])

    # (slug, reason) pairs, in table order.
    candidates: list[tuple[str, str]] = []
    matched_key = None
    for key, alts in ACCESSIBILITY_ALTERNATIVES.items():
        if key == exercise_id or _matches_key(key, *texts):
            matched_key = key
            candidates.extend((alt, f"substitute for {key}") for alt in alts)
            break

    for limitation in limitations:
        for excluded_id in LIMITATION_EXCLUSIONS.get(limitation, []):
            if _matches_key(excluded_id, *texts):
                if limitation == "wheelchair":
                    candidates.extend(
                        [
                            ("seated_arm_cycling", "avoids standing load"),
                            ("resistance_band_exercises", "avoids standing load"),
                        ]
                    )
                elif limitation == "knee":
                    candidates.extend(
                        [
                            ("upper_body_circuit", "avoids knee loading"),
                            ("seated_core", "avoids knee loading"),
                        ]
                    )

    resolved: list[dict] = []
    seen: set[str] = set()
    for slug, reason in candidates:
        found = _resolve_alternative(slug, all_exercises)
        if found is None:
            continue
        exercise, source = found
        if exercise.id in seen or exercise.id == exercise_id:
            continue
        seen.add(exercise.id)
        resolved.append(
            {
                "id": exercise.id,
                "name": exercise.name,
                "accessibility": exercise.accessibility,
                "reason": reason,
                "table_entry": source,
            }
        )

    return {
        "original_exercise": exercise_id,
        "original_name": this.name if this else exercise_id,
        "matched_table_entry": matched_key,
        "alternatives": resolved,
        "limitation": limitations,
    }


def score_exercise_accessibility(exercise: Exercise) -> dict:
    """Score how accessible an exercise is (0-100)."""
    score = 0

    # Accessibility features (40 pts)
    acc_features = len(exercise.accessibility)
    score += min(40, acc_features * 10)

    # No equipment needed (20 pts)
    if "no_equipment" in exercise.accessibility or not exercise.equipment:
        score += 20
    elif len(exercise.equipment) <= 2:
        score += 10

    # Has alternatives (20 pts)
    if exercise.alternatives:
        score += min(20, len(exercise.alternatives) * 7)

    # Low difficulty is more accessible (20 pts)
    if exercise.difficulty <= 3:
        score += 20
    elif exercise.difficulty <= 5:
        score += 12
    elif exercise.difficulty <= 7:
        score += 5

    return {
        "exercise_id": exercise.id,
        "accessibility_score": min(100, score),
        "grade": "A" if score >= 80 else "B" if score >= 60 else "C" if score >= 40 else "D",
        "features": exercise.accessibility,
        "equipment_required": exercise.equipment,
        "has_alternatives": bool(exercise.alternatives),
    }


def suggest_progression(
    performance_history: list[WorkoutPerformance],
    profile: UserFitnessProfile,
) -> dict:
    """
    Suggest next workout progression based on history and limitations.

    Progression rules:
    - If RPE < 6 for 3+ sessions: increase difficulty
    - If RPE > 8 for 2+ sessions: decrease difficulty or add rest
    - If all sets completed: progression opportunity
    - Respect limitations: no progression on limited areas
    """
    if not performance_history:
        return {"recommendation": "start_light", "reason": "No history — begin with baseline difficulty"}

    recent = performance_history[-10:]
    recent_rpes = [p.rpe for p in recent if p.rpe is not None]
    if not recent_rpes:
        return {"recommendation": "start_light", "reason": "No RPE data — begin with baseline"}

    completion_rate = sum(1 for p in recent if p.completed) / len(recent)
    avg_rpe = statistics.mean(recent_rpes)

    if len(recent_rpes) >= 2 and all(r > 8 for r in recent_rpes[-2:]):
        return {
            "recommendation": "decrease_difficulty",
            "reason": "RPE above 8 in your last 2 sessions — too challenging, reduce load",
            "suggested_change": "-1 difficulty or add rest day",
        }
    if len(recent_rpes) >= 3 and all(r < 6 for r in recent_rpes[-3:]) and completion_rate >= 0.9:
        change = "+1 difficulty or +2 reps"
        if profile.limitations:
            change += f", except on exercises that load your {', '.join(profile.limitations)}"
        return {
            "recommendation": "increase_difficulty",
            "reason": f"RPE under 6 in your last 3 sessions with {completion_rate:.0%} completion — ready for more",
            "suggested_change": change,
        }
    return {
        "recommendation": "maintain",
        "reason": f"RPE {avg_rpe:.1f} with {completion_rate:.0%} completion — steady progress",
        "suggested_change": "Same difficulty, focus on form",
    }
