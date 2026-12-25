"""Rubric-limited AI evaluation of safely representable educational responses."""
import re

from .context_builder import build_context
from .response_validator import safe_student_text
from .schemas import GradeResponse
from .service import invoke_task, is_enabled


_PERSONAL_DETAILS = re.compile(
    r'(?i)https?://|www\.|[\w.+-]+@[\w.-]+|(?:\d[\s().+-]*){7,}|'
    r'\b(?:cnp|parol[ăa]|m[ăa]\s+numesc|numele\s+meu\s+(?:este|e)|'
    r'locuiesc\s+(?:la|pe|în|in)|adresa\s+mea|telefonul\s+meu|'
    r'școala\s+mea\s+(?:este|se\s+numește)|strada\s+[^\n,]+\s+nr\.?\s*\d)\b'
)


def _written_answer(exercise, answer):
    if exercise.get('subject') != 'romanian' or exercise.get('answer_type') not in {
        'composition', 'reading', 'reasoning', 'open_ended', 'multi_step', 'long_text', 'open_text',
    }:
        return None
    if not isinstance(answer, str) or not answer.strip() or len(answer) > 6000:
        return None
    if _PERSONAL_DETAILS.search(answer) or not safe_student_text(answer):
        return None
    return answer.strip()


def _criterion_list(rubric):
    if isinstance(rubric, dict):
        criteria = rubric.get("criteria", [])
    elif isinstance(rubric, list):
        criteria = rubric
    else:
        return []
    result = []
    for index, criterion in enumerate(criteria):
        if not isinstance(criterion, dict):
            return []
        identifier = criterion.get("id", criterion.get("criterion_id", str(index+1)))
        maximum = criterion.get("max_points", criterion.get("points", criterion.get("max_score")))
        if not isinstance(maximum, (int, float)) or not 0 <= maximum <= 100:
            return []
        result.append({"id": str(identifier), "max_points": maximum,
                       "description": str(criterion.get("description", criterion.get("label", "")))[:500]})
    return result if 0 < len(result) <= 12 else []


def evaluate_answer(context, settings, usage_tracker=None):
    if not is_enabled(settings, "grading_enabled", "AI_GRADING_ENABLED", False):
        return None
    try:
        payload = build_context(context)
    except (ValueError, TypeError, KeyError):
        return None
    criteria = _criterion_list(payload["exercise"].get("rubric"))
    if not criteria:
        return None
    attempt = payload["attempt"]
    written = _written_answer(context['exercise'], (context.get('attempt') or {}).get('answer'))
    if written is not None:
        # Grading is explicitly enabled by an adult. Only this bounded answer
        # enters the grading request; the tutor's other requests stay filtered.
        attempt['answer'] = written
        attempt['answer_detail_available'] = True
    if not attempt["answer_detail_available"] and not attempt["reasoning"].get("educational_equalities"):
        return None
    payload = {'exercise': {key: value for key, value in payload['exercise'].items()
                            if key in ('subject', 'question', 'answer_type', 'answer', 'accepted_alternatives', 'passage', 'solution', 'marking_scheme')},
               'attempt': {key: attempt[key] for key in ('answer', 'answer_detail_available', 'reasoning', 'local_correct')}}
    payload['exercise']['rubric'] = {'criteria': criteria}
    response, _ = invoke_task("grading", payload, GradeResponse, settings, usage_tracker)
    if not response:
        return None
    limits = {criterion["id"]: criterion["max_points"] for criterion in criteria}
    if len(response.criteria) != len(limits) or {item.criterion_id for item in response.criteria} != limits.keys():
        return None
    if not safe_student_text(response.feedback):
        return None
    points = 0.0
    for criterion in response.criteria:
        if criterion.awarded > limits[criterion.criterion_id] or not safe_student_text(criterion.evidence):
            return None
        points += criterion.awarded
    result = response.model_dump()
    criteria_by_id = {criterion['id']: criterion for criterion in criteria}
    result['criteria'] = [{**criterion, 'description': criteria_by_id[criterion['criterion_id']]['description'],
                           'max_points': limits[criterion['criterion_id']]} for criterion in result['criteria']]
    result.update(score=round(points, 4), max_score=sum(limits.values()),
                  score_kind="ai_estimated", requires_adult_review=True)
    return result
