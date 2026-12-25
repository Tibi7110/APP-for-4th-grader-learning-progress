"""Build an explicit, allowlisted educational payload.

Student free text stays in SQLite. A closed answer is reconstructed from trusted
exercise vocabulary, or represented as a small exact mathematical value.
Neither usernames nor session IDs nor raw history leave the application.
"""
import re
import unicodedata
from fractions import Fraction

from .safe_math import numeric_answer, verify_reasoning

_EXERCISE_KEYS = (
    "id", "subject", "topic", "competency", "difficulty", "question", "answer_type",
    "answer", "expected_answer", "accepted_alternatives", "solution", "explanation",
    "hints", "misconceptions", "prerequisites", "options", "rubric", "visual",
    "marking_scheme", "validation_status", "passage", "matching_left", "matching_right", "passage", "items", "matching_left", "matching_right",
)
_LESSON_KEYS = ("id", "title", "explanation", "definitions", "worked_examples",
                "common_mistakes", "strategies", "visuals")
_WORD = re.compile(r"[\w]+(?:[-’'][\w]+)*", re.UNICODE)
_IDENTIFIERS = re.compile(r"\b[a-zA-Z0-9._-]{1,120}\b")


def normalized(value):
    return " ".join(unicodedata.normalize("NFC", str(value)).strip().split())


def _trusted_strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, (tuple, list)):
        for item in value:
            yield from _trusted_strings(item)
    elif isinstance(value, dict):
        for item in value.values():
            yield from _trusted_strings(item)


def _trim(value, limit=2400):
    if isinstance(value, str):
        return value[:limit]
    if isinstance(value, list):
        return [_trim(item, min(limit, 800)) for item in value[:12]]
    if isinstance(value, dict):
        return {key: _trim(item, min(limit, 1000)) for key, item in list(value.items())[:24]}
    if isinstance(value, (int, float, bool)) or value is None:
        return value
    return None


def _closed_candidates(exercise):
    fields = [exercise.get(key) for key in ("question", "passage", "options", "answer",
                                           "expected_answer", "accepted_alternatives", "matching_left", "matching_right")]
    candidates = {}
    for value in fields:
        for text in _trusted_strings(value):
            if len(text) <= 120:
                candidates[normalized(text).casefold()] = normalized(text)
            for match in _WORD.finditer(text):
                word = match.group()
                if len(word) <= 45:
                    candidates.setdefault(word.casefold(), word)
    return candidates


def _safe_number(exercise, answer):
    text = str(answer).strip()
    if re.search(r"^0\d{3,}", text) or len(text) > 24:
        return None
    value = numeric_answer(answer)
    if value is None or value.denominator > 1000:
        return None
    expected = numeric_answer(exercise.get("answer", exercise.get("expected_answer")))
    trusted_numbers = [int(n) for n in re.findall(r"\d{1,7}", str(exercise.get("question", "")))]
    if expected is not None:
        trusted_numbers.append(int(abs(expected)))
    # Discard numeric identifiers outside the plausible educational range.
    upper = min(1_000_000, max(100, max(trusted_numbers, default=0) * 20))
    if abs(value) <= upper and (abs(value) < 100_000 or max(trusted_numbers, default=0) >= 10_000):
        return str(value)
    return None


def _safe_closed_answer(exercise, answer):
    answer_type = exercise.get("answer_type")
    if answer_type in {"numeric", "number", "fraction"}:
        return _safe_number(exercise, answer)
    if answer_type in {"composition", "reasoning", "long_text", "open_text", "multi_step", "open_ended"}:
        return None
    candidates = _closed_candidates(exercise)

    def one(value):
        if not isinstance(value, (str, int)) or len(str(value)) > 120:
            return None
        # Return the trusted string, never the submitted text.
        return candidates.get(normalized(value).casefold())

    if isinstance(answer, list):
        if len(answer) > 12:
            return None
        selected = [one(item) for item in answer]
        return selected if selected and all(value is not None for value in selected) else None
    if isinstance(answer, dict):
        if len(answer) > 12:
            return None
        pairs = [(one(key), one(value)) for key, value in answer.items()]
        return dict(pairs) if pairs and all(key is not None and value is not None for key, value in pairs) else None
    # Some closed-choice frontends submit a zero-based index.
    if answer_type == "multiple_choice" and isinstance(answer, int):
        options = exercise.get("options") or []
        if 0 <= answer < len(options):
            return _trim(options[answer], 120)
    return one(answer)


def _reasoning_facts(exercise, reasoning, safe_answer=None):
    # No prose, contact data, names or dates. Only arithmetic equalities
    # anchored to numbers in this exact verified exercise. Derived facts are
    # sufficient to diagnose a known false calculation locally.
    if not isinstance(reasoning, str) or len(reasoning) > 800:
        return {"arithmetic_validity": "unknown"}
    status = verify_reasoning(reasoning)
    result = {"arithmetic_validity": ("correct_equalities" if status else "false_equality")
              if status is not None else "unknown"}
    verified = set(re.findall(r"\d+", " ".join(_trusted_strings(
        [exercise.get("question"), exercise.get("answer"), exercise.get("solution")]))))
    if isinstance(safe_answer, str):
        verified.update(re.findall(r"\d+", safe_answer))
    facts = []
    for line in re.split(r"[;\n]", reasoning):
        if len(line) > 160 or not re.fullmatch(r"[0-9., \t=()+*/:×÷−-]+", line):
            continue
        numbers = re.findall(r"\d+", line)
        if "=" not in line or len(numbers) > 10 or not numbers:
            continue
        if not all(number in verified for number in numbers):
            continue
        if verify_reasoning(line) is not None:
            facts.append(line.strip())
    if facts:
        result["educational_equalities"] = facts[:3]
    return result


