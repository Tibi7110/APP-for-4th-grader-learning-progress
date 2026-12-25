"""Common controlled model invocation, quotas and failure fallback."""
import json
import os

from .openai_provider import credentials
from .prompts import PROMPT_VERSION, instructions_for
from .provider import select_provider
from .usage_tracker import UsageTracker


def is_enabled(settings, key="enabled", env="AI_TUTOR_ENABLED", default=True):
    value = settings.get(key, os.getenv(env, str(default)))
    return value is True or str(value).strip().lower() in {"true", "1", "yes", "on"}


def invoke_task(task, context, schema, settings, usage_tracker=None, *, enabled_required=True,
                content_parts=None, additional_input_tokens=0):
    if enabled_required and not is_enabled(settings):
        return None, "disabled"
    key, model = credentials(settings)
    if not key or not model:
        return None, "not_configured"
    provider = select_provider(settings)
    if provider is None:
        return None, "unsupported_provider"
    try:
        tracker = usage_tracker or UsageTracker(settings.get("db_path"))
        prompt = instructions_for(task, context, settings.get("prompt_variant", "few_shot"))
        payload = json.dumps(context, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        # UTF-8 bytes + fixed overhead is deliberately conservative for an
        # estimated cap. The actual usage from the API is recorded afterward.
        estimated_tokens = len((prompt + payload).encode("utf-8")) + 80 + additional_input_tokens
        max_output = min(16_384, max(128, int(settings.get("max_output_tokens", 1600))))
        retries = min(5, max(0, int(settings.get("max_retries", 1))))
        effective_settings = {**settings, "max_output_tokens": max_output}
        for _ in range(retries + 1):
            reservation = tracker.reserve(
                effective_settings, task, estimated_tokens, max_output,
                model, PROMPT_VERSION + "/" + settings.get("prompt_variant", "few_shot"),
            )
            if reservation is None:
                return None, "budget_exhausted"
            attachments = {"content_parts": content_parts} if content_parts else {}
            result = provider.invoke(instructions=prompt, context_json=payload,
                                     schema=schema, settings=effective_settings, **attachments)
            tracker.complete(reservation, result.input_tokens, result.output_tokens,
                             result.status)
            if result.value is not None:
                return result.value, result.status
            if result.status != "retryable":
                return None, result.status
        return None, "retryable"
    except Exception:
        # Keep progress independent of API/SQLite/config failure. No raw
        # provider exception or payload is written to application logs.
        return None, "service_unavailable"
