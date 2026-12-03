"""Catalogue of the language-model providers Ostade can use.

This module is the single source of truth for both the request shaping in
``engine.py`` and the settings screen in the web UI. Adding a provider means
adding one entry to ``PROVIDERS``; nothing else in the code needs to change.

Resolution order for a request (highest priority first):

1. the signed-in member's own choice saved in ``agent_settings``;
2. the operator-wide ``AGENT_LLM_PROVIDER`` / ``AGENT_*`` environment values;
3. the bundled, on-device ``local`` model.

A provider entry only declares *how* to talk to the API — ``kind`` is one of
``openai`` (any OpenAI-compatible ``/chat/completions``), ``gemini``
(``generateContent``) or ``claude`` (``/v1/messages``).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from app.core.config import settings

# ---------------------------------------------------------------------------
# Catalogue
# ---------------------------------------------------------------------------
# ``models`` is only a convenience list for the settings dropdown; every
# provider also accepts a free-text model because vendors ship new names faster
# than this file will be updated.

PROVIDERS: Dict[str, Dict[str, Any]] = {
    "local": {
        "label": "Ostade Core (on-device)",
        # User-facing name only: the bundled weights stay qwen3-4b so existing
        # installs and the llama.cpp launch arguments keep working.
        "display_model": "Ostade Core 4B",
        "kind": "openai",
        "base_url": "",
        "default_model": "qwen3-4b-instruct-2507",
        "models": ["qwen3-4b-instruct-2507", "qwen3-8b", "qwen2.5-7b-instruct"],
        "requires_key": False,
        "local": True,
        "group": "device",
        "docs": "",
        "hint": "The bundled Ostade Core model. Runs on this device, no key, no internet.",
    },
    "openai": {
        "label": "OpenAI",
        "kind": "openai",
        "base_url": "https://api.openai.com/v1",
        "default_model": "gpt-4o-mini",
        "models": ["gpt-4o-mini", "gpt-4o", "gpt-4.1-mini", "gpt-4.1", "o4-mini"],
        "requires_key": True,
        "local": False,
        "group": "cloud",
        "docs": "https://platform.openai.com/api-keys",
        "hint": "Create a key in the OpenAI dashboard.",
    },
    "gemini": {
        "label": "Google Gemini",
        "kind": "gemini",
        "base_url": "https://generativelanguage.googleapis.com/v1beta",
        "default_model": "gemini-2.5-flash",
        "models": ["gemini-2.5-flash", "gemini-2.5-pro", "gemini-2.0-flash"],
        "requires_key": True,
        "local": False,
        "group": "cloud",
        "docs": "https://aistudio.google.com/app/apikey",
        "hint": "Create a key in Google AI Studio.",
    },
    "claude": {
        "label": "Anthropic Claude",
        "kind": "claude",
        "base_url": "https://api.anthropic.com",
        "default_model": "claude-sonnet-4-5",
        "models": ["claude-sonnet-4-5", "claude-opus-4-1", "claude-haiku-4-5", "claude-3-5-haiku-latest"],
        "requires_key": True,
        "local": False,
        "group": "cloud",
        "docs": "https://console.anthropic.com/settings/keys",
        "hint": "Create a key in the Anthropic Console.",
    },
    "grok": {
        "label": "xAI Grok",
        "kind": "openai",
        "base_url": "https://api.x.ai/v1",
        "default_model": "grok-3-mini",
        "models": ["grok-3-mini", "grok-3", "grok-4"],
        "requires_key": True,
        "local": False,
        "group": "cloud",
        "docs": "https://console.x.ai/",
        "hint": "Create a key in the xAI console. Keys start with xai-.",
        "key_prefixes": ["xai-"],
    },
    "deepseek": {
        "label": "DeepSeek",
        "kind": "openai",
        "base_url": "https://api.deepseek.com",
        "default_model": "deepseek-chat",
        "models": ["deepseek-chat", "deepseek-reasoner"],
        "requires_key": True,
        "local": False,
        "group": "cloud",
        "docs": "https://platform.deepseek.com/api_keys",
        "hint": "Create a key on the DeepSeek platform.",
    },
    "kimi": {
        "label": "Kimi (Moonshot)",
        "kind": "openai",
        "base_url": "https://api.moonshot.cn/v1",
        "default_model": "moonshot-v1-8k",
        "models": ["moonshot-v1-8k", "moonshot-v1-32k", "kimi-k2-0905-preview"],
        "requires_key": True,
        "local": False,
        "group": "cloud",
        "docs": "https://platform.moonshot.cn/console/api-keys",
        "hint": "Create a key on the Moonshot platform.",
    },
    "glm": {
        "label": "Z.ai GLM",
        "kind": "openai",
        "base_url": "https://open.bigmodel.cn/api/paas/v4",
        "default_model": "glm-4.5-flash",
        "models": ["glm-4.5-flash", "glm-4.5", "glm-4-plus"],
        "requires_key": True,
        "local": False,
        "group": "cloud",
        "docs": "https://open.bigmodel.cn/usercenter/apikeys",
        "hint": "Create a key in the BigModel console.",
    },
    "openrouter": {
        "label": "OpenRouter",
        "kind": "openai",
        "base_url": "https://openrouter.ai/api/v1",
        "default_model": "openai/gpt-4o-mini",
        "models": [
            "openai/gpt-4o-mini",
            "anthropic/claude-sonnet-4",
            "google/gemini-2.5-flash",
            "deepseek/deepseek-chat",
            "meta-llama/llama-3.3-70b-instruct",
        ],
        "requires_key": True,
        "local": False,
        "group": "cloud",
        "docs": "https://openrouter.ai/keys",
        "hint": "One key for many models; use the full vendor/model id.",
    },
    "mistral": {
        "label": "Mistral AI",
        "kind": "openai",
        "base_url": "https://api.mistral.ai/v1",
        "default_model": "mistral-small-latest",
        "models": ["mistral-small-latest", "mistral-medium-latest", "mistral-large-latest"],
        "requires_key": True,
        "local": False,
        "group": "cloud",
        "docs": "https://console.mistral.ai/api-keys/",
        "hint": "Create a key in the Mistral console.",
    },
    "qwen": {
        "label": "Qwen (Alibaba Cloud)",
        "kind": "openai",
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "default_model": "qwen-plus",
        "models": ["qwen-plus", "qwen-max", "qwen-turbo"],
        "requires_key": True,
        "local": False,
        "group": "cloud",
        "docs": "https://bailian.console.aliyun.com/",
        "hint": "Create a DashScope key in the Alibaba Cloud console.",
    },
    "groq": {
        "label": "Groq",
        "kind": "openai",
        "base_url": "https://api.groq.com/openai/v1",
        "default_model": "qwen/qwen3.8-27b",
        "models": [
            "qwen/qwen3.8-27b",
            "openai/gpt-oss-120b",
            "openai/gpt-oss-20b",
            "allam-2-7b",
        ],
        "requires_key": True,
        "local": False,
        "group": "cloud",
        "docs": "https://console.groq.com/keys",
        "hint": "Very fast inference; create a key in the Groq console. Keys start with gsk_.",
        "key_prefixes": ["gsk_"],
    },
    "together": {
        "label": "Together AI",
        "kind": "openai",
        "base_url": "https://api.together.xyz/v1",
        "default_model": "meta-llama/Llama-3.3-70B-Instruct-Turbo",
        "models": [
            "meta-llama/Llama-3.3-70B-Instruct-Turbo",
            "Qwen/Qwen2.5-72B-Instruct-Turbo",
            "mistralai/Mixtral-8x7B-Instruct-v0.1",
        ],
        "requires_key": True,
        "local": False,
        "group": "cloud",
        "docs": "https://api.together.xyz/settings/api-keys",
        "hint": "Create a key on Together AI.",
    },
    "perplexity": {
        "label": "Perplexity",
        "kind": "openai",
        "base_url": "https://api.perplexity.ai",
        "default_model": "sonar",
        "models": ["sonar", "sonar-pro", "sonar-reasoning"],
        "requires_key": True,
        "local": False,
        "group": "cloud",
        "docs": "https://www.perplexity.ai/settings/api",
        "hint": "Answers with built-in web search.",
    },
    "ollama": {
        "label": "Ollama (this computer)",
        "kind": "openai",
        "base_url": "http://localhost:11434/v1",
        "default_model": "llama3.2",
        "models": ["llama3.2", "qwen2.5", "mistral", "gemma2", "deepseek-r1", "phi4"],
        "requires_key": False,
        "local": True,
        "group": "device",
        "docs": "https://ollama.com/download",
        "hint": "Install Ollama, run `ollama serve`, then pull a model. No API key needed.",
    },
    "lmstudio": {
        "label": "LM Studio (this computer)",
        "kind": "openai",
        "base_url": "http://localhost:1234/v1",
        "default_model": "local-model",
        "models": ["local-model", "qwen2.5-7b-instruct", "llama-3.1-8b-instruct", "mistral-7b-instruct"],
        "requires_key": False,
        "local": True,
        "group": "device",
        "docs": "https://lmstudio.ai/",
        "hint": "In LM Studio open Developer, start the server, then press Detect models.",
    },
    "llamacpp": {
        "label": "llama.cpp server (this computer)",
        "kind": "openai",
        "base_url": "http://localhost:8080/v1",
        "default_model": "local-model",
        "models": ["local-model"],
        "requires_key": False,
        "local": True,
        "group": "device",
        "docs": "https://github.com/ggml-org/llama.cpp",
        "hint": "Run `llama-server -m your-model.gguf --port 8080`, then Detect models.",
    },
    "vllm": {
        "label": "vLLM (this computer)",
        "kind": "openai",
        "base_url": "http://localhost:8000/v1",
        "default_model": "local-model",
        "models": ["local-model"],
        "requires_key": False,
        "local": True,
        "group": "device",
        "docs": "https://docs.vllm.ai/",
        "hint": "Start `vllm serve <model>`; the OpenAI server listens on port 8000.",
    },
    "jan": {
        "label": "Jan (this computer)",
        "kind": "openai",
        "base_url": "http://localhost:1337/v1",
        "default_model": "local-model",
        "models": ["local-model"],
        "requires_key": False,
        "local": True,
        "group": "device",
        "docs": "https://jan.ai/",
        "hint": "In Jan enable the local API server on port 1337, then Detect models.",
    },
    "koboldcpp": {
        "label": "KoboldCpp (this computer)",
        "kind": "openai",
        "base_url": "http://localhost:5001/v1",
        "default_model": "local-model",
        "models": ["local-model"],
        "requires_key": False,
        "local": True,
        "group": "device",
        "docs": "https://github.com/LostRuins/koboldcpp",
        "hint": "Start KoboldCpp with the OpenAI-compatible API enabled, then Detect models.",
    },
    "custom": {
        "label": "Custom OpenAI-compatible",
        "kind": "openai",
        "base_url": "",
        "default_model": "",
        "models": [],
        "requires_key": False,
        "local": False,
        "group": "cloud",
        "docs": "",
        "hint": "Any endpoint that speaks /chat/completions, local or hosted.",
    },
}


@dataclass(frozen=True)
class ProviderConfig:
    """Everything needed to make one request to a provider."""

    provider: str
    kind: str
    base_url: str
    api_key: str
    model: str
    label: str
    requires_key: bool
    local: bool
    group: str = "cloud"
    display_model: str = ""

    @property
    def model_label(self) -> str:
        """The name a member should see for the active model."""
        return self.display_model or self.model

    @property
    def ready(self) -> bool:
        if not self.base_url:
            return False
        if not self.model:
            return False
        if self.requires_key and not self.api_key:
            return False
        return True


def _setting(name: str, default: str = "") -> str:
    value = getattr(settings, name, default)
    return str(value if value not in (None, "") else default).strip()


def _clean(value: Any) -> str:
    return str(value or "").strip()


# Unambiguous key prefixes, used to route a pasted key to the service it
# actually belongs to. xAI keys start with ``xai-`` while Groq keys start with
# ``gsk_``; members frequently paste a Groq key into the xAI field, which the
# vendor then rejects with a bare HTTP 400.
KEY_PREFIX_PROVIDERS: Dict[str, str] = {
    "gsk_": "groq",
    "xai-": "grok",
    "sk-ant-": "claude",
    "sk-or-": "openrouter",
    "AIza": "gemini",
}


def provider_for_key(key: str) -> str:
    """Best guess at the catalogue provider a raw API key belongs to."""
    value = _clean(key)
    if not value:
        return ""
    for prefix, provider in KEY_PREFIX_PROVIDERS.items():
        if value.startswith(prefix):
            return provider
    return ""


def _key_for(provider: str, override: Dict[str, Any]) -> str:
    """The key that would be sent to ``provider`` for this request."""
    if provider == "local":
        return _clean(override.get("api_key")) or _setting("AGENT_LLM_API_KEY")
    return _clean(override.get("api_key")) or _setting(f"AGENT_{provider.upper()}_API_KEY")



def catalog() -> List[Dict[str, Any]]:
    """Serialisable catalogue for the settings screen."""
    items: List[Dict[str, Any]] = []
    for provider_id, meta in PROVIDERS.items():
        items.append(
            {
                "id": provider_id,
                "label": meta["label"],
                "kind": meta["kind"],
                "default_base_url": meta.get("base_url") or "",
                "default_model": meta.get("default_model") or "",
                "models": list(meta.get("models") or []),
                "requires_key": bool(meta.get("requires_key")),
                "local": bool(meta.get("local")),
                "group": str(meta.get("group") or ("device" if meta.get("local") else "cloud")),
                "display_model": str(meta.get("display_model") or ""),
                "docs": meta.get("docs") or "",
                "hint": meta.get("hint") or "",
            }
        )
    return items


def provider_ids() -> List[str]:
    return list(PROVIDERS.keys())


def resolve_provider(override: Optional[Dict[str, Any]] = None) -> ProviderConfig:
    """Resolve the provider for one request.

    ``override`` is a member's saved row (``provider``, ``api_key``,
    ``base_url``, ``model``). Empty values fall back to the server defaults,
    which keeps a partial override useful.
    """
    override = override or {}
    provider = _clean(override.get("provider")).lower()
    if not provider:
        provider = (settings.AGENT_LLM_PROVIDER or "local").strip().lower()
    if provider not in PROVIDERS:
        provider = "local"

    # Route a key that clearly belongs to another hosted vendor. This is the
    # difference between a useful answer and "HTTP 400" when, for example, a
    # Groq key (gsk_...) was saved in the xAI field.
    routed = ""
    if provider != "local":
        detected = provider_for_key(_key_for(provider, override))
        if detected and detected != provider and detected in PROVIDERS:
            routed = provider
            provider = detected
    meta = PROVIDERS[provider]

    if provider == "local":
        base = _clean(override.get("base_url")) or _setting("AGENT_LLM_BASE_URL")
        key = _clean(override.get("api_key")) or _setting("AGENT_LLM_API_KEY")
        model = (
            _clean(override.get("model"))
            or _setting("AGENT_LLM_MODEL", meta.get("default_model") or "")
            or str(meta.get("default_model") or "")
        )
        return ProviderConfig(
            provider=provider,
            kind=str(meta["kind"]),
            base_url=base,
            api_key=key,
            model=model,
            label=str(meta["label"]),
            requires_key=False,
            local=True,
            group=str(meta.get("group") or "device"),
            display_model=str(meta.get("display_model") or ""),
        )

    prefix = f"AGENT_{provider.upper()}"
    if routed:
        # The saved base URL and model describe the *other* vendor, so they
        # cannot be reused. Keep a model that the new provider actually lists.
        saved_model = _clean(override.get("model"))
        model = saved_model if saved_model in (meta.get("models") or []) else str(meta.get("default_model") or "")
        base = str(meta.get("base_url") or "")
    else:
        base = (
            _clean(override.get("base_url"))
            or _setting(f"{prefix}_BASE_URL", str(meta.get("base_url") or ""))
            or str(meta.get("base_url") or "")
        )
        model = (
            _clean(override.get("model"))
            or _setting(f"{prefix}_MODEL")
            or str(meta.get("default_model") or "")
        )
    key = _key_for(provider, override)
    if routed and key:
        # A key was saved for the requested provider only; do not silently
        # borrow another vendor's server key after the switch.
        key = _clean(override.get("api_key")) or key
    return ProviderConfig(
        provider=provider,
        kind=str(meta["kind"]),
        base_url=base,
        api_key=key,
        model=model,
        label=str(meta["label"]),
        requires_key=bool(meta.get("requires_key")),
        local=bool(meta.get("local")),
        group=str(meta.get("group") or ("device" if meta.get("local") else "cloud")),
        display_model=str(meta.get("display_model") or ""),
    )


def display_name_for(provider: str, model: str = "") -> str:
    """Human name for the active model, e.g. "Ostade Core 4B"."""
    meta = PROVIDERS.get(str(provider or "").lower()) or {}
    display = str(meta.get("display_model") or "").strip()
    if display:
        return display
    return str(model or meta.get("default_model") or "").strip()
