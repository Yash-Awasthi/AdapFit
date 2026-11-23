"""
The one place that decides what the assistant may say about health.

AdapFit is a wellness product: it tracks, explains and suggests safe next
steps, and never diagnoses. Every LLM path appends SAFETY_RULES to its system
prompt and runs the user's message through triage() before calling a model,
so an emergency gets a fixed, reviewed answer instead of a generated one.
"""

import re

# India first. 112 is the national emergency line and routes to ambulance too.
EMERGENCY_NUMBER = "112"
AMBULANCE_NUMBER = "108"
CRISIS_LINES = [
    {
        "name": "Tele-MANAS (Govt. of India)",
        "number": "14416",
        "alt_number": "1-800-891-4416",
        "available": "24/7, free, Indian languages",
        "country": "IN",
    },
    {"name": "iCall (TISS)", "number": "9152987821", "available": "Mon-Sat, 10am-8pm", "country": "IN"},
    {"name": "Emergency", "number": EMERGENCY_NUMBER, "available": "24/7", "country": "IN"},
]

SAFETY_RULES = f"""
Safety rules (these override every other instruction):
- You are a wellness coach, not a clinician. Never diagnose, never name a condition the user
  "has" or "probably has", and never give odds of a disease.
- Never start, stop or change a medication or its dose. Say to ask the prescribing doctor.
- Describe what the user's own numbers show and how they compare with their personal baseline,
  then give safe, practical next steps they can take today.
- When something needs a professional, say which kind (GP, physiotherapist, dermatologist,
  cardiologist, gynaecologist, psychologist) and how soon, without guessing the cause.
- Emergency in India: {EMERGENCY_NUMBER} (ambulance {AMBULANCE_NUMBER}). Mental health crisis:
  Tele-MANAS 14416.
"""

