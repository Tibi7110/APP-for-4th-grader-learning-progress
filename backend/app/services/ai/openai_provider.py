"""OpenAI Responses API adapter, with no persistent API conversation state."""
import os

from pydantic import ValidationError

from .provider import Provider, ProviderResult


def credentials(settings: dict) -> tuple[str, str]:
    return (
        str(settings.get("api_key") or os.getenv("OPENAI_API_KEY") or "").strip(),
        str(settings.get("model") or os.getenv("OPENAI_MODEL") or "").strip(),
    )


class OpenAIProvider(Provider):
    def invoke(self, *, instructions, context_json, schema, settings, content_parts=None):
        key, model = credentials(settings)
        if not key or not model:
            return ProviderResult(None, status="not_configured")
        # Import lazily so the local curriculum works even without the SDK.
        try:
            from openai import OpenAI, APIConnectionError, APIStatusError, RateLimitError
        except ImportError:
            return ProviderResult(None, status="sdk_unavailable")
        try:
            # Retry and budget accounting are performed outside this adapter.
            with OpenAI(api_key=key, timeout=float(settings.get("timeout", 30)),
                        max_retries=0) as client:
                user_content = ([{"type": "input_text", "text": context_json}, *content_parts]
                                if content_parts else context_json)
                request = {
                    "model": model,
                    "input": [
                        {"role": "system", "content": instructions},
                        {"role": "user", "content": user_content},
                    ],
                    "text_format": schema,
                    "max_output_tokens": int(settings.get("max_output_tokens", 1600)),
                    "store": False,
                }
                if settings.get("reasoning_effort"):
                    request["reasoning"] = {"effort": settings["reasoning_effort"]}
                response = client.responses.parse(**request)
                usage = getattr(response, "usage", None)
                input_tokens = int(getattr(usage, "input_tokens", 0) or 0)
                output_tokens = int(getattr(usage, "output_tokens", 0) or 0)
                value = response.output_parsed
                if response.status != "completed" or value is None:
                    return ProviderResult(None, input_tokens, output_tokens, "refused_or_incomplete")
                validated = schema.model_validate(value)
                return ProviderResult(validated, input_tokens, output_tokens)
        except (APIConnectionError, RateLimitError):
            return ProviderResult(None, status="retryable")
        except APIStatusError as exc:
            status = "retryable" if exc.status_code >= 500 or exc.status_code == 408 else "api_error"
            return ProviderResult(None, status=status)
        except (ValidationError, ValueError, TypeError):
            return ProviderResult(None, status="invalid_response")
        except Exception:
            # SDK refusal/incomplete exceptions and unforeseen provider failures
            # never expose exception details (which may contain request material).
            return ProviderResult(None, status="provider_error")
