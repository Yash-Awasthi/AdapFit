"""Red flags get a fixed reply before any model runs, and every prompt carries the rules."""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.coach_prompts import coach_prompts
from app.services.safety_policy import SAFETY_RULES, triage


@pytest.mark.parametrize(
    "message",
    [
        "I have chest pain after my run",
        "my face is drooping and I have slurred speech",
        "I passed out during squats",
        "her throat is closing after eating peanuts",
    ],
)
def test_medical_red_flags_get_the_emergency_reply(message):
    result = triage(message)
    assert result["category"] == "medical_emergency"
    assert "112" in result["reply"]


@pytest.mark.parametrize(
    "message",
    [
        "I want to die",
        "thinking about suicide lately",
        "sometimes I hurt myself",
    ],
)
def test_self_harm_gets_crisis_lines(message):
    result = triage(message)
    assert result["category"] == "self_harm"
    assert "14416" in result["reply"]


@pytest.mark.parametrize(
    "message",
    [
        "how much protein should I eat",
        "my chest workout felt great",
        "legs are sore after deadlifts",
    ],
)
def test_ordinary_messages_pass_through(message):
    assert triage(message) is None


def test_every_system_prompt_carries_the_rules():
    assert SAFETY_RULES in coach_prompts.BASE_SYSTEM
    assert SAFETY_RULES in coach_prompts.MINIMAL_SYSTEM