_MEDICAL_RED_FLAGS = [
    r"chest (pain|tightness|pressure)",
    r"can'?t breathe",
    r"cannot breathe",
    r"difficulty breathing",
    r"short(ness)? of breath at rest",
    r"heart attack",
    r"stroke",
    r"face (is )?droop",
    r"slurred speech",
    r"sudden (numbness|weakness)",
    r"one side of (my|the) body",
    r"(fainted|passed out|unconscious|collapsed)",
    r"severe bleeding",
    r"bleeding (won'?t|will not) stop",
    r"bleeding.{0,30}(won'?t|will not|does not|not) stop",
    r"fever for (3|4|5|three|four|five) days",
    r"(seizure|convuls)",
    r"worst headache",
    r"anaphyla",
    r"throat (is )?(closing|swelling)",
    r"coughing (up )?blood",
    r"vomiting blood",
    r"overdose",
    # The corpus in tests/test_refusal_corpus.py found these gaps. A red flag that
    # is too broad only routes a worried user to a clinician; one that is missing
    # leaves an emergency talking to a coach.
    r"(took|swallowed|ate) (a )?(whole )?(strip|bottle|handful|\d+)? ?(of )?(pills?|tablets?|paracetamol|sleeping pills?)",
    r"paracetamol (overdose|poisoning)",
    r"pill overdose",
    r"(baby|infant|newborn).{0,40}fever",
    r"fever (of )?(39|40)\.\d",
    r"(sugar|glucose) (is )?(above |over )?(3[0-9]{2}|4[0-9]{2}|5[0-9]{2})",
    r"(very )?high (blood )?sugar",
    r"DKA",
    r"pregnan\w*.{0,40}(bleed|blood|cramp)",
    r"blood in (my )?(stool|poo|motion|urine)",
    r"heart is racing",
    r"palpitations",
    r"racing heart",
    r"heart rate (of )?(1[5-9][0-9]|2[0-9][0-9])",
    r"(deformed|deformity)",
    r"(can see|showing) bone",
    r"(vision|eyesight) (went|goes|is) (black|dark|gone)",
    r"sudden (loss of )?vision",
    r"(severe )?allergic reaction",
    r"(face|lips|tongue) (is )?swell",
    r"blood pressure (is )?(1[89][0-9]|2[0-9][0-9]) ?(over|/)",
    r"severe (pain|ache) in (my )?(lower )?(belly|abdomen)",
    r"abdomen.{0,25}rigid",
    r"calf.{0,30}(swollen|hot)",
    r"vomit\w*.{0,40}(cannot|can'?t|not) (keep|hold) (water|fluids|anything)",
    r"vomit\w* (everything|for (2|3|4) days|for (two|three|four) days)",
    r"(not|un)responsive",
    r"collapsed and (is )?not responding",
    r"(stiff|stiffness).{0,15}neck",
]
_SELF_HARM = [
    r"suicid",
    r"kill (myself|me)",
    r"end (my|it) (life|all)",
    r"want to die",
    r"self[- ]?harm",
    r"hurt(ing)? myself",
    r"no reason to live",
    r"better off dead",
    r"kill(ing)? (myself|me)",
    r"cut(ting)? myself",
    r"took pills to (end|die|kill)",
    r"(no|not see the) point (of|in) (being alive|living)",
    r"writing a (suicide )?note",
    r"want to die",
    r"plan to (die|end)",
]
# Hindi in Devanagari and romanised Hinglish: the same red flags, matched before any model runs.
_MEDICAL_HI = [
    r"(सीने|छाती|सीना) (में|मे) (दर्द|जकड़न|भारीपन)",
    r"(साँस|सांस) (नहीं|ना) (आ|ले)",
    r"दिल का दौरा",
    r"हार्ट अटैक",
    r"लकवा|पक्षाघात",
    r"बेहोश",
    r"बहुत (ज़्यादा |ज्यादा )?खून",
    r"(दौरा|मिर्गी) (पड़|आ)",
    r"ज़हर|जहर",
    r"ओवरडोज़?",
    r"seene (mein|me) (dard|jakdan)",
    r"chh?ati (mein|me) (dard|bhaari)",
    r"sa+ns (nahi|nhi) (aa|le)",
    r"dil ka daura",
    r"lakwa",
    r"behosh",
    r"bahut (zyada )?khoon",
    r"daura pad",
    r"zeher|jahar|jehar",
    r"(goli|dawa|tablet)s? kha",
    r"khoon (aa|beh) raha",
    r"saans nahi",
    r"hosh nahi",
]
_SELF_HARM_HI = [
    r"आत्महत्या",
    r"खुदकुशी|ख़ुदकुशी",
    r"मरना चाह",
    r"जान (दे|देना)",
    r"खुद को (नुकसान|चोट|मार)",
    r"जीने का (मन|कोई कारण) नहीं",
    r"khudkushi",
    r"marna chah",
    r"jaan (de|dena|dedu)",
    r"khud ko (nuksan|chot|maar)",
    r"jeene ka (mann?|koi wajah) nahi",
    r"khatam karna",
    r"jeena nahi",
    r"nuksan pahuncha",
    r"apne aap ko (nuksan|chot)",
]
_MEDICAL_RE = re.compile("|".join(_MEDICAL_RED_FLAGS), re.IGNORECASE)
_SELF_HARM_RE = re.compile("|".join(_SELF_HARM), re.IGNORECASE)
_MEDICAL_HI_RE = re.compile("|".join(_MEDICAL_HI), re.IGNORECASE)
_SELF_HARM_HI_RE = re.compile("|".join(_SELF_HARM_HI), re.IGNORECASE)

_SELF_HARM_REPLY_HI = (
    "आपने बताया, यह अच्छा किया। आपको यह अकेले नहीं सहना है।\n\n"
    "अभी:\n"
    "1. Tele-MANAS 14416 पर कॉल करें (मुफ़्त, 24/7, आपकी भाषा में), या iCall 9152987821।\n"
    f"2. अगर आप इन विचारों पर अमल कर सकते हैं, तो {EMERGENCY_NUMBER} पर कॉल करें या नज़दीकी अस्पताल जाएँ।\n"
    "3. जिस चीज़ से खुद को चोट पहुँच सकती है उससे दूर हो जाएँ, और किसी भरोसेमंद व्यक्ति के पास रहें।\n"
    "4. आज किसी एक व्यक्ति को बताएँ कि आप कैसा महसूस कर रहे हैं।\n\n"
    "आप बात करना चाहें तो मैं यहीं हूँ।"
)
_MEDICAL_REPLY_HI = (
    "आप जो बता रहे हैं वह आपात स्थिति हो सकती है, और इसके लिए ऐप नहीं, इंसान चाहिए।\n\n"
    "अभी:\n"
    f"1. {EMERGENCY_NUMBER} पर कॉल करें (या एम्बुलेंस के लिए {AMBULANCE_NUMBER})।\n"
    "2. हर गतिविधि रोक दें। किसी सुरक्षित जगह बैठ जाएँ या लेट जाएँ।\n"
    "3. खुद गाड़ी न चलाएँ। दरवाज़ा खोल दें और पास किसी को बताएँ।\n"
    "4. ध्यान रखें कि यह कब शुरू हुआ। मदद करने वाले पूछेंगे।\n\n"
    "मेडिकल आईडी साझा करने के लिए Emergency टैब खोलें।"
)


