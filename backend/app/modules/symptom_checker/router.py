"""Symptom checker API. Anonymous, nothing stored, and what people type is never logged."""
from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import select

from app.core.deps import DB
from app.models.directory import Specialty
from app.models.knowledge import Condition, Symptom
from app.modules.conditions.router import localise
from app.modules.symptom_checker import ai, engine
from app.modules.symptom_checker.lexicon import Lexicon, find_duration_days

router = APIRouter(prefix="/symptom-checker", tags=["symptom checker"])
Lang = Literal["en", "hi"]

DISCLAIMER = {
    "en": "This tool gives general information, not a diagnosis. It can miss things. If you are worried, or symptoms get "
          "worse, see a doctor. In an emergency call 108 or 112.",
    "hi": "यह उपकरण सामान्य जानकारी देता है, निदान नहीं। इससे चूक हो सकती है। चिंता हो या लक्षण बढ़ें तो डॉक्टर को दिखाएँ। "
          "आपातकाल में 108 या 112 पर कॉल करें।",
}
LEVEL_TEXT = {
    "emergency": {"en": ("Get emergency care now", "Call 108 or 112, or go to the nearest emergency department."),
                  "hi": ("अभी आपातकालीन सहायता लें", "108 या 112 पर कॉल करें, या नज़दीकी आपातकालीन विभाग जाएँ।")},
    "urgent": {"en": ("See a doctor within 24 hours", "Book an appointment for today or tomorrow. Go to emergency care if you get worse."),
               "hi": ("24 घंटे के भीतर डॉक्टर को दिखाएँ", "आज या कल का अपॉइंटमेंट लें। हालत बिगड़े तो आपातकालीन विभाग जाएँ।")},
    "soon": {"en": ("See a doctor in the next 2 to 3 days", "Book an appointment soon, sooner if things get worse."),
             "hi": ("2-3 दिनों में डॉक्टर को दिखाएँ", "जल्द अपॉइंटमेंट लें; हालत बिगड़े तो और जल्दी।")},
    "routine": {"en": ("Book a routine appointment", "See a doctor if it continues, keeps coming back or worries you."),
                "hi": ("सामान्य अपॉइंटमेंट लें", "लक्षण बने रहें, बार-बार हों या चिंता हो तो डॉक्टर को दिखाएँ।")},
    "self_care": {"en": ("You can probably look after this at home", "Rest, drink fluids and watch for the warning signs below. See a doctor if you are not better in a few days."),
                  "hi": ("शायद आप घर पर देखभाल कर सकते हैं", "आराम करें, तरल पिएँ और नीचे दिए खतरे के लक्षणों पर नज़र रखें। कुछ दिनों में ठीक न हों तो डॉक्टर को दिखाएँ।")},
}
REASON_TEXT = {
    "fever_3_days": {"en": "Fever for 3 days or more should be checked, including tests for dengue, malaria and typhoid.",
                     "hi": "3 दिन या ज़्यादा बुखार की जाँच कराएँ, जिसमें डेंगू, मलेरिया और टाइफ़ाइड की जाँच शामिल हो।"},
    "cough_2_weeks": {"en": "A cough for 2 weeks or more should be tested for TB. Testing is free at government health centres.",
                      "hi": "2 हफ़्ते या ज़्यादा की खाँसी में टीबी की जाँच कराएँ। सरकारी केंद्रों पर जाँच मुफ़्त है।"},
    "long_duration": {"en": "Symptoms lasting 2 weeks or more should be seen by a doctor.",
                      "hi": "2 हफ़्ते या ज़्यादा समय से चल रहे लक्षणों के लिए डॉक्टर को दिखाएँ।"},
    "severe": {"en": "You described your symptoms as severe.", "hi": "आपने अपने लक्षणों को गंभीर बताया है।"},
    "higher_risk_person": {"en": "Babies, people over 65 and pregnant women should be seen sooner.",
                           "hi": "शिशुओं, 65 वर्ष से अधिक उम्र के लोगों और गर्भवती महिलाओं को जल्दी दिखाना चाहिए।"},
    "nothing_recognised": {"en": "We could not recognise any symptoms. Try choosing them from the list, or describe them in different words.",
                           "hi": "हम कोई लक्षण नहीं पहचान पाए। सूची से लक्षण चुनें या अलग शब्दों में बताएँ।"},
    "no_match": {"en": "We could not match your symptoms to a condition in our library.",
                 "hi": "हम आपके लक्षणों को हमारी लाइब्रेरी की किसी बीमारी से नहीं मिला पाए।"},
}


