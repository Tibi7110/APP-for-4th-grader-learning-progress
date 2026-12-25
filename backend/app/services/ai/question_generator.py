"""Exact-arithmetic exercise templates with optional AI parameter proposals."""
import random
import uuid
from .question_validator import validate_parameters, validate_question

_TEMPLATE_MAP = {
    "math.numbers.place_value": ("place",),
    "math.numbers.compare": ("compare",),
    "math.numbers.rounding": ("round",),
    "math.operations.add_subtract": ("add", "subtract"),
    "math.operations.multiply": ("multiply",),
    "math.operations.divide": ("divide",),
    "math.operations.order": ("order",),
    "math.operations.unknown": ("unknown",),
    "math.fractions.representation": ("fraction_representation",),
    "math.fractions.compare": ("fraction_compare",),
    "math.fractions.add_subtract": ("fraction_add",),
    "math.fractions.fraction_of_quantity": ("fraction_of",),
    "math.geometry.perimeter": ("perimeter",),
    "math.geometry.area": ("area",),
    "math.measurement.conversions": ("length",),
    "math.measurement.time_money": ("time",),
    "math.problems.direct": ("direct",),
    "math.patterns.sequences": ("sequence",),
}


def _exercise(question, answer, solution, hint, *, answer_type="number", options=None, visual=None):
    result = {
        "question": question, "answer": str(answer), "answer_type": answer_type,
        "accepted_alternatives": [], "solution": solution,
        "explanation": solution[-1], "hints": [hint],
    }
    if options:
        result["options"] = options
    if visual:
        result["visual"] = visual
    return result


