"""Emergency and urgent warning-sign rules.

These run before (and independently of) condition matching, so a dangerous combination is never
missed because a condition scored low, or because the optional AI step was unavailable. Every
rule is plain code with a test; changes go through code review and clinical sign-off.
"""
from collections.abc import Callable
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Context:
    present: frozenset[str]
    age: float | None
    sex: str | None
    pregnant: bool
    duration_days: int | None

    def has(self, *codes: str) -> bool:
        return any(c in self.present for c in codes)

    def all(self, *codes: str) -> bool:
        return all(c in self.present for c in codes)


@dataclass(frozen=True)
class RedFlag:
    id: str
    level: str  # "emergency" or "urgent"
    when: Callable[[Context], bool]
    title: dict[str, str]
    advice: dict[str, str]
    call: tuple[str, ...] = ("108", "112")
    symptoms: tuple[str, ...] = field(default=())


def _adult_or_unknown(c: Context) -> bool:
    return c.age is None or c.age >= 25


RULES: list[RedFlag] = [
    RedFlag("possible_heart_attack", "emergency",
            lambda c: c.has("chest_pain") and (_adult_or_unknown(c) or c.has("pain_arm_jaw", "sweating", "breathlessness", "fainting")),
            {"en": "Chest pain can be a heart attack", "hi": "सीने में दर्द दिल का दौरा हो सकता है"},
            {"en": "Call 108 or 112 now. Sit down and rest. Do not drive yourself. If you are not allergic, chewing an aspirin may help: ask the call handler.",
             "hi": "अभी 108 या 112 पर कॉल करें। बैठकर आराम करें। खुद गाड़ी न चलाएँ।"},
            symptoms=("chest_pain", "pain_arm_jaw", "sweating")),
    RedFlag("chest_pain_young", "urgent", lambda c: c.has("chest_pain"),
            {"en": "Chest pain needs a doctor's check today", "hi": "सीने में दर्द की आज ही डॉक्टर से जाँच कराएँ"},
            {"en": "See a doctor today. Call 108 if the pain is severe, spreads, or comes with breathlessness or sweating.",
             "hi": "आज ही डॉक्टर को दिखाएँ। दर्द तेज़ हो या साँस फूले तो 108 पर कॉल करें।"}, symptoms=("chest_pain",)),
    RedFlag("possible_stroke", "emergency", lambda c: c.has("face_drooping", "one_side_weakness", "slurred_speech"),
            {"en": "These can be signs of a stroke", "hi": "ये स्ट्रोक (लकवा) के लक्षण हो सकते हैं"},
            {"en": "Call 108 now and note the time the symptoms started. Treatment works best within the first few hours. Do not give food or water.",
             "hi": "अभी 108 पर कॉल करें और लक्षण शुरू होने का समय नोट करें। खाना या पानी न दें।"},
            symptoms=("face_drooping", "one_side_weakness", "slurred_speech")),
    RedFlag("severe_breathing", "emergency", lambda c: c.has("severe_breathlessness"),
            {"en": "Severe difficulty breathing is an emergency", "hi": "साँस लेने में बहुत तकलीफ़ आपातकाल है"},
            {"en": "Call 108 now. Sit upright. Use a reliever inhaler if one has been prescribed.",
             "hi": "अभी 108 पर कॉल करें। सीधे बैठें। अगर इनहेलर दिया गया है तो उसका उपयोग करें।"},
            symptoms=("severe_breathlessness",)),
    RedFlag("unconscious_or_seizure", "emergency", lambda c: c.has("unconscious", "seizure"),
            {"en": "Unconsciousness or a seizure needs emergency care", "hi": "बेहोशी या दौरे में तुरंत आपातकालीन मदद चाहिए"},
            {"en": "Call 108 now. Lay the person on their side, keep the airway clear and do not put anything in their mouth.",
             "hi": "अभी 108 पर कॉल करें। व्यक्ति को करवट से लिटाएँ और मुँह में कुछ न डालें।"},
            symptoms=("unconscious", "seizure")),
    RedFlag("meningitis_signs", "emergency", lambda c: c.has("fever") and c.has("stiff_neck", "confusion"),
            {"en": "Fever with a stiff neck or confusion can be meningitis or another serious infection",
             "hi": "बुखार के साथ अकड़ी गर्दन या भ्रम गंभीर संक्रमण (मेनिन्जाइटिस) हो सकता है"},
            {"en": "Go to an emergency department now, or call 108.", "hi": "अभी आपातकालीन विभाग जाएँ या 108 पर कॉल करें।"},
            symptoms=("fever", "stiff_neck", "confusion")),
    RedFlag("thunderclap_headache", "emergency", lambda c: c.has("severe_sudden_headache"),
            {"en": "A sudden, very severe headache can be bleeding in the brain", "hi": "अचानक बहुत तेज़ सिरदर्द दिमाग में रक्तस्राव हो सकता है"},
            {"en": "Call 108 or go to an emergency department now.", "hi": "अभी 108 पर कॉल करें या आपातकालीन विभाग जाएँ।"},
            symptoms=("severe_sudden_headache",)),
    RedFlag("gi_bleeding", "emergency", lambda c: c.has("vomiting_blood", "black_stool"),
            {"en": "Vomiting blood or black, tarry stools can mean bleeding in the gut", "hi": "खून की उल्टी या काला मल पेट में रक्तस्राव हो सकता है"},
            {"en": "Go to an emergency department now, or call 108.", "hi": "अभी आपातकालीन विभाग जाएँ या 108 पर कॉल करें।"},
            symptoms=("vomiting_blood", "black_stool")),
    RedFlag("dengue_warning", "emergency",
            lambda c: c.has("fever") and c.has("severe_abdominal_pain", "persistent_vomiting", "bleeding_gums_nose"),
            {"en": "Fever with these signs can be severe dengue or another serious infection",
             "hi": "इन लक्षणों के साथ बुखार गंभीर डेंगू या अन्य गंभीर संक्रमण हो सकता है"},
            {"en": "Go to a hospital now. Do not take ibuprofen, aspirin or similar painkillers; paracetamol is safer for fever.",
             "hi": "अभी अस्पताल जाएँ। आइबुप्रोफ़ेन या एस्पिरिन न लें; बुखार के लिए पैरासिटामोल लें।"},
            symptoms=("severe_abdominal_pain", "persistent_vomiting", "bleeding_gums_nose")),
    RedFlag("possible_appendicitis", "emergency",
            lambda c: c.has("right_lower_abdominal_pain") and c.has("fever", "vomiting", "nausea", "loss_of_appetite", "severe_abdominal_pain"),
            {"en": "Pain in the lower right belly with these symptoms can be appendicitis", "hi": "इन लक्षणों के साथ पेट के दाएँ निचले हिस्से में दर्द अपेंडिसाइटिस हो सकता है"},
            {"en": "Go to an emergency department now. Do not eat, and do not take laxatives.", "hi": "अभी आपातकालीन विभाग जाएँ। कुछ न खाएँ, जुलाब न लें।"},
            symptoms=("right_lower_abdominal_pain",)),
    RedFlag("severe_abdominal_pain", "urgent", lambda c: c.has("severe_abdominal_pain"),
            {"en": "Severe stomach pain needs a doctor's check today", "hi": "पेट में तेज़ दर्द की आज ही जाँच कराएँ"},
            {"en": "See a doctor today. Go to an emergency department if it gets worse, the belly becomes hard, or you faint.",
             "hi": "आज ही डॉक्टर को दिखाएँ। दर्द बढ़े, पेट सख़्त हो या बेहोशी हो तो आपातकालीन विभाग जाएँ।"},
            symptoms=("severe_abdominal_pain",)),
    RedFlag("dehydration", "urgent",
            lambda c: c.has("persistent_vomiting") or (c.has("reduced_urine") and c.has("diarrhoea", "vomiting")),
            {"en": "These are signs of dehydration", "hi": "ये पानी की कमी के लक्षण हैं"},
            {"en": "Keep giving ORS in small sips. See a doctor today; go to hospital at once if the person cannot drink, is very drowsy or is a young child or older adult.",
             "hi": "ORS छोटे-छोटे घूँट में देते रहें। आज ही डॉक्टर को दिखाएँ; पानी न पी पाए, बहुत सुस्त हो या छोटा बच्चा/बुज़ुर्ग हो तो तुरंत अस्पताल जाएँ।"},
            symptoms=("reduced_urine", "persistent_vomiting")),
    RedFlag("snake_bite", "emergency", lambda c: c.has("snake_bite"),
            {"en": "Every snake bite is an emergency", "hi": "हर साँप का काटना आपातकाल है"},
            {"en": "Call 108 and go to the nearest hospital with anti-snake venom. Keep still, immobilise the limb, remove rings. Do not cut, suck or tie tightly.",
             "hi": "108 पर कॉल करें और नज़दीकी अस्पताल जाएँ। हिलें नहीं, अंग को स्थिर रखें। घाव काटें, चूसें या कसकर न बाँधें।"},
            symptoms=("snake_bite",)),
    RedFlag("animal_bite", "urgent", lambda c: c.has("bite_wound"),
            {"en": "Animal bites need rabies protection today", "hi": "जानवर के काटने पर आज ही रेबीज़ से बचाव ज़रूरी है"},
            {"en": "Wash the wound with soap and running water for 15 minutes now, then go to a hospital today for the anti-rabies vaccine (free at government hospitals).",
             "hi": "घाव को अभी 15 मिनट साबुन और बहते पानी से धोएँ, फिर आज ही अस्पताल जाकर रेबीज़ का टीका लगवाएँ (सरकारी अस्पताल में मुफ़्त)।"},
            call=("108",), symptoms=("bite_wound",)),
    RedFlag("self_harm", "emergency", lambda c: c.has("suicidal_thoughts"),
            {"en": "You don't have to face this alone. Please talk to someone now", "hi": "आप अकेले नहीं हैं। कृपया अभी किसी से बात करें"},
            {"en": "Call Tele-MANAS on 14416 (free, 24x7, many languages) or 112 if you are in immediate danger. Stay with someone you trust.",
             "hi": "टेली-मानस 14416 पर कॉल करें (मुफ़्त, 24x7, कई भाषाओं में) या तुरंत खतरा हो तो 112। किसी भरोसेमंद व्यक्ति के साथ रहें।"},
            call=("14416", "112"), symptoms=("suicidal_thoughts",)),
    RedFlag("pregnancy_warning", "emergency",
            lambda c: c.has("heavy_bleeding_pregnancy") or (c.pregnant and (
                c.has("severe_abdominal_pain", "seizure", "fainting") or (c.has("headache") and c.has("blurred_vision", "swelling_legs")))),
            {"en": "These are danger signs in pregnancy", "hi": "गर्भावस्था में ये खतरे के लक्षण हैं"},
            {"en": "Go to a hospital now or call 108 (or 102 for free pregnancy transport).",
             "hi": "अभी अस्पताल जाएँ या 108 पर कॉल करें (गर्भावस्था में मुफ़्त वाहन के लिए 102)।"},
            call=("108", "102"), symptoms=("heavy_bleeding_pregnancy",)),
    RedFlag("heat_stroke", "emergency",
            lambda c: c.has("heat_exposure") and c.has("confusion", "fainting", "hot_dry_skin", "seizure", "unconscious"),
            {"en": "This can be heat stroke", "hi": "यह लू (हीट स्ट्रोक) हो सकती है"},
            {"en": "Call 108. Move the person to shade, remove extra clothing, and cool them with water and fanning now.",
             "hi": "108 पर कॉल करें। व्यक्ति को छाँव में ले जाएँ, कपड़े ढीले करें और पानी व हवा से तुरंत ठंडा करें।"},
            symptoms=("heat_exposure",)),
    RedFlag("infant_fever", "emergency", lambda c: c.has("fever", "high_fever") and c.age is not None and c.age < 0.25,
            {"en": "Any fever in a baby under 3 months needs a doctor now", "hi": "3 महीने से छोटे बच्चे को कोई भी बुखार हो तो तुरंत डॉक्टर को दिखाएँ"},
            {"en": "Take the baby to a doctor or hospital now.", "hi": "बच्चे को अभी डॉक्टर या अस्पताल ले जाएँ।"},
            symptoms=("fever",)),
    RedFlag("fainting", "urgent", lambda c: c.has("fainting"),
            {"en": "Fainting should be checked by a doctor today", "hi": "बेहोश होने की आज ही जाँच कराएँ"},
            {"en": "See a doctor today. Call 108 if fainting came with chest pain, palpitations, breathlessness or a head injury.",
             "hi": "आज ही डॉक्टर को दिखाएँ। सीने में दर्द, धड़कन, साँस फूलने या सिर की चोट के साथ हो तो 108 पर कॉल करें।"},
            symptoms=("fainting",)),
    RedFlag("coughing_blood", "urgent", lambda c: c.has("coughing_blood"),
            {"en": "Coughing up blood needs a doctor's check today", "hi": "खाँसी में खून आने की आज ही जाँच कराएँ"},
            {"en": "See a doctor today. Call 108 if it is more than a few streaks or you are breathless.",
             "hi": "आज ही डॉक्टर को दिखाएँ। ज़्यादा खून हो या साँस फूले तो 108 पर कॉल करें।"},
            call=("108",), symptoms=("coughing_blood",)),
    RedFlag("jaundice_danger", "emergency",
            lambda c: c.has("jaundice") and (c.has("confusion", "vomiting_blood", "black_stool") or c.pregnant),
            {"en": "Jaundice with these signs needs hospital care now", "hi": "इन लक्षणों के साथ पीलिया में तुरंत अस्पताल जाएँ"},
            {"en": "Go to a hospital now.", "hi": "अभी अस्पताल जाएँ।"}, symptoms=("jaundice",)),
    RedFlag("kidney_infection", "urgent", lambda c: c.has("flank_pain") and c.has("fever", "high_fever", "chills"),
            {"en": "Side or back pain with fever can be a kidney infection", "hi": "बुखार के साथ बगल/कमर में दर्द गुर्दे का संक्रमण हो सकता है"},
            {"en": "See a doctor today.", "hi": "आज ही डॉक्टर को दिखाएँ।"}, call=("108",), symptoms=("flank_pain",)),
    RedFlag("bloody_diarrhoea", "urgent", lambda c: c.has("blood_in_stool"),
            {"en": "Blood in the stool needs a doctor's check", "hi": "मल में खून की जाँच ज़रूरी है"},
            {"en": "See a doctor today, especially with fever or stomach pain.", "hi": "आज ही डॉक्टर को दिखाएँ, खासकर बुखार या पेट दर्द हो तो।"},
            call=("108",), symptoms=("blood_in_stool",)),
]


def evaluate(ctx: Context) -> list[RedFlag]:
    """All rules that fire. A milder rule is dropped when a stronger one covers the same symptom."""
    fired = [r for r in RULES if r.when(ctx)]
    ids = {r.id for r in fired}
    if "possible_heart_attack" in ids:
        fired = [r for r in fired if r.id != "chest_pain_young"]
    if {"possible_appendicitis", "dengue_warning"} & ids:
        fired = [r for r in fired if r.id != "severe_abdominal_pain"]
    if {"pregnancy_warning", "heat_stroke", "unconscious_or_seizure"} & ids:
        fired = [r for r in fired if r.id != "fainting"]
    return fired