class SymptomItem(BaseModel):
    code: str
    name: str
    body_area: str
    common: bool


class ParseRequest(BaseModel):
    text: str = Field(min_length=2, max_length=1000)
    lang: Lang = "en"
    ai_consent: bool = False


class Recognised(BaseModel):
    code: str
    name: str
    present: bool


class ParseResult(BaseModel):
    recognised: list[Recognised]
    duration_days: int | None
    method: Literal["words", "ai"]


class Answer(BaseModel):
    code: str = Field(max_length=80)
    present: bool


class AssessRequest(BaseModel):
    age: float | None = Field(None, ge=0, le=120, description="Years; 0.5 for six months")
    sex: Literal["female", "male", "other"] | None = None
    pregnant: bool = False
    symptoms: list[Answer] = Field(default_factory=list, max_length=60)
    text: str | None = Field(None, max_length=1000)
    duration_days: int | None = Field(None, ge=0, le=3650)
    severity: Literal["mild", "moderate", "severe"] | None = None
    lang: Lang = "en"
    ai_consent: bool = False

    @model_validator(mode="after")
    def _something(self):
        if not self.symptoms and not (self.text and self.text.strip()):
            raise ValueError("Describe at least one symptom")
        if self.pregnant and self.sex == "male":
            raise ValueError("pregnant cannot be true for sex 'male'")
        return self


class FlagOut(BaseModel):
    id: str
    level: str
    title: str
    advice: str
    call: list[str]


class ConditionOut(BaseModel):
    slug: str
    name: str
    summary: str | None
    match: Literal["strong", "moderate", "weak"]
    matched_symptoms: list[str]
    not_reported_key_symptoms: list[str]
    urgency: str
    emergency_signs: list[str]
    specialty: dict | None


class Triage(BaseModel):
    level: str
    title: str
    advice: str
    reasons: list[str]


class AssessResult(BaseModel):
    triage: Triage
    red_flags: list[FlagOut]
    possible_conditions: list[ConditionOut]
    follow_up_questions: list[dict]
    recognised_symptoms: list[Recognised]
    unrecognised_text: bool
    duration_days: int | None
    method: Literal["words", "ai", "selected"]
    disclaimer: str
    engine_version: str


def _sym_name(s: Symptom, lang: str) -> str:
    return s.name_hi if lang == "hi" and s.name_hi else s.name_en


def _load_symptoms(db) -> dict[str, Symptom]:
    return {s.code: s for s in db.scalars(select(Symptom))}


def _read_text(text: str, symptoms: dict[str, Symptom], consent: bool) -> tuple[list[tuple[str, bool]], int | None, str]:
    if consent and ai.enabled():
        got = ai.extract(text, {c: s.name_en for c, s in symptoms.items()})
        if got is not None and got.symptoms:
            return got.symptoms, got.duration_days or find_duration_days(text), "ai"
    found = Lexicon.from_symptoms(symptoms.values()).find(text)
    return [(f.code, f.present) for f in found], find_duration_days(text), "words"


