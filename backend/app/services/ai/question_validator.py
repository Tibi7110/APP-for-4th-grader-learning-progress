"""Independent checks for bounded generated educational templates."""
from fractions import Fraction


def expected_template_answer(template, p):
    a, b, c = p["a"], p["b"], p["c"]
    if template == "add":
        return a + b
    if template == "subtract":
        return a - b
    if template == "multiply":
        return a * b
    if template == "divide":
        return (a * b) // b
    if template == "order":
        return a + b * c
    if template == "unknown":
        return a
    if template == "place":
        return (a * 100 + b * 10 + c) // 10 % 10
    if template == "compare":
        return "<" if a < b else ">" if a > b else "="
    if template == "round":
        number = a * 10 + c
        return (number + 5) // 10 * 10
    if template == "fraction_of":
        return (a * b) * c // b
    if template == "fraction_representation":
        return Fraction(a, b)
    if template == "fraction_compare":
        return "<" if Fraction(a, c) < Fraction(b, c) else ">" if a > b else "="
    if template == "fraction_add":
        return Fraction(a + b, c)
    if template == "perimeter":
        return a + b + a + b
    if template == "area":
        return a * b
    if template == "length":
        return a * 100
    if template == "time":
        return a * 60 + b
    if template == "direct":
        return a * b - c
    if template == "sequence":
        return a + 4 * b
    return None


def validate_parameters(template, p, difficulty):
    a, b, c = (p.get(name) for name in ("a", "b", "c"))
    if not all(type(value) is int and value > 0 for value in (a, b, c)):
        return False
    if a > (100 if difficulty <= 2 else 1000) or b > 100 or c > 100:
        return False
    if template == "subtract" and a < b:
        return False
    if template == "place" and (a > 999 or b > 9 or c > 9):
        return False
    if template == "round" and c > 9:
        return False
    if template == "fraction_of" and not (2 <= b <= 12 and 1 <= c < b):
        return False
    if template == "fraction_representation" and not (1 <= a <= b <= 12 and b >= 2):
        return False
    if template in {"fraction_compare", "fraction_add"}:
        if not (a < c and b < c and 2 <= c <= 12):
            return False
        if template == "fraction_add" and a + b > c:
            return False
    if template == "time" and not (a <= 12 and b < 60):
        return False
    if template == "direct" and not 0 < c < a * b:
        return False
    expected = expected_template_answer(template, p)
    if expected is None:
        return False
    if isinstance(expected, (Fraction, int)) and not 0 <= expected <= 1_000_000:
        return False
    return True


def validate_question(exercise):
    """Only deterministic templates are auto-approved, with full reconstruction."""
    from .safe_math import numeric_answer
    from .question_generator import render_template
    provenance = exercise.get("provenance")
    if not isinstance(provenance, dict) or provenance.get("template") is None:
        return False
    template = provenance["template"]
    if template == "romanian_verified":
        from .romanian_templates import validate_romanian
        return validate_romanian(exercise)
    params = provenance.get("parameters", {})
    difficulty = exercise.get("difficulty")
    if not isinstance(difficulty, int) or not 1 <= difficulty <= 5:
        return False
    if not validate_parameters(template, params, difficulty):
        return False
    expected = expected_template_answer(template, params)
    rebuilt = render_template(template, params)
    if rebuilt is None:
        return False
    for field in ("question", "answer_type", "solution", "explanation", "hints"):
        if exercise.get(field) != rebuilt.get(field):
            return False
    if exercise.get("visual") is not None and exercise["visual"] != rebuilt.get("visual"):
        return False
    if isinstance(expected, (Fraction, int)):
        return numeric_answer(exercise.get("answer")) == Fraction(expected)
    return exercise.get("answer") == expected


def independent_ai_review(exercise, settings, usage_tracker=None):
    """An advisory second check. Agreement is never automatic approval."""
    from .schemas import QuestionReview
    from .service import invoke_task
    keys = ("question", "subject", "topic", "competency", "answer", "solution", "difficulty")
    context = {"exercise": {key: exercise.get(key) for key in keys}}
    result, _ = invoke_task("question_validation", context, QuestionReview, settings, usage_tracker)
    return result.model_dump() if result else None
