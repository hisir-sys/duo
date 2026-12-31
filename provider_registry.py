"""Provider connection registry for DuoAI Studio.

All providers use official APIs. Gemini, Mistral, Groq, OpenRouter and
Cerebras expose OpenAI-compatible endpoints; Claude uses the Anthropic SDK.
"""
from dataclasses import dataclass
from typing import Mapping
from types import MappingProxyType


class ProviderResponseLimitError(ValueError):
    """Raised when a provider response exceeds a local safety limit."""


@dataclass(frozen=True)
class ProviderSpec:
    key_name: str
    env_name: str
    default_model: str
    models: tuple[str, ...]
    base_url: str | None = None
    kind: str = "openai"
    headers: tuple[tuple[str, str], ...] = ()


def is_valid_model_id(value: object) -> bool:
    """Return whether a provider model identifier is safe to persist and send."""
    import re

    if not isinstance(value, str) or not 1 <= len(value) <= 200:
        return False
    if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:/-]*", value) is None:
        return False
    # Provider namespaces use single slashes (for example, "meta-llama/model").
    # Reject empty or traversal-like namespace segments before persisting an ID.
    if "//" in value or value.endswith(("/", ":")):
        return False
    if any(segment in {".", ".."} for segment in value.split("/")):
        return False
    return True


PROVIDERS: Mapping[str, ProviderSpec] = MappingProxyType({
    "claude": ProviderSpec(
        "claude", "ANTHROPIC_API_KEY", "claude-sonnet-5-5",
        ("claude-sonnet-5-5", "claude-opus-5-5", "claude-haiku-5-5"),
        kind="anthropic",
    ),
    "chatgpt": ProviderSpec(
        "openai", "OPENAI_API_KEY", "gpt-4o",
        ("gpt-4o", "gpt-4o-mini", "o3"),
    ),
    "gemini": ProviderSpec(
        "gemini", "GEMINI_API_KEY", "gemini-2.5-flash",
        ("gemini-2.5-flash", "gemini-2.5-pro"),
        "https://generativelanguage.googleapis.com/v1beta/openai/",
    ),
    "mistral": ProviderSpec(
        "mistral", "MISTRAL_API_KEY", "mistral-small-latest",
        ("mistral-small-latest", "mistral-large-latest", "codestral-latest"),
        "https://api.mistral.ai/v1",
    ),
    "groq": ProviderSpec(
        "groq", "GROQ_API_KEY", "llama-3.3-70b-versatile",
        ("llama-3.3-70b-versatile", "openai/gpt-oss-120b"),
        "https://api.groq.com/openai/v1",
    ),
    "openrouter": ProviderSpec(
        "openrouter", "OPENROUTER_API_KEY", "openrouter/free",
        ("openrouter/free",),
        "https://openrouter.ai/api/v1",
        headers=(("X-Title", "DuoAI Studio"),),
    ),
    "cerebras": ProviderSpec(
        "cerebras", "CEREBRAS_API_KEY", "llama3.1-8b",
        ("llama3.1-8b", "llama-3.3-70b"),
        "https://api.cerebras.ai/v1",
    ),
})


def get_spec(provider: str) -> ProviderSpec:
    if not isinstance(provider, str) or not provider.strip():
        raise ValueError("Unsupported AI provider: " + repr(provider))
    provider = provider.strip().lower()
    try:
        return PROVIDERS[provider]
    except KeyError as exc:
        raise ValueError(f"Unsupported AI provider: {provider}") from exc


def create_client(provider: str, api_key: str, *, timeout: int = 120, max_retries: int = 2):
    """Create an SDK client without making a network request."""
    if not isinstance(api_key, str) or not api_key.strip():
        raise ValueError("A non-empty API key is required.")
    if len(api_key.strip()) > 4096:
        raise ValueError("API keys are limited to 4,096 characters.")
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not 1 <= timeout <= 600:
        raise ValueError("Provider timeout must be between 1 and 600 seconds.")
    if isinstance(max_retries, bool) or not isinstance(max_retries, int) or not 0 <= max_retries <= 5:
        raise ValueError("Provider retries must be an integer between 0 and 5.")
    spec = get_spec(provider)
    if spec.kind == "anthropic":
        import anthropic
        return anthropic.Anthropic(
            api_key=api_key.strip(), timeout=timeout, max_retries=max_retries
        )

    from openai import OpenAI
    options = {
        "api_key": api_key.strip(),
        "timeout": timeout,
        "max_retries": max_retries,
    }
    if spec.base_url:
        options["base_url"] = spec.base_url
    if spec.headers:
        options["default_headers"] = dict(spec.headers)
    return OpenAI(**options)


def list_models(provider: str, client, *, fallback: bool = True) -> list[str]:
    """List validated provider models; use known defaults only when allowed."""
    spec = get_spec(provider)
    provider = provider.strip().lower()
    try:
        response = client.models.list()
        data = getattr(response, "data", None)
        if not isinstance(data, (list, tuple)):
            raise ValueError("Provider returned an invalid model-list response.")
        if len(data) > 5000:
            raise ProviderResponseLimitError("Provider returned too many models.")
        models = []
        for item in data:
            raw_id = getattr(item, "id", None)
            if not isinstance(raw_id, str):
                continue
            model_id = raw_id.strip()
            if is_valid_model_id(model_id):
                models.append(model_id)
        if provider == "chatgpt":
            models = [
                model for model in models
                if model.startswith(("gpt-", "o1", "o3", "o4"))
                and not any(
                    excluded in model
                    for excluded in ("audio", "realtime", "embedding", "moderation", "whisper")
                )
            ]
        if models:
            return sorted(set(models))
    except ProviderResponseLimitError:
        raise
    except Exception:
        if not fallback:
            raise
    if fallback:
        return list(spec.models)
    return []
