"""Optional AI step: turn free text in any Indian language into known symptom codes, using Claude.

The model only *reads* the text and picks codes from our own vocabulary; it never suggests
conditions, gives advice or decides urgency. Warning-sign rules and ranking still run on the
result, and if the call fails for any reason the local word matcher is used instead.

Off unless AC_SYMPTOM_AI_ENABLED=true, credentials are configured, and the person ticked the
consent box for that request. Only the free text is sent (no name, phone, age or account data).
Before enabling it in production: a data processing agreement, a DPDP Act privacy notice, and
the AI provider listed in the privacy policy.
"""
import json
import logging
from dataclasses import dataclass

from app.core.config import get_settings

log = logging.getLogger("aarogya.symptom_ai")

SYSTEM_PROMPT = """You help a symptom checker for patients in India understand what they typed.
The text may be in English, Hindi, Hinglish, or any other Indian language or script, with spelling mistakes.

Your only job: decide which symptoms from the provided list the person says they HAVE, and which they clearly say they do NOT have.
- Use only codes from the list. If something they describe is not in the list, leave it out.
- Mark present=false only when the person explicitly denies a symptom.
- Do not guess conditions, give advice, or add symptoms they did not describe.
- If the text describes someone else (a child, a parent), extract that person's symptoms.
- duration_days: how long the main symptoms have lasted, if stated; otherwise null.
- language: the ISO 639-1 code of the main language used (for example en, hi, ta, bn, mr, te, kn, ml, gu, pa)."""


@dataclass
class Extraction:
    symptoms: list[tuple[str, bool]]
    duration_days: int | None
    language: str | None


def enabled() -> bool:
    return get_settings().symptom_ai_enabled


def _schema(codes: list[str]) -> dict:
    return {
        "type": "object",
        "properties": {
            "symptoms": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {"code": {"type": "string", "enum": codes}, "present": {"type": "boolean"}},
                    "required": ["code", "present"],
                    "additionalProperties": False,
                },
            },
            "duration_days": {"type": ["integer", "null"]},
            "language": {"type": ["string", "null"]},
        },
        "required": ["symptoms", "duration_days", "language"],
        "additionalProperties": False,
    }


def extract(text: str, vocabulary: dict[str, str]) -> Extraction | None:
    """vocabulary: symptom code -> English name. Returns None when AI is off or anything fails."""
    settings = get_settings()
    if not settings.symptom_ai_enabled:
        return None
    try:
        import anthropic
    except ImportError:
        log.warning("Symptom AI is enabled but the anthropic package is not installed")
        return None

    codes = sorted(vocabulary)
    listing = "\n".join(f"{c}: {vocabulary[c]}" for c in codes)
    try:
        client = anthropic.Anthropic(api_key=settings.anthropic_api_key or None,
                                     timeout=settings.symptom_ai_timeout_seconds, max_retries=1)
        response = client.beta.messages.create(
            model=settings.symptom_ai_model,
            max_tokens=2000,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            system=[{"type": "text", "text": SYSTEM_PROMPT}, {"type": "text", "text": "Symptom list:\n" + listing}],
            messages=[{"role": "user", "content": f"<patient_text>\n{text}\n</patient_text>"}],
            output_config={"effort": "low", "format": {"type": "json_schema", "schema": _schema(codes)}},
        )
    except anthropic.APIConnectionError:
        log.warning("Symptom AI unreachable; using the local matcher")
        return None
    except anthropic.RateLimitError:
        log.warning("Symptom AI rate limited; using the local matcher")
        return None
    except anthropic.APIStatusError as e:
        log.warning("Symptom AI error status %s; using the local matcher", e.status_code)
        return None

    if response.stop_reason in ("refusal", "max_tokens"):
        log.warning("Symptom AI stopped with %s; using the local matcher", response.stop_reason)
        return None
    raw = next((b.text for b in response.content if b.type == "text"), None)
    try:
        data = json.loads(raw or "")
        found = [(s["code"], bool(s["present"])) for s in data.get("symptoms", []) if s.get("code") in vocabulary]
        days = data.get("duration_days")
        days = days if isinstance(days, int) and 0 < days < 3650 else None
        return Extraction(found, days, data.get("language"))
    except (ValueError, TypeError, KeyError):
        log.warning("Symptom AI returned unreadable output; using the local matcher")
        return None
