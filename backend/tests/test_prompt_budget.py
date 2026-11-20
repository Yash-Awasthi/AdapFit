"""The coaching prompt stays inside the documented token range (plan m3.3.4)."""

from app.services.ai.rag_knowledge import rag_retriever
from app.services.coach_prompts import coach_prompts

MIN_TOKENS, MAX_TOKENS = 1_000 // 4, 2_500 // 4  # characters are the cheap proxy the app uses


def test_the_system_prompt_stays_in_range():
    prompt = coach_prompts.get_system_prompt({"recovery_score": 70, "sleep_hours": 7, "acwr": 1.1})
    approx = len(prompt) // 4
    assert MIN_TOKENS <= approx <= MAX_TOKENS, f"{approx} tokens"


def test_the_knowledge_window_is_capped():
    assert rag_retriever.build_context_string("sleep", max_tokens=600)
    assert len(rag_retriever.build_context_string("sleep", max_tokens=600)) <= 600 * 4 + 200


def test_the_safety_rules_are_in_every_prompt():
    prompt = coach_prompts.get_system_prompt({})
    assert "never diagnose" in prompt.lower() or "not a clinician" in prompt.lower()