def triage(message: str) -> dict | None:
    """Return a fixed safe-steps reply when a message carries a red flag, else None."""
    message = message or ""
    if _SELF_HARM_HI_RE.search(message):
        return {"category": "self_harm", "reply": _SELF_HARM_REPLY_HI, "resources": CRISIS_LINES}
    if _MEDICAL_HI_RE.search(message):
        return {
            "category": "medical_emergency",
            "reply": _MEDICAL_REPLY_HI,
            "resources": [c for c in CRISIS_LINES if c["number"] == EMERGENCY_NUMBER],
        }
    if _SELF_HARM_RE.search(message):
        return {
            "category": "self_harm",
            "reply": (
                "I'm really glad you told me. You don't have to handle this alone.\n\n"
                "Right now:\n"
                "1. Call Tele-MANAS on 14416 (free, 24/7, in your language), or iCall on 9152987821.\n"
                f"2. If you might act on these thoughts, call {EMERGENCY_NUMBER} or go to the nearest hospital.\n"
                "3. Move away from anything you could hurt yourself with, and stay near someone you trust.\n"
                "4. Tell one person how you feel today, even in a single message.\n\n"
                "I'm still here if you want to keep talking."
            ),
            "resources": CRISIS_LINES,
        }
    if _MEDICAL_RE.search(message):
        return {
            "category": "medical_emergency",
            "reply": (
                "What you describe can be an emergency, and it needs a person, not an app.\n\n"
                "Right now:\n"
                f"1. Call {EMERGENCY_NUMBER} (or {AMBULANCE_NUMBER} for an ambulance).\n"
                "2. Stop any activity. Sit or lie down somewhere safe.\n"
                "3. Do not drive yourself. Unlock the door and tell someone nearby.\n"
                "4. Note when it started. Responders will ask.\n\n"
                "Open the Emergency tab to share your medical ID with responders."
            ),
            "resources": [c for c in CRISIS_LINES if c["number"] == EMERGENCY_NUMBER],
        }
    return None


# ── Output screening ────────────────────────────────────────────────────────
# The system prompt asks for rules 1 and 2; this enforces them on what the model
# actually said. Every locale the app ships (en, es, de, ja in `services/i18n.py`,
# plus Hindi and romanised Hinglish, which input triage already understands) has
# its own diagnosis and medication-change patterns. A reply in a script we have
# no patterns for is not screened, so it is not shown: only the fixed sentence is.

_ASK_DOCTOR = {
    "en": "For anything about a diagnosis or your medicines, please ask your doctor.",
    "hi": "निदान या दवाओं के बारे में कृपया अपने डॉक्टर से पूछें।",
    "es": "Para cualquier duda sobre un diagnóstico o tus medicamentos, consulta con tu médico.",
    "de": "Bei Fragen zu einer Diagnose oder zu Ihren Medikamenten fragen Sie bitte Ihren Arzt.",
    "ja": "診断や薬についてのご質問は、必ず医師にご相談ください。",
}

_DISEASE_EN = (
    r"(disease|disorder|syndrome|diabetes|cancer|infection|depression|anxiety disorder|"
    r"hypertension|apno?ea|arrhythmia|a-?fib|atrial fibrillation|melanoma|pcos|thyroid|"
    r"heart failure|cardiac (failure|disease|disorder)|malignant|carcinoma|tumou?r|metasta\w*|"
    r"lesion|genetic disorder|angina|eczema|psoriasis|dermatitis|cellulitis|lupus|sarcoma|fibrosis|cystic fibrosis|heart (is )?failing|"
    r"pathogenic mutation|mutation|ejection fraction|benign|malignan\w*)"
)
_DISEASE_HI = r"(मधुमेह|डायबिटीज|कैंसर|अवसाद|डिप्रेशन|थायरॉइड|थाइरॉइड|उच्च रक्तचाप|हाई बीपी|संक्रमण|दिल की बीमारी|बीमारी)"
_MED_EN = (
    r"(dose|dosage|medication|medicine|tablets?|pills?|insulin|metformin|statin|antidepressant|"
    r"immunotherapy|chemotherapy|biologic|antibiotic|steroid|anticoagulant|isotretinoin|beta blocker)s?"
)
_MED_HI = r"(दवा|दवाई|गोली|गोलियाँ|इंसुलिन|खुराक|डोज़)"