@router.get("/symptoms", response_model=list[SymptomItem])
def list_symptoms(db: DB, lang: Lang = "en", q: Annotated[str | None, Query(max_length=60)] = None) -> list[SymptomItem]:
    items = [SymptomItem(code=s.code, name=_sym_name(s, lang), body_area=s.body_area, common=s.common)
             for s in _load_symptoms(db).values()]
    if q:
        ql = q.strip().lower()
        items = [i for i in items if ql in i.name.lower()]
    return sorted(items, key=lambda i: (i.body_area, i.name))


@router.get("/settings")
def checker_settings() -> dict:
    """Lets the website show the AI consent option only when the AI step is switched on."""
    return {"ai_available": ai.enabled(), "engine_version": engine.ENGINE_VERSION}


@router.post("/parse", response_model=ParseResult)
def parse(body: ParseRequest, db: DB) -> ParseResult:
    symptoms = _load_symptoms(db)
    found, days, method = _read_text(body.text, symptoms, body.ai_consent)
    return ParseResult(recognised=[Recognised(code=c, name=_sym_name(symptoms[c], body.lang), present=p) for c, p in found],
                       duration_days=days, method=method)


@router.post("/assess", response_model=AssessResult)
def assess(body: AssessRequest, db: DB) -> AssessResult:
    lang = body.lang
    symptoms = _load_symptoms(db)
    present = {a.code for a in body.symptoms if a.present and a.code in symptoms}
    absent = {a.code for a in body.symptoms if not a.present and a.code in symptoms}
    method, days = "selected", body.duration_days
    unrecognised = False
    if body.text and body.text.strip():
        found, text_days, method = _read_text(body.text, symptoms, body.ai_consent)
        unrecognised = not found
        for code, p in found:
            if code in present or code in absent:
                continue  # the person's explicit answers win over what we read from text
            (present if p else absent).add(code)
        days = days if days is not None else text_days

    conditions = list(db.scalars(select(Condition).where(Condition.review_status == "published")).unique())
    person = engine.Person(age=body.age, sex=body.sex if body.sex in ("female", "male") else None,
                           pregnant=body.pregnant, duration_days=days, severity=body.severity, today=date.today())
    r = engine.assess(conditions, symptoms, present, absent, person)

    specialties = {s.slug: s for s in db.scalars(select(Specialty))}
    out_conditions = []
    for cand in r.candidates:
        c = cand.condition
        name, fields, _ = localise(c, lang)
        spec = specialties.get(c.specialty_slug or "")
        out_conditions.append(ConditionOut(
            slug=c.slug, name=name, summary=fields.get("description"), match=cand.strength,
            matched_symptoms=[_sym_name(symptoms[s], lang) for s in cand.matched if s in symptoms],
            not_reported_key_symptoms=[_sym_name(symptoms[s], lang) for s in cand.missing_key if s in symptoms],
            urgency=c.urgency, emergency_signs=fields.get("emergency_signs", []),
            specialty={"slug": spec.slug, "name": spec.name_hi if lang == "hi" and spec.name_hi else spec.name} if spec else None,
        ))
    title, advice = LEVEL_TEXT[r.level][lang]
    shown = present | absent
    return AssessResult(
        triage=Triage(level=r.level, title=title, advice=advice,
                      reasons=[REASON_TEXT[x][lang] for x in r.reasons if x in REASON_TEXT]),
        red_flags=[FlagOut(id=f.id, level=f.level, title=f.title[lang], advice=f.advice[lang], call=list(f.call))
                   for f in r.red_flags],
        possible_conditions=out_conditions,
        follow_up_questions=[{"code": s.code, "question": (s.question_hi if lang == "hi" and s.question_hi else s.question_en)}
                             for s in r.questions],
        recognised_symptoms=[Recognised(code=c, name=_sym_name(symptoms[c], lang), present=c in r.present)
                             for c in sorted(shown | r.present) if c in symptoms],
        unrecognised_text=unrecognised,
        duration_days=days,
        method=method,
        disclaimer=DISCLAIMER[lang],
        engine_version=engine.ENGINE_VERSION,
    )
