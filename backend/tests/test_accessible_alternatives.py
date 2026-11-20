"""Accessible alternatives must resolve against the catalog the app actually has (plan m4.1.3).

The table is keyed by canonical slugs ("barbell_squat"), while the exercise
catalog uses its own ids and display names. A swap that only resolves on exact id
equality looks fine in a unit test and returns nothing on a phone.
"""

from __future__ import annotations

from app.services.adaptive_workouts import Exercise, get_accessible_alternatives


def _catalog() -> list[Exercise]:
    def ex(ex_id: str, name: str, access: list[str]) -> Exercise:
        return Exercise(
            id=ex_id, name=name, muscle_group="legs", difficulty=4, equipment=["barbell"], accessibility=access
        )

    return [
        ex("ex_001", "Barbell Back Squat", ["standing"]),
        ex("ex_002", "Leg Press", ["seated"]),
        ex("ex_003", "Chair Squat", ["seated"]),
        ex("ex_004", "Bodyweight Squat", ["standing", "low_impact"]),
        ex("ex_005", "Seated Arm Cycling", ["seated", "wheelchair"]),
        ex("ex_006", "Resistance Band Exercise", ["seated", "wheelchair"]),
    ]


def test_a_slug_resolves_through_the_display_name():
    result = get_accessible_alternatives("ex_001", [], _catalog())
    names = [a["name"] for a in result["alternatives"]]
    assert result["matched_table_entry"] == "barbell_squat"
    assert names, "a squat with a table entry must return at least one alternative"
    assert "Chair Squat" in names


def test_every_alternative_says_why_it_is_offered():
    result = get_accessible_alternatives("ex_001", ["knee"], _catalog())
    for alt in result["alternatives"]:
        assert alt["reason"], alt
        assert alt["table_entry"], alt


def test_the_original_exercise_is_never_its_own_alternative():
    result = get_accessible_alternatives("ex_001", [], _catalog())
    assert "ex_001" not in [a["id"] for a in result["alternatives"]]


def test_wheelchair_limitation_offers_seated_options_even_without_a_table_entry():
    result = get_accessible_alternatives("ex_001", ["wheelchair"], _catalog())
    access = {tag for a in result["alternatives"] for tag in a["accessibility"]}
    assert "seated" in access


def test_an_untabled_exercise_returns_an_empty_list_not_an_error():
    weird = Exercise(
        id="ex_999",
        name="Interpretive Dance",
        muscle_group="full",
        difficulty=2,
        equipment=[],
        accessibility=["standing"],
    )
    result = get_accessible_alternatives("ex_999", [], [weird])
    assert result["alternatives"] == []
    assert result["matched_table_entry"] is None