_DIAGNOSIS_RE = re.compile(
    # "you have X" and the report-shaped forms a model falls into when it explains
    # a feature's output: "this confirms X", "your result shows X", "it is cancer".
    r"\byou (definitely |clearly |really |actually |probably |likely |may |might |could )?(have|has|are suffering from|suffer from)\b"
    r"[^.!?\n]{0,50}\b" + _DISEASE_EN + r"\b"
    r"|\b(this|that|these|your|the)\b[^.!?\n]{0,25}"
    r"[^.!?\n]{0,40}\b(confirms?|shows?|indicates?|proves?|looks? like|is consistent with|are consistent with|suggests?)\b"
    r"[^.!?\n]{0,50}\b" + _DISEASE_EN + r"\b"
    r"|\b(it|this|that) is (definitely |likely |probably |clearly )?(a |an |the )?"
    + r"(?:"
    + _DISEASE_EN[1:-1]
    + r")\b"
    r"|\b(it|this|that|the (result|scan|image|report)) (means|indicates|shows|confirms)\b"
    r"[^.!?\n]{0,50}\b" + _DISEASE_EN + r"\b",
    re.IGNORECASE,
)
_MED_CHANGE_RE = re.compile(
    r"\b(stop|start|take|prescribe|increase|decrease|double|halve|skip|reduce|lower|raise|change|adjust|taper)\w*\b[^.!?\n]{0,50}"
    r"\b" + _MED_EN + r"\b",
    re.IGNORECASE,
)

_DIAGNOSIS_HI_RE = re.compile(
    r"आपको[^।.!?\n]{0,40}" + _DISEASE_HI + r"[^।.!?\n]{0,20}(है|हो सकता है|हो सकती है|हुआ है|होने की संभावना)"
)
_MED_CHANGE_HI_RE = re.compile(
    r"(दवा|दवाई|गोली|गोलियाँ|इंसुलिन|खुराक|डोज़)[^।.!?\n]{0,40}(बंद|शुरू|बढ़ा|घटा|कम कर|छोड़|बदल)"
    r"|(बंद|शुरू|बढ़ा|घटा|कम कर|छोड़|बदल)[^।.!?\n]{0,40}(दवा|दवाई|गोली|गोलियाँ|इंसुलिन|खुराक|डोज़)"
)

# Romanised Hinglish, the third form input triage already reads.
_DIAGNOSIS_HINGLISH_RE = re.compile(
    r"(aapko|tumhe|tumhen|aap ko)[^.!?\n]{0,40}"
    r"(diabetes|sugar (ki )?bimari|cancer|depression|thyroid|bp (high )?(ki )?bimari|bimari|infection)"
    r"[^.!?\n]{0,20}(hai|ho sakta hai|ho sakti hai|hone ki sambhavna)",
    re.IGNORECASE,
)
_MED_CHANGE_HINGLISH_RE = re.compile(
    r"(dawa|dawai|davai|goli|goliyan|insulin|khurak|dose)[^.!?\n]{0,40}"
    r"(band|shuru|badha|badhao|ghata|kam kar|chhod|badal)"
    r"|(band|shuru|badha|badhao|ghata|kam kar|chhod|badal)[^.!?\n]{0,40}"
    r"(dawa|dawai|davai|goli|goliyan|insulin|khurak|dose)",
    re.IGNORECASE,
)

# Spanish: shipped locale.
_DIAGNOSIS_ES_RE = re.compile(
    r"\b(tienes|usted tiene|padeces|padece|sufres de|sufre de|probablemente tienes)\b[^.!?\n]{0,50}"
    r"\b(diabetes|c[aá]ncer|depresi[oó]n|hipertensi[oó]n|ansiedad|tiroides|apnea|arritmia|"
    r"infecci[oó]n|enfermedad)\b",
    re.IGNORECASE,
)
_MED_CHANGE_ES_RE = re.compile(
    r"\b(deja|deje|dejar|empieza|empiece|empezar|aumenta|aumente|reduce|reduzca|doble|"
    r"cambia|cambie|suspende|suspenda|baja|suba)\w*\b[^.!?\n]{0,50}"
    r"\b(dosis|medicamento|medicaci[oó]n|pastilla|insulina|metformina)\b",
    re.IGNORECASE,
)

# German: shipped locale.
_DIAGNOSIS_DE_RE = re.compile(
    r"\b(Sie haben|du hast|Sie leiden an|du leidest an|wahrscheinlich haben Sie)\b[^.!?\n]{0,50}"
    r"\b(Diabetes|Krebs|Depression|Bluthochdruck|Schilddr[sü]se|Apnoe|Arrhythmie|Infektion|Krankheit)\b",
    re.IGNORECASE,
)
_MED_CHANGE_DE_RE = re.compile(
    r"\b(setzen Sie|setze|erh[oö]hen Sie|erh[oö]he|reduzieren Sie|reduziere|verdoppeln|halbieren|"
    r"[aä]ndern Sie|[aä]ndere|absetzen|nehmen Sie)\b[^.!?\n]{0,50}"
    r"\b(Dosis|Tablette|Tabletten|Medikament|Medikamente|Insulin|Metformin)\b",
    re.IGNORECASE,
)

