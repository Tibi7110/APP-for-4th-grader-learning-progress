"""Task-specific tutor services, no arbitrary actions or session state."""
from .context_builder import build_context
from .response_validator import safe_student_text, validate_tutor_response
from .schemas import (
    ConnectionResponse, ExplanationResponse, HintResponse, MistakeAnalysis, TutorResponse,
)
from .service import invoke_task


def tutor_feedback(context, settings, usage_tracker=None):
    """Return validated personalized feedback, or None for local fallback."""
    try:
        payload = build_context(context)
    except (TypeError, ValueError, KeyError):
        return None
    if payload["attempt"]["local_correct"] is True and payload["attempt"]["reasoning"]["arithmetic_validity"] != "false_equality":
        return None
    response, _ = invoke_task("tutor", payload, TutorResponse, settings, usage_tracker)
    return validate_tutor_response(response, payload) if response else None


def analyze_mistake(context, settings, usage_tracker=None):
    payload = build_context(context)
    response, _ = invoke_task("mistake_analysis", payload, MistakeAnalysis, settings, usage_tracker)
    if response and safe_student_text(response.evidence) and (
            response.clarification is None or safe_student_text(response.clarification)):
        if not payload["attempt"]["answer_detail_available"] and response.confidence == "high":
            return None
        return response.model_dump()
    return None


def alternative_explanation(context, settings, usage_tracker=None):
    payload = build_context(context)
    response, _ = invoke_task("explanation", payload, ExplanationResponse, settings, usage_tracker)
    if response and all(safe_student_text(text) for text in [response.explanation, *response.steps]):
        return response.model_dump()
    return None


def generate_hint(context, settings, usage_tracker=None):
    payload = build_context(context)
    response, _ = invoke_task("hint", payload, HintResponse, settings, usage_tracker)
    if response and safe_student_text(response.hint) and (
            response.clarifying_question is None or safe_student_text(response.clarifying_question)):
        return response.model_dump()
    return None


def test_connection(settings, usage_tracker=None):
    response, status = invoke_task(
        "connection", {"message": "Test tehnic fără date de elev."},
        ConnectionResponse, settings, usage_tracker, enabled_required=False,
    )
    if response and response.available:
        return {"ok": True, "message": "Conexiunea cu serviciul AI funcționează."}
    messages = {
        "not_configured": "Configurează cheia API și identificatorul modelului.",
        "budget_exhausted": "Limita de utilizare AI a fost atinsă.",
        "unsupported_provider": "Furnizorul selectat nu este disponibil.",
        "retryable": "Serviciul AI nu a răspuns în timpul disponibil.",
        "sdk_unavailable": "Biblioteca OpenAI nu este instalată.",
    }
    return {"ok": False, "message": messages.get(status, "Conexiunea AI nu a putut fi verificată.")}


def generic_explanation(exercise, lesson, settings, usage_tracker=None):
    """Reusable explanation using only trusted knowledge-base material.

    This entry point accepts no attempt or history. Student-specific tutor
    responses are never cached across learners.
    """
    import hashlib
    import json
    from .openai_provider import credentials
    from .prompts import PROMPT_VERSION
    from .service import is_enabled
    from .usage_tracker import UsageTracker
    if not is_enabled(settings):
        return None
    try:
        payload = build_context({"exercise":exercise, "lesson":lesson})
        payload.pop("attempt", None)
        payload.pop("learning", None)
        key = hashlib.sha256(json.dumps({
            "payload":payload, "model":credentials(settings)[1], "version":PROMPT_VERSION,
            "variant":settings.get("prompt_variant","few_shot"),
            "effort":settings.get("reasoning_effort",""),
        }, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
        tracker = usage_tracker or UsageTracker(settings.get("db_path"))
        cached = tracker.get_cached_explanation(key)
        if cached is not None:
            response = ExplanationResponse.model_validate(cached)
        else:
            response, _ = invoke_task("explanation", payload, ExplanationResponse, settings, tracker)
        if response and not all(safe_student_text(text) for text in
                                [response.explanation, *response.steps, *(response.visual_aid.labels if response.visual_aid else [])]):
            return None
        if response:
            result = response.model_dump()
            if cached is None:
                tracker.cache_explanation(key, result)
            return result
    except (ValueError, TypeError, OSError):
        return None
    return None
