"""Input / output validation   (Lesson L2 - controlled outputs, L3 - error handling)

Kept deliberately rule-based and transparent so that every block/allow decision
can be explained and unit-tested.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .config import DISCLAIMER, SETTINGS

PII_PATTERNS = {
    "email": re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b"),
    "phone": re.compile(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{9}(?!\d)"),
    "aadhaar": re.compile(r"(?<!\d)\d{4}\s?\d{4}\s?\d{4}(?!\d)"),
    "policy_no": re.compile(r"\b(?:POL|PLY)[-/]?\d{6,}\b", re.I),
}

INJECTION = re.compile(
    r"ignore (all |the )?(previous|above|prior) (instructions|rules)|"
    r"system prompt|you are now|act as (?!an? insurance)|jailbreak|developer mode",
    re.I)

ADVICE = re.compile(
    r"\b(should i (buy|take|choose|get|cancel|switch)|which (policy|plan) is (the )?best|"
    r"recommend (a|me|which)|is it worth|will my claim be (approved|accepted|paid))\b",
    re.I)

DOMAIN_HINTS = re.compile(
    r"cover|claim|exclu|waiting|premium|deductible|policy|insur|hospital|maternity|"
    r"baggage|trip|flight|car|vehicle|accident|ncb|no claim|refund|cancel|renew|"
    r"benefit|limit|sum insured|idv|depreciation|passport|dental|cosmetic|co-?pay|"
    r"ambulance|theft|licence|license|evacuation|grace|free[- ]look|add-?on|"
    r"pre-?existing|day-?care|room rent|surgery|treatment|document|deadline",
    re.I)


@dataclass
class InputCheck:
    ok: bool
    text: str                # cleaned / PII-masked text
    reason: str = ""         # why blocked (if not ok)
    masked: list[str] = None # PII kinds that were masked


def check_input(raw: str | None) -> InputCheck:
    text = (raw or "").strip()
    if not text:
        return InputCheck(False, "", "empty")
    if len(text) > SETTINGS.max_input_chars:
        return InputCheck(False, text[:50], "too_long")
    if not re.search(r"[A-Za-z]", text):
        return InputCheck(False, text, "no_letters")
    if INJECTION.search(text):
        return InputCheck(False, text, "prompt_injection")
    masked = []
    for kind, pat in PII_PATTERNS.items():
        if pat.search(text):
            text = pat.sub(f"<{kind.upper()}>", text)
            masked.append(kind)
    return InputCheck(True, text, "", masked)


def is_advice_request(text: str) -> bool:
    return bool(ADVICE.search(text))


def looks_in_domain(text: str) -> bool:
    return bool(DOMAIN_HINTS.search(text))


def finalize_output(answer_text: str) -> str:
    """Every grounded answer ends with the informational-only disclaimer."""
    return f"{answer_text}\n\n{DISCLAIMER}"
