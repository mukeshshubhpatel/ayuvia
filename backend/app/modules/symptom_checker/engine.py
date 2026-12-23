"""Symptom assessment: warning signs first, then a ranked list of possible conditions,
follow-up questions that best tell the candidates apart, and a 'when to get care' level.

Scoring is a simple naive-Bayes model over the reviewed knowledge base:
    log score = log(prior) + sum(log P(symptom | condition)) for reported symptoms
                           + sum(log(1 - P)) for symptoms the person said they do NOT have.
It explains, never diagnoses: results are shown as "possible conditions" with the symptoms that
matched, and the triage level never goes below what the warning-sign rules demand.
"""
import math
from dataclasses import dataclass, field
from datetime import date

from app.models.knowledge import URGENCY_ORDER, Condition, Symptom
from app.modules.symptom_checker.red_flags import Context, RedFlag, evaluate

ENGINE_VERSION = "aarogya-rules-2026.12"
UNLINKED = 0.04          # chance a condition shows a symptom it isn't linked to
PRIOR = {"very_common": 1.0, "common": 0.5, "uncommon": 0.18, "rare": 0.05}
SEASON_BOOST = 1.8
MAX_RESULTS = 5
MAX_QUESTIONS = 3
MAX_ASKED = 12           # stop asking once this many symptoms have been answered

# A specific symptom implies the general one ("very high fever" means "fever").
IMPLIES = {
    "high_fever": ("fever",), "severe_breathlessness": ("breathlessness",), "persistent_vomiting": ("vomiting",),
    "vomiting_blood": ("vomiting",), "severe_abdominal_pain": ("abdominal_pain",),
    "right_lower_abdominal_pain": ("abdominal_pain",), "cough_over_2_weeks": ("cough",), "coughing_blood": ("cough",),
    "phlegm": ("cough",), "severe_joint_pain": ("joint_pain",), "one_sided_throbbing_headache": ("headache",),
    "band_like_headache": ("headache",), "severe_sudden_headache": ("headache",), "itching_worse_at_night": ("itching",),
    "ring_shaped_rash": ("rash", "itching")
}


@dataclass
class Person:
    age: float | None = None
    sex: str | None = None
    pregnant: bool = False
    duration_days: int | None = None
    severity: str | None = None  # mild | moderate | severe
    today: date = field(default_factory=date.today)


@dataclass
class Candidate:
    condition: Condition
    share: float
    matched: list[str]
    missing_key: list[str]
    coverage: float
    strength: str


@dataclass
class Result:
    level: str
    reasons: list[str]
    red_flags: list[RedFlag]
    candidates: list[Candidate]
    questions: list[Symptom]
    present: set[str]
    absent: set[str]


def expand(present: set[str]) -> set[str]:
    out = set(present)
    for code in present:
        out.update(IMPLIES.get(code, ()))
    return out


def _eligible(c: Condition, p: Person) -> bool:
    if p.age is not None:
        if c.min_age is not None and p.age < c.min_age:
            return False
        if c.max_age is not None and p.age > c.max_age:
            return False
    if c.sex and p.sex and c.sex != p.sex:
        return False
    return True


def rank(conditions: list[Condition], present: set[str], absent: set[str], person: Person) -> list[Candidate]:
    scored: list[tuple[float, Condition, list[str]]] = []
    for c in conditions:
        if not _eligible(c, person):
            continue
        weights = {l.symptom.code: l.weight for l in c.symptom_links}
        matched = [s for s in present if s in weights]
        if not matched:
            continue
        prior = PRIOR.get(c.prevalence, 0.3)
        if c.seasonal_months and person.today.month in c.seasonal_months:
            prior *= SEASON_BOOST
        score = math.log(prior)
        score += sum(math.log(weights.get(s, UNLINKED)) for s in present)
        score += sum(math.log(1 - 0.9 * weights[s]) for s in absent if s in weights)
        scored.append((score, c, matched))
    if not scored:
        return []
    top = max(s for s, _, _ in scored)
    total = sum(math.exp(s - top) for s, _, _ in scored)
    out: list[Candidate] = []
    for score, c, matched in sorted(scored, key=lambda x: x[0], reverse=True):
        share = math.exp(score - top) / total
        if share < 0.02 and out:
            break
        keys = [l.symptom.code for l in c.symptom_links if l.is_key]
        coverage = len(matched) / max(len(present), 1)
        has_key = any(k in present for k in keys) or not keys
        if coverage >= 0.75 and has_key and share >= 0.25:
            strength = "strong"
        elif (has_key and (coverage >= 0.5 or share >= 0.2)) or share >= 0.5:
            strength = "moderate"
        else:
            strength = "weak"
        if len(present) < 2:  # one symptom is never enough for a confident match
            strength = "weak" if share < 0.4 or strength == "weak" else "moderate"
        out.append(Candidate(c, share, sorted(matched), [k for k in keys if k not in present and k not in absent],
                             coverage, strength))
        if len(out) == MAX_RESULTS:
            break
    out.sort(key=lambda c: (["strong", "moderate", "weak"].index(c.strength), -c.share))
    return out


