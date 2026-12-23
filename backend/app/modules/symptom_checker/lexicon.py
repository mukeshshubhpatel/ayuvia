"""Find known symptoms in free text written in English, Hindi (Devanagari) or Hinglish.

Deterministic and local: no text leaves the server. Matching is longest-phrase-first over
normalised words, with simple negation handling ("no fever", "bukhar nahi hai", "बुखार नहीं").
"""
import re
import unicodedata
from dataclasses import dataclass

NUKTA = "\u093c"
NEGATE_BEFORE = {"no", "not", "without", "never", "denies", "dont", "don't", "didnt", "बिना"}
NEGATE_AFTER = {"nahi", "nahin", "nai", "nhi", "नहीं", "नही", "na", "न"}
CLAUSE_BREAK = re.compile(r"[.,;!?\n|।]+|\b(?:but|however|lekin|par|magar)\b|लेकिन|पर\s|मगर")
WORD = re.compile(r"[a-z0-9']+|[\u0900-\u097f]+")
DURATION = re.compile(
    r"(\d{1,3})\s*(?:-|to)?\s*(day|days|din|dino|दिन|दिनों|week|weeks|wk|wks|hafte|hafta|हफ्ते|हफ्ता|सप्ताह|month|months|mahine|mahina|महीने|महीना)",
)
UNIT_DAYS = {"day": 1, "din": 1, "दिन": 1, "week": 7, "wk": 7, "hafte": 7, "hafta": 7, "हफ्ते": 7, "हफ्ता": 7, "सप्ताह": 7,
             "month": 30, "mahine": 30, "mahina": 30, "महीने": 30, "महीना": 30}


def normalise(text: str) -> str:
    text = unicodedata.normalize("NFC", text).lower()
    # Spelling variants in Hindi: ज़/ज, ँ/ं, and the vowel sign variants people mix up.
    text = text.replace(NUKTA, "").replace("ँ", "ं")
    text = unicodedata.normalize("NFC", text)
    return text


def words(text: str) -> list[str]:
    return WORD.findall(normalise(text))


@dataclass(frozen=True)
class Found:
    code: str
    present: bool
    phrase: str


class Lexicon:
    def __init__(self, entries: dict[str, list[str]]):
        """entries: symptom code -> phrases (any language)."""
        self.phrases: dict[tuple[str, ...], str] = {}
        for code, phrases in entries.items():
            for p in phrases:
                key = tuple(words(p))
                if key:
                    # First registration wins, so a code's own name beats another symptom's synonym.
                    self.phrases.setdefault(key, code)
        self.max_len = max((len(k) for k in self.phrases), default=1)

    @classmethod
    def from_symptoms(cls, symptoms) -> "Lexicon":
        entries: dict[str, list[str]] = {}
        for s in symptoms:
            names = [s.name_en] + ([s.name_hi] if s.name_hi else [])
            syn = s.synonyms or {}
            entries[s.code] = names + syn.get("en", []) + syn.get("hi", []) + syn.get("hinglish", [])
        return cls(entries)

    def find(self, text: str) -> list[Found]:
        results: dict[str, Found] = {}
        for clause in CLAUSE_BREAK.split(normalise(text)):
            if not clause:
                continue
            toks = WORD.findall(clause)
            i = 0
            while i < len(toks):
                for n in range(min(self.max_len, len(toks) - i), 0, -1):
                    code = self.phrases.get(tuple(toks[i:i + n]))
                    if code:
                        negated = self._negated(toks, i, i + n)
                        # A clear positive mention wins over a negated one elsewhere.
                        if code not in results or (results[code].present is False and not negated):
                            results[code] = Found(code, not negated, " ".join(toks[i:i + n]))
                        i += n
                        break
                else:
                    i += 1
        return list(results.values())

    def _negated(self, toks: list[str], start: int, end: int) -> bool:
        before = toks[max(0, start - 3):start]
        after = toks[end:end + 2]
        return any(t in NEGATE_BEFORE for t in before) or any(t in NEGATE_AFTER for t in after)


def find_duration_days(text: str) -> int | None:
    """The longest duration mentioned, e.g. 'for 3 days', '2 hafte se', '5 दिन से'."""
    best = None
    for num, unit in DURATION.findall(normalise(text)):
        unit = unit.rstrip("s") if unit.isascii() else unit
        unit = {"dino": "din", "दिनों": "दिन", "wks": "wk"}.get(unit, unit)
        days = int(num) * UNIT_DAYS.get(unit, 0)
        if days and (best is None or days > best):
            best = days
    return best