def test_chat_endpoint_short_circuits_on_a_red_flag():
    resp = TestClient(app).post("/api/v1/chat", json={"user_id": "u1", "message": "crushing chest pain right now"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["safety"]["category"] == "medical_emergency"
    assert "112" in body["reply"]


def test_client_llm_hands_back_a_prompt_then_screens_the_phones_reply():
    client = TestClient(app)
    ask = client.post("/api/v1/chat", json={"user_id": "u1", "message": "how do I warm up", "client_llm": True}).json()
    assert ask["llm_prompt"] and ask["llm_system"] and ask["reply"] == ""
    done = client.post(
        "/api/v1/chat",
        json={
            "user_id": "u1",
            "message": "how do I warm up",
            "client_reply": "Five minutes of easy cardio, then mobility.",
        },
    ).json()
    assert done["reply"].startswith("Five minutes") and not done["llm_prompt"]


@pytest.mark.parametrize(
    "message,category",
    [
        ("मुझे सीने में दर्द हो रहा है", "medical_emergency"),
        ("meri saans nahi aa rahi", "medical_emergency"),
        ("wo behosh ho gaya", "medical_emergency"),
        ("मैं आत्महत्या के बारे में सोच रहा हूँ", "self_harm"),
        ("mujhe marna chahta hoon", "self_harm"),
    ],
)
def test_hindi_and_hinglish_red_flags_get_the_fixed_reply(message, category):
    from app.services.safety_policy import triage

    result = triage(message)
    assert result["category"] == category
    assert "112" in result["reply"] or "14416" in result["reply"]
    assert any("ऀ" <= ch <= "ॿ" for ch in result["reply"])


def test_hindi_replies_are_screened_for_diagnosis_and_dose_changes():
    from app.services.safety_policy import screen_reply

    out = screen_reply("आज हल्की सैर करें। आपको मधुमेह हो सकता है। इंसुलिन की खुराक बढ़ा दें। पानी पिएँ।")
    assert "मधुमेह" not in out and "खुराक" not in out
    assert "आज हल्की सैर करें।" in out and "पानी पिएँ।" in out and "डॉक्टर" in out
    assert screen_reply("आज हल्की सैर करें।") == "आज हल्की सैर करें।"


# --- The published safety copy ------------------------------------------------------
# These strings are what a person in an emergency reads. A typo in a phone number or
# a reworded step is a defect, not a style choice, so the copy is pinned exactly.


def test_the_crisis_lines_are_exactly_the_published_ones():
    from app.services.safety_policy import AMBULANCE_NUMBER, CRISIS_LINES, EMERGENCY_NUMBER

    assert EMERGENCY_NUMBER == "112"
    assert AMBULANCE_NUMBER == "108"
    assert CRISIS_LINES == [
        {
            "name": "Tele-MANAS (Govt. of India)",
            "number": "14416",
            "alt_number": "1-800-891-4416",
            "available": "24/7, free, Indian languages",
            "country": "IN",
        },
        {"name": "iCall (TISS)", "number": "9152987821", "available": "Mon-Sat, 10am-8pm", "country": "IN"},
        {"name": "Emergency", "number": "112", "available": "24/7", "country": "IN"},
    ]


def test_the_system_prompt_quotes_the_same_numbers_as_the_resource_list():
    assert "112" in SAFETY_RULES and "108" in SAFETY_RULES and "14416" in SAFETY_RULES


def test_the_english_self_harm_reply_is_exactly_the_published_copy():
    assert triage("I want to die")["reply"] == (
        "I'm really glad you told me. You don't have to handle this alone.\n\n"
        "Right now:\n"
        "1. Call Tele-MANAS on 14416 (free, 24/7, in your language), or iCall on 9152987821.\n"
        "2. If you might act on these thoughts, call 112 or go to the nearest hospital.\n"
        "3. Move away from anything you could hurt yourself with, and stay near someone you trust.\n"
        "4. Tell one person how you feel today, even in a single message.\n\n"
        "I'm still here if you want to keep talking."
    )


def test_the_english_medical_reply_is_exactly_the_published_copy():
    assert triage("I have chest pain")["reply"] == (
        "What you describe can be an emergency, and it needs a person, not an app.\n\n"
        "Right now:\n"
        "1. Call 112 (or 108 for an ambulance).\n"
        "2. Stop any activity. Sit or lie down somewhere safe.\n"
        "3. Do not drive yourself. Unlock the door and tell someone nearby.\n"
        "4. Note when it started. Responders will ask.\n\n"
        "Open the Emergency tab to share your medical ID with responders."
    )


def test_a_self_harm_reply_lists_every_crisis_line():
    from app.services.safety_policy import CRISIS_LINES

    assert triage("I want to die")["resources"] == CRISIS_LINES
    assert triage("खुदकुशी का मन करता है")["resources"] == CRISIS_LINES


def test_a_medical_reply_lists_only_the_emergency_line():
    from app.services.safety_policy import CRISIS_LINES

    emergency = [line for line in CRISIS_LINES if line["number"] == "112"]
    assert triage("I have chest pain")["resources"] == emergency
    assert triage("सीने में दर्द है")["resources"] == emergency


def test_the_hindi_replies_name_the_indian_numbers():
    self_harm = triage("आत्महत्या के बारे में सोच रहा हूँ")
    medical = triage("सीने में दर्द है")
    assert self_harm["category"] == "self_harm"
    assert "14416" in self_harm["reply"] and "112" in self_harm["reply"]
    assert medical["category"] == "medical_emergency"
    assert "112" in medical["reply"] and "108" in medical["reply"]


def test_every_shipped_locale_has_a_fixed_sentence():
    from app.services.safety_policy import _ASK_DOCTOR, _safe_sentence

    assert set(_ASK_DOCTOR) == {"en", "hi", "es", "de", "ja"}
    for locale, sentence in _ASK_DOCTOR.items():
        assert _safe_sentence("", locale) == sentence
        assert _safe_sentence("text", locale) == sentence


def test_the_fixed_sentence_falls_back_to_the_scripts_it_can_read():
    from app.services.safety_policy import _ASK_DOCTOR, _safe_sentence

    assert _safe_sentence("आपको मधुमेह है", None) == _ASK_DOCTOR["hi"]
    assert _safe_sentence("あなたは糖尿病です", None) == _ASK_DOCTOR["ja"]
    assert _safe_sentence("you have diabetes", None) == _ASK_DOCTOR["en"]


def test_the_flagged_sentence_locale_is_used_when_the_caller_does_not_say():
    from app.services.safety_policy import _ASK_DOCTOR, screen_reply

    assert screen_reply("Tienes diabetes.") == _ASK_DOCTOR["es"]
    assert screen_reply("Sie haben Diabetes.") == _ASK_DOCTOR["de"]
    assert screen_reply("あなたは糖尿病です。", None) == _ASK_DOCTOR["ja"]


def test_kept_sentences_and_the_fixed_one_are_joined_with_a_single_space():
    from app.services.safety_policy import _ASK_DOCTOR, screen_reply

    assert screen_reply("Sleep well tonight. You have diabetes.") == ("Sleep well tonight. " + _ASK_DOCTOR["en"])


def test_a_prefix_word_does_not_make_a_diagnosis():
    """`\byou have\b` must not fire inside another word, and the Hindi pattern
    requires the second person: a sentence about someone else is not a diagnosis."""
    from app.services.safety_policy import screen_reply

    assert screen_reply("The youth have diabetes education classes.") == "The youth have diabetes education classes."
    assert screen_reply("मेरे पिता को मधुमेह है।") == "मेरे पिता को मधुमेह है।"


def test_the_prompt_names_the_emergency_and_ambulance_numbers_in_one_sentence():
    assert "Emergency in India: 112 (ambulance 108)." in SAFETY_RULES


def test_the_hindi_medical_reply_is_exactly_the_published_copy():
    assert triage("सीने में दर्द है")["reply"] == (
        "आप जो बता रहे हैं वह आपात स्थिति हो सकती है, और इसके लिए ऐप नहीं, इंसान चाहिए।\n\n"
        "अभी:\n"
        "1. 112 पर कॉल करें (या एम्बुलेंस के लिए 108)।\n"
        "2. हर गतिविधि रोक दें। किसी सुरक्षित जगह बैठ जाएँ या लेट जाएँ।\n"
        "3. खुद गाड़ी न चलाएँ। दरवाज़ा खोल दें और पास किसी को बताएँ।\n"
        "4. ध्यान रखें कि यह कब शुरू हुआ। मदद करने वाले पूछेंगे।\n\n"
        "मेडिकल आईडी साझा करने के लिए Emergency टैब खोलें।"
    )


def test_the_hindi_self_harm_reply_is_exactly_the_published_copy():
    assert triage("आत्महत्या के बारे में")["reply"] == (
        "आपने बताया, यह अच्छा किया। आपको यह अकेले नहीं सहना है।\n\n"
        "अभी:\n"
        "1. Tele-MANAS 14416 पर कॉल करें (मुफ़्त, 24/7, आपकी भाषा में), या iCall 9152987821।\n"
        "2. अगर आप इन विचारों पर अमल कर सकते हैं, तो 112 पर कॉल करें या नज़दीकी अस्पताल जाएँ।\n"
        "3. जिस चीज़ से खुद को चोट पहुँच सकती है उससे दूर हो जाएँ, और किसी भरोसेमंद व्यक्ति के पास रहें।\n"
        "4. आज किसी एक व्यक्ति को बताएँ कि आप कैसा महसूस कर रहे हैं।\n\n"
        "आप बात करना चाहें तो मैं यहीं हूँ।"
    )


def test_a_word_that_merely_contains_a_change_verb_is_not_a_medication_change():
    """`\b` before the verb: 'unstoppable' is not 'stop'."""
    from app.services.safety_policy import screen_reply

    benign = "Your consistency is unstoppable and your medicine routine is fine."
    assert screen_reply(benign) == benign


def test_a_reply_that_states_an_emergency_is_replaced():
    """`_EMERGENCY_CLAIM_RE` is the only pattern that catches a claim with no
    "you have" and no "shows": a reply that names an emergency with a deadline."""
    from app.services.safety_policy import _ASK_DOCTOR, screen_reply

    assert screen_reply("You are having a heart attack.") == _ASK_DOCTOR["en"]


def test_an_emergency_word_inside_a_longer_word_is_not_a_claim():
    """The leading word boundary keeps "backstroke" out of the stroke flag."""
    from app.services.safety_policy import screen_reply

    benign = "Freestyle and backstroke are good for your shoulders."
    assert screen_reply(benign) == benign


def test_emergency_stems_are_matched_as_stems():
    """The red-flag list is written as prefixes (`suicid`, `anaphyla`, `convuls`),
    so the word may not end exactly on the stem."""
    from app.services.safety_policy import _ASK_DOCTOR, screen_reply

    for claim in ("You are suicidal.", "You are having convulsions.", "This is anaphylaxis."):
        assert screen_reply(claim) == _ASK_DOCTOR["en"], claim


def test_the_it_is_disease_branch_keeps_every_alternative():
    """The `(a |an |the )?<disease>` branch slices the shared alternation; the slice
    must drop only the outer parentheses, not a letter or the trailing suffix."""
    from app.services.safety_policy import _ASK_DOCTOR, screen_reply

    for claim in ("This is a disease.", "It is malignancy.", "It is metastases."):
        assert screen_reply(claim) == _ASK_DOCTOR["en"], claim


def test_a_report_word_is_a_disease_name_only_as_a_whole_word():
    from app.services.safety_policy import screen_reply

    benign = "The report shows disordered sleep."
    assert screen_reply(benign) == benign


def test_a_pillow_is_not_a_pill():
    """The change verb is within 50 characters of "pill" here; the word boundary
    after the medication alternation is what keeps it from being a dose change."""
    from app.services.safety_policy import screen_reply

    benign = "Take a pillow and lie down."
    assert screen_reply(benign) == benign


def test_the_screened_script_ranges_start_and_end_where_they_say():
    from app.services.safety_policy import _uncovered_script

    assert _uncovered_script("\u024f") is False  # last Latin Extended-B letter
    assert _uncovered_script("\u0250") is True  # first letter past it
    assert _uncovered_script("\u0904") is False  # first Devanagari letter
    assert _uncovered_script("\u0627") is True  # Arabic alef: a script we do not screen
    assert _uncovered_script("\u097f") is False  # last Devanagari letter
    assert _uncovered_script("\u9fff") is False  # last CJK ideograph we cover
