import sys
from types import SimpleNamespace

import pytest

import provider_registry as registry


@pytest.mark.parametrize(
    ("provider", "base_url"),
    [
        ("gemini", "https://generativelanguage.googleapis.com/v1beta/openai/"),
        ("mistral", "https://api.mistral.ai/v1"),
        ("groq", "https://api.groq.com/openai/v1"),
        ("openrouter", "https://openrouter.ai/api/v1"),
        ("cerebras", "https://api.cerebras.ai/v1"),
    ],
)
def test_openai_compatible_provider_uses_official_endpoint(provider, base_url, monkeypatch):
    captured = {}

    class FakeOpenAI:
        def __init__(self, **kwargs):
            captured.update(kwargs)

    monkeypatch.setitem(sys.modules, "openai", SimpleNamespace(OpenAI=FakeOpenAI))
    client = registry.create_client(provider, "test-key")
    assert isinstance(client, FakeOpenAI)
    assert captured["base_url"] == base_url
    assert captured["api_key"] == "test-key"
    assert captured["timeout"] == 120
    assert captured["max_retries"] == 2


@pytest.mark.parametrize("timeout", [0, -1, 0.5, 601, True, "120"])
def test_client_rejects_invalid_timeouts(timeout):
    with pytest.raises(ValueError, match="timeout"):
        registry.create_client("gemini", "test-key", timeout=timeout)


@pytest.mark.parametrize("retries", [-1, 6, True, 1.5])
def test_client_rejects_invalid_retry_counts(retries):
    with pytest.raises(ValueError, match="retries"):
        registry.create_client("gemini", "test-key", max_retries=retries)


def test_openrouter_sets_app_identification_header(monkeypatch):
    captured = {}

    class FakeOpenAI:
        def __init__(self, **kwargs):
            captured.update(kwargs)

    monkeypatch.setitem(sys.modules, "openai", SimpleNamespace(OpenAI=FakeOpenAI))
    registry.create_client("openrouter", "test-key")
    assert captured["default_headers"] == {"X-Title": "DuoAI Studio"}


def test_claude_uses_anthropic_sdk(monkeypatch):
    captured = {}

    class FakeAnthropic:
        def __init__(self, **kwargs):
            captured.update(kwargs)

    monkeypatch.setitem(sys.modules, "anthropic", SimpleNamespace(Anthropic=FakeAnthropic))
    registry.create_client("claude", "test-key")
    assert captured["api_key"] == "test-key"
    assert captured["timeout"] == 120


def test_provider_registry_is_immutable():
    with pytest.raises(TypeError):
        registry.PROVIDERS["new-provider"] = registry.get_spec("gemini")


def test_unknown_provider_is_rejected():
    with pytest.raises(ValueError, match="Unsupported"):
        registry.get_spec("unknown")


@pytest.mark.parametrize("provider", [None, [], {}, 7, "  "])
def test_provider_lookup_rejects_invalid_identifier_types(provider):
    with pytest.raises(ValueError, match="Unsupported AI provider"):
        registry.get_spec(provider)


def test_oversized_api_key_is_rejected_before_client_creation():
    with pytest.raises(ValueError, match="4,096"):
        registry.create_client("gemini", "x" * 4097)


def test_empty_api_key_is_rejected():
    with pytest.raises(ValueError, match="API key"):
        registry.create_client("gemini", "  ")


def test_model_listing_uses_provider_defaults_on_non_strict_failure():
    class BrokenModels:
        def list(self):
            raise RuntimeError("offline")

    client = SimpleNamespace(models=BrokenModels())
    assert registry.list_models("gemini", client) == list(
        registry.get_spec("gemini").models
    )


def test_model_listing_ignores_invalid_model_identifiers():
    client = SimpleNamespace(models=SimpleNamespace(list=lambda: SimpleNamespace(data=[
        SimpleNamespace(id=" model-b "), SimpleNamespace(id=""), SimpleNamespace(id=None),
        SimpleNamespace(id=123), SimpleNamespace(id="model-a"),
    ])))
    assert registry.list_models("mistral", client) == ["model-a", "model-b"]


def test_model_listing_can_raise_for_connection_test():
    class BrokenModels:
        def list(self):
            raise RuntimeError("unauthorized")

    client = SimpleNamespace(models=BrokenModels())
    with pytest.raises(RuntimeError, match="unauthorized"):
        registry.list_models("groq", client, fallback=False)


def test_model_listing_falls_back_when_provider_returns_no_models():
    client = SimpleNamespace(models=SimpleNamespace(list=lambda: SimpleNamespace(data=[])))
    assert registry.list_models("gemini", client) == list(registry.get_spec("gemini").models)


def test_strict_model_listing_returns_empty_for_empty_provider_response():
    client = SimpleNamespace(models=SimpleNamespace(list=lambda: SimpleNamespace(data=[])))
    assert registry.list_models("gemini", client, fallback=False) == []


def test_model_listing_deduplicates_and_sorts_provider_ids():
    client = SimpleNamespace(models=SimpleNamespace(list=lambda: SimpleNamespace(data=[
        SimpleNamespace(id="model-b"), SimpleNamespace(id="model-a"),
        SimpleNamespace(id="model-b"), SimpleNamespace(id="model-a"),
    ])))
    assert registry.list_models("mistral", client) == ["model-a", "model-b"]


def test_model_listing_rejects_response_without_data_when_strict():
    client = SimpleNamespace(models=SimpleNamespace(list=lambda: SimpleNamespace()))
    with pytest.raises(ValueError, match="invalid model-list response"):
        registry.list_models("gemini", client, fallback=False)