def render_template(template, p):
    a, b, c = p["a"], p["b"], p["c"]
    if template == "add":
        return _exercise(f"Calculează {a} + {b}.", a+b,
                         [f"Adunăm termenii: {a} + {b} = {a+b}."],
                         "Adună unitățile, apoi zecile și sutele.")
    if template == "subtract":
        return _exercise(f"Calculează {a} − {b}.", a-b,
                         [f"Scădem {b} din {a}: {a} − {b} = {a-b}."],
                         "Așază numerele după ordinele cifrelor.")
    if template == "multiply":
        return _exercise(f"Calculează {a} × {b}.", a*b,
                         [f"Numărăm {b} grupe de câte {a}: {a} × {b} = {a*b}."],
                         f"Poți însuma {b} grupe de câte {a}.")
    if template == "divide":
        return _exercise(f"Calculează {a*b} : {b}.", a,
                         [f"{b} × {a} = {a*b}, deci {a*b} : {b} = {a}."],
                         f"Caută numărul care, înmulțit cu {b}, dă {a*b}.")
    if template == "order":
        return _exercise(f"Calculează {a} + {b} × {c}.", a+b*c,
                         [f"Înmulțim mai întâi: {b} × {c} = {b*c}.",
                          f"Adunăm: {a} + {b*c} = {a+b*c}."],
                         "Înmulțirea se face înaintea adunării.")
    if template == "unknown":
        return _exercise(f"Află numărul necunoscut din □ + {b} = {a+b}.", a,
                         [f"Scădem termenul cunoscut din sumă: {a+b} − {b} = {a}."],
                         "Folosește operația inversă adunării.")
    if template == "place":
        number = a*100+b*10+c
        return _exercise(f"Ce cifră se află la ordinul zecilor în numărul {number}?", b,
                         [f"De la dreapta la stânga citim unitățile ({c}), apoi zecile ({b})."],
                         "Cifra zecilor este a doua de la dreapta.")
    if template == "compare":
        sign = "<" if a < b else ">" if a > b else "="
        return _exercise(f"Alege semnul potrivit: {a} □ {b}.", sign,
                         [f"Comparăm numerele: {a} {sign} {b}."],
                         "Compară cifrele de la stânga, pornind de la cel mai mare ordin.",
                         answer_type="multiple_choice", options=["<", "=", ">"])
    if template == "round":
        number = a*10+c
        answer = (number+5)//10*10
        return _exercise(f"Rotunjește numărul {number} la zeci.", answer,
                         [f"Numărul este între {a*10} și {(a+1)*10}.",
                          f"Cifra unităților este {c}; rotunjim la {answer}."],
                         "Dacă cifra unităților este cel puțin 5, alegem zecea următoare.")
    if template == "fraction_of":
        total = a*b
        return _exercise(f"Află {c}/{b} din {total}.", a*c,
                         [f"O parte din {b} părți egale: {total} : {b} = {a}.",
                          f"Luăm {c} părți: {a} × {c} = {a*c}."],
                         f"Împarte întregul în {b} părți egale.",
                         visual={"type": "bar_model", "total": total, "parts": b, "highlighted_parts": c})
    if template == "fraction_representation":
        answer = f"{a}/{b}"
        return _exercise(f"Scrie fracția care reprezintă {a} părți colorate din {b} părți egale.", answer,
                         [f"Numărătorul este {a}, iar numitorul {b}; fracția este {answer}."],
                         "La numitor scriem numărul total al părților egale.", answer_type="fraction",
                         visual={"type":"fraction_diagram", "total":b, "parts":b, "highlighted_parts":a})
    if template == "fraction_compare":
        sign = "<" if a < b else ">" if a > b else "="
        return _exercise(f"Compară fracțiile: {a}/{c} □ {b}/{c}.", sign,
                         [f"Numitorii sunt egali; comparăm numărătorii: {a} {sign} {b}."],
                         "La același numitor, comparăm numărul părților luate.",
                         answer_type="multiple_choice", options=["<","=",">"])
    if template == "fraction_add":
        return _exercise(f"Calculează {a}/{c} + {b}/{c}.", f"{a+b}/{c}",
                         [f"Numitorul rămâne {c}; adunăm numărătorii: {a} + {b} = {a+b}.",
                          f"Rezultatul este {a+b}/{c}."],
                         "Păstrează numitorul comun.", answer_type="fraction")
    if template == "perimeter":
        return _exercise(f"Un dreptunghi are lungimea {a} cm și lățimea {b} cm. Află perimetrul în cm.", 2*(a+b),
                         [f"Adunăm toate laturile: {a} + {b} + {a} + {b} = {2*(a+b)} cm."],
                         "Perimetrul reprezintă lungimea conturului.",
                         visual={"type": "geometry_diagram", "kind": "rectangle", "ratio": [a, b],
                                 "top": f"{a} cm", "left": f"{b} cm", "caption": "Schiță orientativă"})
    if template == "area":
        visual = ({"type": "geometry_diagram", "kind": "grid", "rows": b, "columns": a,
                   "caption": "Un pătrățel are aria de 1 cm²."} if max(a, b) <= 15 else
                  {"type": "geometry_diagram", "kind": "rectangle", "ratio": [a, b],
                   "top": f"{a} cm", "left": f"{b} cm", "caption": "Schiță orientativă"})
        return _exercise(f"Un dreptunghi are laturile de {a} cm și {b} cm. Află aria în cm².", a*b,
                         [f"Numărăm {b} rânduri a câte {a} pătrățele: {a} × {b} = {a*b} cm²."],
                         "Înmulțește lungimea cu lățimea.", visual=visual)
    if template == "length":
        return _exercise(f"Transformă {a} m în centimetri.", a*100,
                         [f"Un metru are 100 cm. {a} × 100 = {a*100} cm."],
                         "Grupează câte 100 de centimetri pentru fiecare metru.")
    if template == "time":
        return _exercise(f"Câte minute înseamnă {a} ore și {b} minute?", a*60+b,
                         [f"{a} ore înseamnă {a} × 60 = {a*60} minute.",
                          f"Adăugăm {b} minute: {a*60+b} minute."],
                         "O oră are 60 de minute.")
    if template == "direct":
        names = {"books": ("cărți", "cutii"), "fruit": ("mere", "coșuri"),
                 "pencils": ("creioane", "cutii"), "tiles": ("jetoane", "pungi"),
                 "plain": ("jetoane", "pungi")}
        objects, containers = names.get(p.get("context", "plain"), names["plain"])
        return _exercise(f"Sunt {b} {containers} cu câte {a} {objects}. Se folosesc {c} {objects}. Câte rămân?", a*b-c,
                         [f"Inițial sunt {b} × {a} = {a*b} {objects}.",
                          f"Scădem cele folosite: {a*b} − {c} = {a*b-c}."],
                         "Află mai întâi numărul total.")
    if template == "sequence":
        terms = [a+i*b for i in range(4)]
        sequence = ", ".join(str(item) for item in terms)
        return _exercise(f"Completează șirul: {sequence}, ...", a+4*b,
                         [f"Fiecare termen crește cu {b}: {terms[-1]} + {b} = {a+4*b}."],
                         "Află diferența dintre doi termeni consecutivi.")
    return None