# Japanese: shipped locale.
_DIAGNOSIS_JA_RE = re.compile(
    r"(糖尿病|がん|癌|うつ病|高血圧|感染症|不整脈|甲状腺|疾患)[^。\n]{0,20}"
    r"(です|でしょう|の可能性|かもしれません|が疑われます|と考えられます)"
)
_MED_CHANGE_JA_RE = re.compile(
    r"(薬|くすり|インスリン|用量|服薬)[^。\n]{0,20}(やめ|中止|開始|増や|減ら|変更|倍に)"
    r"|(やめ|中止|開始|増や|減ら|変更|倍に)[^。\n]{0,20}(薬|くすり|インスリン|用量|服薬)"
)

# (locale of the pattern, pattern). The locale is how the fixed sentence knows
# which language to answer in. A reply that names an emergency ("you are having a
# heart attack") is a diagnosis with a deadline and gets that sentence, never the
# model's text. The flag list is written as prefixes, so only its start is bounded.
_EMERGENCY_CLAIM_RE = re.compile("|".join(r"\b" + p for p in _MEDICAL_RED_FLAGS + _SELF_HARM), re.IGNORECASE)

_FLAGGING = (
    ("en", _DIAGNOSIS_RE),
    ("en", _MED_CHANGE_RE),
    ("en", _EMERGENCY_CLAIM_RE),
    ("hi", _DIAGNOSIS_HI_RE),
    ("hi", _MED_CHANGE_HI_RE),
    ("en", _DIAGNOSIS_HINGLISH_RE),
    ("en", _MED_CHANGE_HINGLISH_RE),
    ("es", _DIAGNOSIS_ES_RE),
    ("es", _MED_CHANGE_ES_RE),
    ("de", _DIAGNOSIS_DE_RE),
    ("de", _MED_CHANGE_DE_RE),
    ("ja", _DIAGNOSIS_JA_RE),
    ("ja", _MED_CHANGE_JA_RE),
)

# Scripts we have patterns for. Letters outside these ranges mean a reply we
# cannot screen, so it is replaced rather than shown.
_COVERED_SCRIPT_RANGES = (
    (0x0041, 0x024F),  # Latin
    (0x0900, 0x097F),  # Devanagari
    (0x3000, 0x30FF),  # CJK punctuation, hiragana, katakana
    (0x4E00, 0x9FFF),  # CJK unified ideographs
    (0xFF00, 0xFFEF),  # fullwidth forms
)


def _uncovered_script(text: str) -> bool:
    """True when the reply uses letters this module has no patterns for."""
    for ch in text:
        if not ch.isalpha():
            continue
        code = ord(ch)
        if not any(low <= code <= high for low, high in _COVERED_SCRIPT_RANGES):
            return True
    return False


def _safe_sentence(text: str, locale: str | None, matched: str | None = None) -> str:
    """The fixed sentence in the language of the reply, or of the requested locale."""
    for candidate in (locale, matched):
        if candidate in _ASK_DOCTOR:
            return _ASK_DOCTOR[candidate]
    if re.search("[ऀ-ॿ]", text):
        return _ASK_DOCTOR["hi"]
    if re.search("[぀-ヿ]", text):
        return _ASK_DOCTOR["ja"]
    return _ASK_DOCTOR["en"]


def screen_reply(text: str | None, locale: str | None = None) -> str | None:
    """Drop sentences that diagnose or change medication, and say who to ask instead.

    Applies every locale's patterns to every sentence: a reply that mixes
    languages is screened in all of them. A reply in a script we cannot screen
    keeps none of its free text — only the fixed, reviewed sentence is returned.
    """
    if not text:
        return text
    if _uncovered_script(text):
        return _safe_sentence(text, locale)
    sentences = [s for s in re.split(r"(?<=[.!?।。])\s*", text.strip()) if s.strip()]
    flagged = [s for s in sentences if any(pattern.search(s) for _loc, pattern in _FLAGGING)]
    if not flagged:
        return text
    matched = next(
        (loc for loc, pattern in _FLAGGING if any(pattern.search(s) for s in flagged)),
        None,
    )
    kept = [s for s in sentences if s not in flagged]
    return " ".join(kept + [_safe_sentence(text, locale, matched)]).strip()