def build_context(context: dict) -> dict:
    exercise = context.get("exercise") or {}
    if exercise.get("validation_status") not in {None, "verified", "validated"}:
        raise ValueError("Exercițiu neverificat.")
    question = {key: _trim(exercise[key], 8000 if key == "passage" else 2400) for key in _EXERCISE_KEYS if key in exercise}
    attempt = context.get("attempt") or {}
    answer = _safe_closed_answer(exercise, attempt.get("answer"))
    reasoning = attempt.get("reasoning")
    if not reasoning and exercise.get("subject") == "math" and exercise.get("answer_type") in {"reasoning", "multi_step", "open_ended"}:
        reasoning = attempt.get("answer")
    learning = context.get("learning") or {}
    # Reconstruct only enum-style memory categories and aggregate scores. Never
    # include raw descriptions, previous answers, or timestamps.
    competencies = set(str(item) for item in exercise.get("prerequisites", []))
    competencies.add(str(exercise.get("competency", "")))
    mastery = learning.get("mastery", learning.get("mastery_estimates", {}))
    safe_mastery = {}
    if isinstance(mastery, list):
        mastery = {row.get("competency"): row.get("score") for row in mastery if isinstance(row, dict)}
    if isinstance(mastery, dict):
        for identifier, value in mastery.items():
            if identifier in competencies and isinstance(value, (int, float)) and 0 <= value <= 100:
                safe_mastery[identifier] = round(value, 2)
    from .schemas import ErrorCategory
    from typing import get_args
    error_categories = set(get_args(ErrorCategory))
    mistakes = learning.get("mistakes", learning.get("recent_mistakes", []))
    safe_mistakes = []
    if isinstance(mistakes, list):
        for item in mistakes:
            category = item.get("category", item.get("error_category")) if isinstance(item, dict) else item
            if isinstance(category, str) and category in error_categories:
                safe_mistakes.append(category)
    previous = attempt.get("previous_attempts", context.get("previous_attempts", []))
    safe_previous = []
    if isinstance(previous, list):
        for item in previous[-4:]:
            if isinstance(item, dict):
                safe_previous.append({"answer": _safe_closed_answer(exercise, item.get("answer")),
                                      "correct": item.get("local_correct") is True or item.get("correct") in (True, 1)})
    lesson = context.get("lesson") or {}
    if isinstance(lesson, list):
        lesson = lesson[0] if lesson else {}
    safe_lesson = {key: _trim(lesson[key]) for key in _LESSON_KEYS if key in lesson}
    known_hints = exercise.get("hints") or []
    hints = attempt.get("hints", attempt.get("hints_received", []))
    hint_count = min(8, len(hints)) if isinstance(hints, list) else (
        min(8, max(0, hints)) if isinstance(hints, int) else 0)
    local_correct = attempt.get("local_correct", attempt.get("correct"))
    prerequisites = []
    for item in (context.get("prerequisites") or [])[:8]:
        if not isinstance(item, dict) or item.get("id") not in competencies:
            continue
        prerequisite = {"id": item["id"], "title": _trim(item.get("title"), 160)}
        first = (item.get("lessons") or [{}])[0]
        if isinstance(first, dict):
            prerequisite["lesson_summary"] = _trim(first.get("explanation"), 350)
        prerequisites.append(prerequisite)
    safe_recent = []
    for item in (learning.get("recent_exercises") or [])[:5]:
        if not isinstance(item, dict):
            continue
        identifier = item.get("question_id", item.get("id"))
        if not isinstance(identifier, str) or not _IDENTIFIERS.fullmatch(identifier):
            continue
        safe_recent.append({
            "exercise_id": "generated" if identifier.startswith("gen-") else identifier,
            "correct": item.get("correct") in (True, 1),
            "attempt_number": min(20, max(1, int(item.get("attempt_number", 1)))),
            "hint_count": min(10, max(0, int(item.get("hints", 0)))),
        })
    studied = []
    for item in (learning.get("studied_theory") or [])[:3]:
        identifier = item.get("lesson_id") if isinstance(item, dict) else item
        if isinstance(identifier, str) and _IDENTIFIERS.fullmatch(identifier):
            studied.append(identifier)
    return {
        "educational_level": "România, clasa a IV-a, recapitulare clasa a III-a",
        "exercise": question,
        "lesson": safe_lesson,
        "prerequisites": prerequisites,
        "prerequisite_ids": sorted(competencies - {str(exercise.get("competency", ""))})[:12],
        "attempt": {
            "answer": answer,
            "answer_detail_available": answer is not None,
            "reasoning": _reasoning_facts(exercise, reasoning, answer),
            "local_correct": local_correct if isinstance(local_correct, bool) else None,
            "attempt_number": min(20, max(1, int(attempt.get("attempt_number", 1)))),
            "previous_attempts": safe_previous,
            "hint_count": hint_count,
            "known_hints_displayed": _trim(known_hints[:hint_count]),
        },
        "learning": {"mastery": safe_mastery, "recent_error_categories": safe_mistakes[-8:],
                     "recent_exercises": safe_recent, "studied_theory": studied,
                     "objective": _trim(lesson.get("title") or exercise.get("competency"), 160)},
    }
