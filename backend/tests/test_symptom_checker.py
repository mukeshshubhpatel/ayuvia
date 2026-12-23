"""Symptom checker: text matching, warning-sign rules, ranking, triage and the optional AI step."""
import types

import pytest

from app.core.config import get_settings
from app.knowledge.data.symptoms import SYMPTOMS
from app.modules.symptom_checker import ai
from app.modules.symptom_checker.lexicon import Lexicon, find_duration_days
from app.modules.symptom_checker.red_flags import Context, evaluate

URL = "/api/v1/symptom-checker/assess"
LEX = Lexicon.from_symptoms(SYMPTOMS)


def found(text: str) -> dict[str, bool]:
    return {f.code: f.present for f in LEX.find(text)}


# ---------------------------------------------------------------- reading free text

@pytest.mark.parametrize("text, expected", [
    ("I have fever and headache, no cough", {"fever": True, "headache": True, "cough": False}),
    ("mujhe tez bukhar hai aur sir dard, ulti nahi", {"high_fever": True, "headache": True, "vomiting": False}),
    ("बुखार और बदन दर्द है, खांसी नहीं है", {"fever": True, "body_ache": True, "cough": False}),
    ("बुख़ार है", {"fever": True}),                                  # nukta spelling variant
    ("pet dard nahi hai sir dard hai", {"abdominal_pain": False, "headache": True}),
    ("loose motions and acidity", {"diarrhoea": True, "heartburn": True}),
    ("dog bit my son yesterday", {"bite_wound": True}),
    ("I feel like I want to end my life", {"suicidal_thoughts": True}),
])
def test_lexicon_reads_english_hindi_and_hinglish(text, expected):
    assert found(text) == expected


def test_lexicon_does_not_match_inside_words():
    assert found("I am fit and feeling great") == {}
    assert "cough" not in found("coughlin street")


@pytest.mark.parametrize("text, days", [("fever for 3 days", 3), ("4 din se bukhar", 4), ("खांसी 2 हफ्ते से", 14),
                                        ("cough for a month", None), ("cough for 2 months and 3 days", 60)])
def test_duration(text, days):
    assert find_duration_days(text) == days


# ---------------------------------------------------------------- warning-sign rules

def ctx(*codes, age=40, pregnant=False):
    return Context(frozenset(codes), age, None, pregnant, None)


@pytest.mark.parametrize("codes, kwargs, rule", [
    (("chest_pain",), {}, "possible_heart_attack"),
    (("chest_pain",), {"age": 19}, "chest_pain_young"),
    (("chest_pain", "sweating"), {"age": 19}, "possible_heart_attack"),
    (("face_drooping",), {}, "possible_stroke"),
    (("severe_breathlessness",), {}, "severe_breathing"),
    (("fever", "stiff_neck"), {}, "meningitis_signs"),
    (("fever", "bleeding_gums_nose"), {}, "dengue_warning"),
    (("snake_bite",), {}, "snake_bite"),
    (("bite_wound",), {}, "animal_bite"),
    (("suicidal_thoughts",), {}, "self_harm"),
    (("headache", "blurred_vision"), {"pregnant": True}, "pregnancy_warning"),
    (("heat_exposure", "confusion"), {}, "heat_stroke"),
    (("fever",), {"age": 0.1}, "infant_fever"),
    (("black_stool",), {}, "gi_bleeding"),
])
def test_red_flag_rules(codes, kwargs, rule):
    assert rule in [f.id for f in evaluate(ctx(*codes, **kwargs))]


def test_no_red_flags_for_mild_symptoms():
    assert evaluate(ctx("runny_nose", "sneezing", "sore_throat")) == []
    assert evaluate(ctx("headache", "blurred_vision")) == []  # only a danger sign in pregnancy


def test_stronger_rule_replaces_weaker_one():
    ids = [f.id for f in evaluate(ctx("chest_pain"))]
    assert "possible_heart_attack" in ids and "chest_pain_young" not in ids


# ---------------------------------------------------------------- assessment through the API