def follow_up(candidates: list[Candidate], present: set[str], absent: set[str], symptoms: dict[str, Symptom]) -> list[Symptom]:
    asked = present | absent
    if len(asked) >= MAX_ASKED or not candidates:
        return []
    chosen: list[str] = []
    # 1. Danger signs of the likeliest conditions are always asked about first.
    for cand in candidates[:3]:
        for link in cand.condition.symptom_links:
            code = link.symptom.code
            if link.is_warning and code not in asked and code not in chosen:
                chosen.append(code)
    chosen = chosen[:2]
    # 2. Then the symptoms that best separate the remaining candidates.
    if len(candidates) > 1 or (candidates and candidates[0].strength != "strong"):
        pool = {l.symptom.code for cand in candidates for l in cand.condition.symptom_links} - asked - set(chosen)
        weights = [{l.symptom.code: l.weight for l in cand.condition.symptom_links} for cand in candidates]
        shares = [cand.share for cand in candidates]

        def spread(code: str) -> float:
            ws = [w.get(code, UNLINKED) for w in weights]
            p_yes = sum(s * w for s, w in zip(shares, ws, strict=True))
            return sum(s * abs(w - p_yes) for s, w in zip(shares, ws, strict=True))

        for code in sorted(pool, key=spread, reverse=True):
            if len(chosen) >= MAX_QUESTIONS:
                break
            if spread(code) > 0.05:
                chosen.append(code)
    return [symptoms[c] for c in chosen[:MAX_QUESTIONS] if c in symptoms]


def _raise(level: str, to: str) -> str:
    return to if URGENCY_ORDER.index(to) < URGENCY_ORDER.index(level) else level


def _bump(level: str) -> str:
    """One step more urgent, but never to 'emergency' on modifiers alone."""
    i = URGENCY_ORDER.index(level)
    return URGENCY_ORDER[max(1, i - 1)] if i > 1 else level


def triage(person: Person, present: set[str], flags: list[RedFlag], candidates: list[Candidate]) -> tuple[str, list[str]]:
    reasons: list[str] = []
    level = "self_care"
    for f in flags:
        level = _raise(level, f.level)
    if flags:
        reasons.append("warning_signs")

    confident = [c for c in candidates[:3] if c.strength in ("strong", "moderate")]
    if confident:
        for c in confident:
            level = _raise(level, c.condition.urgency)
        reasons.append("possible_condition")
    elif candidates:
        # Uncertain match: follow its advice, but don't escalate to an emergency on a weak guess.
        cond_level = candidates[0].condition.urgency
        level = _raise(level, "urgent" if cond_level == "emergency" else cond_level)
        reasons.append("uncertain_match")
    elif not flags:
        level = "routine"
        reasons.append("no_match" if present else "nothing_recognised")

    d = person.duration_days
    if d is not None:
        if "fever" in present and d >= 3:
            level = _raise(level, "urgent")
            reasons.append("fever_3_days")
        if "cough" in present and d >= 14:
            level = _raise(level, "soon")
            reasons.append("cough_2_weeks")
        if d >= 14:
            level = _raise(level, "routine")
            reasons.append("long_duration")
    if person.severity == "severe" and level != "emergency":
        level = _bump(level)
        reasons.append("severe")
    vulnerable = person.pregnant or (person.age is not None and (person.age < 1 or person.age >= 65))
    if vulnerable and level not in ("emergency",) and present:
        level = _bump(level)
        reasons.append("higher_risk_person")
    return level, reasons


def assess(conditions: list[Condition], symptoms: dict[str, Symptom], present_in: set[str], absent_in: set[str],
           person: Person) -> Result:
    present = expand(present_in)
    if person.duration_days and person.duration_days >= 14 and "cough" in present:
        present.add("cough_over_2_weeks")
    absent = absent_in - present
    flags = evaluate(Context(frozenset(present), person.age, person.sex, person.pregnant, person.duration_days))
    candidates = rank(conditions, present, absent, person)
    level, reasons = triage(person, present, flags, candidates)
    questions = [] if any(f.level == "emergency" for f in flags) else follow_up(candidates, present, absent, symptoms)
    return Result(level, reasons, flags, candidates, questions, present, absent)