def test_model_listing_returns_provider_models():
    client = SimpleNamespace(
        models=SimpleNamespace(
            list=lambda: SimpleNamespace(data=[
                SimpleNamespace(id="model-z"),
                SimpleNamespace(id="model-a"),
            ])
        )
    )
    assert registry.list_models("mistral", client) == ["model-a", "model-z"]


@pytest.mark.parametrize("model_id", ["", " model ", "bad model", "model\nname", "../model", "provider/../model", "provider/./model", "provider//model", "provider/model/", "provider:", "x" * 201, None, 7])
def test_model_identifier_validator_rejects_unsafe_values(model_id):
    assert registry.is_valid_model_id(model_id) is False


@pytest.mark.parametrize("model_id", ["gpt-4o", "claude/sonnet-5", "meta-llama/Llama-3.3-70B-Instruct", "provider:model.v2"])
def test_model_identifier_validator_accepts_provider_ids(model_id):
    assert registry.is_valid_model_id(model_id) is True


def test_model_listing_rejects_oversized_provider_response_without_fallback():
    data = [SimpleNamespace(id=f"model-{index}") for index in range(5001)]
    client = SimpleNamespace(models=SimpleNamespace(
        list=lambda: SimpleNamespace(data=data)
    ))
    with pytest.raises(ValueError, match="too many models"):
        registry.list_models("gemini", client, fallback=False)


@pytest.mark.parametrize("data", [None, "not-a-list", {"id": "model-a"}])
def test_model_listing_rejects_malformed_provider_data(data):
    client = SimpleNamespace(models=SimpleNamespace(
        list=lambda: SimpleNamespace(data=data)
    ))
    with pytest.raises(ValueError, match="invalid model-list response"):
        registry.list_models("gemini", client, fallback=False)


def test_model_listing_uses_defaults_for_malformed_response_when_allowed():
    client = SimpleNamespace(models=SimpleNamespace(
        list=lambda: SimpleNamespace(data={"unexpected": "shape"})
    ))
    assert registry.list_models("gemini", client) == list(
        registry.get_spec("gemini").models
    )

def test_chatgpt_model_listing_excludes_non_chat_models():
    client = SimpleNamespace(models=SimpleNamespace(list=lambda: SimpleNamespace(data=[
        SimpleNamespace(id="gpt-4o"),
        SimpleNamespace(id="gpt-4o-audio-preview"),
        SimpleNamespace(id="gpt-4o-realtime-preview"),
        SimpleNamespace(id="o3"),
        SimpleNamespace(id="text-embedding-3-small"),
        SimpleNamespace(id="whisper-1"),
        SimpleNamespace(id="omni-moderation-latest"),
    ])))
    assert registry.list_models("chatgpt", client) == ["gpt-4o", "o3"]


def test_chatgpt_model_listing_falls_back_when_only_non_chat_models_are_returned():
    client = SimpleNamespace(models=SimpleNamespace(list=lambda: SimpleNamespace(data=[
        SimpleNamespace(id="gpt-4o-audio-preview"),
        SimpleNamespace(id="text-embedding-3-small"),
    ])))
    assert registry.list_models("chatgpt", client) == list(
        registry.get_spec("chatgpt").models
    )


def test_model_listing_does_not_accept_model_ids_with_control_characters():
    client = SimpleNamespace(models=SimpleNamespace(list=lambda: SimpleNamespace(data=[
        SimpleNamespace(id="model-good"),
        SimpleNamespace(id="model\tbad"),
        SimpleNamespace(id="model\rbad"),
    ])))
    assert registry.list_models("mistral", client) == ["model-good"]


def test_model_listing_strict_mode_preserves_provider_model_filtering():
    client = SimpleNamespace(models=SimpleNamespace(list=lambda: SimpleNamespace(data=[
        SimpleNamespace(id="gpt-4o"),
        SimpleNamespace(id="gpt-4o-realtime-preview"),
    ])))
    assert registry.list_models("chatgpt", client, fallback=False) == ["gpt-4o"]

@pytest.mark.parametrize("timeout", [1, 600])
@pytest.mark.parametrize("retries", [0, 5])
def test_client_accepts_documented_timeout_and_retry_boundaries(timeout, retries, monkeypatch):
    captured = {}

    class FakeOpenAI:
        def __init__(self, **kwargs):
            captured.update(kwargs)

    monkeypatch.setitem(sys.modules, "openai", SimpleNamespace(OpenAI=FakeOpenAI))
    registry.create_client(
        "gemini", "  boundary-key  ", timeout=timeout, max_retries=retries
    )
    assert captured["api_key"] == "boundary-key"
    assert captured["timeout"] == timeout
    assert captured["max_retries"] == retries


def test_provider_lookup_normalizes_case_and_surrounding_whitespace():
    assert registry.get_spec("  GeMiNi  ") is registry.get_spec("gemini")

def test_chatgpt_model_filter_is_applied_after_provider_name_normalization():
    client = SimpleNamespace(models=SimpleNamespace(list=lambda: SimpleNamespace(data=[
        SimpleNamespace(id="gpt-4o"),
        SimpleNamespace(id="omni-moderation-latest"),
        SimpleNamespace(id="text-embedding-3-small"),
    ])))
    assert registry.list_models("  CHATGPT  ", client) == ["gpt-4o"]



def test_model_listing_never_falls_back_for_oversized_provider_response():
    data = [SimpleNamespace(id=f"model-{index}") for index in range(5001)]
    client = SimpleNamespace(models=SimpleNamespace(
        list=lambda: SimpleNamespace(data=data)
    ))
    with pytest.raises(registry.ProviderResponseLimitError, match="too many models"):
        registry.list_models("gemini", client, fallback=True)