def test_emergency_text_gives_emergency_and_no_questions(client):
    r = client.post(URL, json={"text": "chest pain spreading to left arm with sweating", "age": 55})
    body = r.json()
    assert r.status_code == 200
    assert body["triage"]["level"] == "emergency"
    assert body["red_flags"][0]["id"] == "possible_heart_attack" and "108" in body["red_flags"][0]["call"]
    assert body["possible_conditions"][0]["slug"] == "heart-attack"
    assert body["follow_up_questions"] == []  # don't keep asking questions in an emergency


def test_dengue_like_fever_ranks_dengue_and_asks_danger_signs(client):
    body = client.post(URL, json={"text": "tez bukhar 4 din se, sir dard, aankhon ke peeche dard, badan dard", "age": 28}).json()
    assert body["possible_conditions"][0]["slug"] == "dengue"
    assert body["possible_conditions"][0]["match"] == "strong"
    assert body["duration_days"] == 4
    assert body["triage"]["level"] == "urgent"  # fever for 3+ days
    asked = [q["code"] for q in body["follow_up_questions"]]
    assert "severe_abdominal_pain" in asked or "persistent_vomiting" in asked or "bleeding_gums_nose" in asked


def test_answering_a_danger_sign_question_escalates(client):
    base = {"age": 28, "symptoms": [{"code": c, "present": True} for c in ("fever", "headache", "pain_behind_eyes", "body_ache")]}
    calm = client.post(URL, json=base).json()
    assert calm["triage"]["level"] != "emergency"
    base["symptoms"].append({"code": "bleeding_gums_nose", "present": True})
    worse = client.post(URL, json=base).json()
    assert worse["triage"]["level"] == "emergency" and worse["red_flags"][0]["id"] == "dengue_warning"


def test_long_cough_points_to_tb_testing(client):
    body = client.post(URL, json={"text": "cough for 3 weeks with night sweats and weight loss", "age": 40}).json()
    assert body["possible_conditions"][0]["slug"] == "tuberculosis"
    assert any("TB" in r for r in body["triage"]["reasons"])


def test_self_care_for_simple_cold_but_bumped_for_older_person(client):
    young = client.post(URL, json={"text": "runny nose, sneezing and sore throat", "age": 30}).json()
    assert young["triage"]["level"] == "self_care"
    assert young["possible_conditions"][0]["slug"] in ("common-cold", "allergic-rhinitis")
    old = client.post(URL, json={"text": "runny nose, sneezing and sore throat", "age": 70}).json()
    assert old["triage"]["level"] == "routine"


def test_sex_and_age_filters(client):
    body = client.post(URL, json={"symptoms": [{"code": "irregular_periods", "present": True},
                                               {"code": "acne_facial_hair", "present": True}], "sex": "male", "age": 25}).json()
    assert "pcos" not in [c["slug"] for c in body["possible_conditions"]]
    body = client.post(URL, json={"symptoms": [{"code": "irregular_periods", "present": True},
                                               {"code": "acne_facial_hair", "present": True}], "sex": "female", "age": 25}).json()
    assert body["possible_conditions"][0]["slug"] == "pcos"


def test_explicit_answers_override_text(client):
    body = client.post(URL, json={"text": "fever and cough", "symptoms": [{"code": "cough", "present": False}]}).json()
    recognised = {s["code"]: s["present"] for s in body["recognised_symptoms"]}
    assert recognised["cough"] is False and recognised["fever"] is True


def test_hindi_response(client):
    body = client.post(URL, json={"text": "बुखार और ठंड लगकर कंपकंपी, पसीना आता है", "lang": "hi", "age": 35}).json()
    assert body["possible_conditions"][0]["slug"] == "malaria"
    assert body["possible_conditions"][0]["name"] == "मलेरिया"
    assert "निदान" in body["disclaimer"]


def test_unrecognised_text(client):
    body = client.post(URL, json={"text": "kuch samajh nahi aa raha", "age": 30}).json()
    assert body["unrecognised_text"] and body["possible_conditions"] == []
    assert body["triage"]["level"] == "routine" and body["triage"]["reasons"]


def test_validation(client):
    assert client.post(URL, json={}).status_code == 422
    assert client.post(URL, json={"text": "fever", "sex": "male", "pregnant": True}).status_code == 422
    assert client.post(URL, json={"text": "x" * 1001}).status_code == 422
    assert client.post(URL, json={"text": "fever", "age": 150}).status_code == 422