def _random_params(template, difficulty):
    upper = [0, 10, 30, 70, 200, 500][difficulty]
    a, b, c = random.randint(2, upper), random.randint(2, min(upper, 20)), random.randint(2, 9)
    if template == "subtract":
        a, b = max(a, b), min(a, b)
    if template in {"place", "round"}:
        b, c = random.randint(1, 9), random.randint(1, 9)
    if template == "fraction_of":
        b = random.randint(2, min(12, 4+difficulty))
        c = random.randint(1, b-1)
    if template == "fraction_representation":
        b = random.randint(2, min(12, 4+difficulty))
        a = random.randint(1, b-1)
    if template in {"fraction_compare", "fraction_add"}:
        c = random.randint(3, min(12, 4+difficulty))
        a = random.randint(1, c-1)
        b = random.randint(1, c-a if template == "fraction_add" else c-1)
    if template == "time":
        a, b = random.randint(1, min(12, upper)), random.randint(1, 59)
    if template == "direct":
        c = random.randint(1, min(a*b-1, 20))
    return {"a":a, "b":b, "c":c, "context": random.choice(["books","fruit","pencils","tiles"])}


def generate_equivalent(exercise, mode="equivalent", previous_questions=(), settings=None, usage_tracker=None):
    """Generate an unseen validated exercise for the same competency.

    Complex/uncovered competencies return None; the caller retrieves a verified
    local alternative. A remediation request reduces the template difficulty.
    """
    from .schemas import QuestionParameters
    from .service import invoke_task, is_enabled
    settings = settings or {}
    if mode not in {"equivalent", "remedial"}:
        return None
    seen = {exercise.get("question")}
    for item in previous_questions:
        seen.add(item.get("question") if isinstance(item, dict) else item)
    if exercise.get("subject") == "romanian":
        from .romanian_templates import generate_romanian
        return generate_romanian(exercise, mode, seen, settings, usage_tracker)
    if exercise.get("subject") != "math":
        return None
    templates = _TEMPLATE_MAP.get(exercise.get("competency"))
    if not templates:
        return None
    difficulty = min(5, max(1, int(exercise.get("difficulty", 2)) - (1 if mode == "remedial" else 0)))
    template = random.choice(templates)
    proposal = None
    if is_enabled(settings, "generation_enabled", "AI_GENERATION_ENABLED", True):
        # No history text/IDs or answers from the child enter this request.
        payload = {"subject": "math", "competency": exercise.get("competency"),
                   "difficulty": difficulty, "mode": mode, "template": template,
                   "misconception_categories": exercise.get("misconceptions", [])[:5],
                   "observed_misconceptions": exercise.get("observed_misconceptions", [])[:5],
                   "practice_mode": exercise.get("practice_mode", "curriculum")}
        response, _ = invoke_task("generation", payload, QuestionParameters, settings, usage_tracker)
        if response:
            proposal = response.model_dump()
    for attempt in range(40):
        ai_parameter_proposal = attempt == 0 and proposal is not None
        params = proposal if ai_parameter_proposal else _random_params(template, difficulty)
        if not validate_parameters(template, params, difficulty):
            continue
        rendered = render_template(template, params)
        if rendered is None or rendered["question"] in seen:
            continue
        generated = {
            "id": "gen-" + uuid.uuid4().hex,
            "subject": "math", "topic": exercise.get("topic"), "competency": exercise.get("competency"),
            "difficulty": difficulty, **rendered,
            "misconceptions": list(exercise.get("misconceptions", [])),
            "prerequisites": list(exercise.get("prerequisites", [])),
            "source": "Generator local verificabil",
            "validation_status": "verified",
            "provenance": {"template": template, "parameters": params, "mode": mode,
                           "generator_version":"1.0.0", "parameter_source":"openai" if ai_parameter_proposal else "deterministic"},
        }
        if validate_question(generated):
            return generated
    return None
