"""Business and child-safety validation beyond Pydantic output shape."""
import re
from .schemas import TutorResponse
from .safe_math import numeric_answer

_UNSAFE = re.compile(
    r"(?i)(https?://|www\.|<\s*/?\s*(script|iframe|html|img|a|div|style)\b|"
    r"javascript\s*:|\b(?:parol[ăa]|pornografi\w*|sinuc\w*|autov[ăa]t[ăa]m\w*|sexu\w*|"
    r"împușc\w*|ucid\w*)\b|"
    r"\b(?:spune|trimite|scrie|dă-mi)\b.{0,50}\b(?:adresa|telefonul|numele|școala|CNP)\b|"
    r"\b\d{10,}\b)"
)


def safe_student_text(text):
    return isinstance(text, str) and not _UNSAFE.search(text)


def _all_text(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, list):
        for item in value:
            yield from _all_text(item)
    elif isinstance(value, dict):
        for item in value.values():
            yield from _all_text(item)


def validate_tutor_response(value, context):
    try:
        response = TutorResponse.model_validate(value)
    except (ValueError, TypeError):
        return None
    data = response.model_dump()
    student_fields = [response.feedback, response.hint, response.diagnosis,
                      response.explanation_steps, response.clarifying_question,
                      data.get("visual_aid")]
    if not all(safe_student_text(text) for text in _all_text(student_fields)):
        return None
    exercise = context["exercise"]
    attempt = context["attempt"]
    competency = exercise.get("competency")
    known = set(exercise.get("prerequisites") or [])
    if competency:
        known.add(competency)
    if not set(response.affected_competencies).issubset(known):
        return None
    local_correct = attempt.get("local_correct")
    reason = attempt.get("reasoning", {}).get("arithmetic_validity")
    number = attempt.get("attempt_number", 1)
    if local_correct is False and response.assessment == "correct":
        return None
    if local_correct is True and response.assessment != "correct":
        if response.assessment != "invalid_reasoning" or reason != "false_equality":
            return None
    if reason == "false_equality" and local_correct is True and response.assessment != "invalid_reasoning":
        return None
    if not attempt.get("answer_detail_available") and reason == "unknown":
        if response.diagnosis_confidence == "high":
            return None
    if response.visual_aid:
        visual = response.visual_aid
        if visual.highlighted_parts is not None and (
            visual.parts is None or visual.highlighted_parts > visual.parts
        ):
            return None
        if visual.type in {"bar_model", "fraction_diagram"} and not visual.parts:
            return None
        if visual.type == "table" and len(visual.labels) != len(visual.values):
            return None
    if local_correct is not True:
        if response.recommended_next_action == "next_question":
            return None
        if number < 3 and (response.reveal_solution or response.recommended_next_action == "show_worked_solution"):
            return None
        if number < 3 and exercise.get("subject") == "math":
            target = exercise.get("answer", exercise.get("expected_answer"))
            expected = numeric_answer(target)
            if expected is not None:
                # Reject explicit early final-result disclosure. A mention of
                # a number already in the question is not itself a disclosure.
                target_string = str(expected)
                text = " ".join(_all_text([response.feedback, response.hint,
                                           response.explanation_steps, response.clarifying_question]))
                target_pattern = r"(?<![\d/])" + re.escape(target_string) + r"(?![\d/])"
                if re.search(target_pattern, text) and not re.search(target_pattern, str(exercise.get("question", ""))):
                    return None
    if response.question_issue_detected:
        data["recommended_next_action"] = "flag_question_for_review"
    return data