def test_symptom_list_and_parse(client):
    items = client.get("/api/v1/symptom-checker/symptoms", params={"lang": "hi"}).json()
    assert len(items) == len(SYMPTOMS) and any(i["name"] == "बुखार" for i in items)
    r = client.post("/api/v1/symptom-checker/parse", json={"text": "khansi aur bukhar 5 din se"}).json()
    assert {x["code"] for x in r["recognised"]} == {"cough", "fever"} and r["duration_days"] == 5 and r["method"] == "words"


# ---------------------------------------------------------------- optional AI step

def test_ai_is_off_by_default(client):
    assert ai.extract("fever", {"fever": "Fever"}) is None
    assert client.get("/api/v1/symptom-checker/settings").json()["ai_available"] is False


def test_ai_used_only_with_consent_and_falls_back(client, monkeypatch):
    calls = []

    def fake_extract(text, vocabulary):
        calls.append(text)
        return ai.Extraction([("fever", True), ("joint_pain", True), ("severe_joint_pain", True)], 2, "ta")

    monkeypatch.setattr(ai, "enabled", lambda: True)
    monkeypatch.setattr(ai, "extract", fake_extract)
    tamil = "காய்ச்சல் மற்றும் கடுமையான மூட்டு வலி"
    no_consent = client.post(URL, json={"text": tamil}).json()
    assert calls == [] and no_consent["method"] == "words"
    with_consent = client.post(URL, json={"text": tamil, "ai_consent": True}).json()
    assert calls == [tamil] and with_consent["method"] == "ai"
    assert with_consent["possible_conditions"][0]["slug"] == "chikungunya" and with_consent["duration_days"] == 2

    monkeypatch.setattr(ai, "extract", lambda text, vocabulary: None)  # AI failure: local matcher takes over
    fallback = client.post(URL, json={"text": "fever and joint pain", "ai_consent": True}).json()
    assert fallback["method"] == "words" and {"fever", "joint_pain"} <= {s["code"] for s in fallback["recognised_symptoms"]}


def _fake_anthropic(response=None, error=None):
    class Messages:
        def create(self, **kwargs):
            Messages.kwargs = kwargs
            if error:
                raise error
            return response

    class Client:
        def __init__(self, **kwargs):
            self.beta = types.SimpleNamespace(messages=Messages())

    return Client, Messages


def test_ai_extract_parses_structured_output(monkeypatch):
    import anthropic

    text_block = types.SimpleNamespace(type="text", text='{"symptoms": [{"code": "fever", "present": true}, '
                                                         '{"code": "invented", "present": true}], "duration_days": 3, "language": "hi"}')
    client, messages = _fake_anthropic(types.SimpleNamespace(stop_reason="end_turn", content=[text_block]))
    monkeypatch.setattr(anthropic, "Anthropic", client)
    monkeypatch.setattr(get_settings(), "symptom_ai_enabled", True)
    got = ai.extract("bukhar 3 din se", {"fever": "Fever", "cough": "Cough"})
    assert got.symptoms == [("fever", True)] and got.duration_days == 3   # unknown codes are dropped
    sent = messages.kwargs
    assert sent["model"] == "claude-opus-5-5" and sent["output_config"]["format"]["type"] == "json_schema"
    assert sent["output_config"]["format"]["schema"]["properties"]["symptoms"]["items"]["properties"]["code"]["enum"] == ["cough", "fever"]
    assert "bukhar 3 din se" in sent["messages"][0]["content"]


def test_ai_extract_handles_refusal_and_errors(monkeypatch):
    import anthropic

    monkeypatch.setattr(get_settings(), "symptom_ai_enabled", True)
    client, _ = _fake_anthropic(types.SimpleNamespace(stop_reason="refusal", content=[]))
    monkeypatch.setattr(anthropic, "Anthropic", client)
    assert ai.extract("x", {"fever": "Fever"}) is None
    client, _ = _fake_anthropic(error=anthropic.APIConnectionError(request=None))
    monkeypatch.setattr(anthropic, "Anthropic", client)
    assert ai.extract("x", {"fever": "Fever"}) is None
