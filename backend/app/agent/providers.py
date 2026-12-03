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
        "default_model": "gpt-6-luna",
        "models": [
            "gpt-6-luna",
            "gpt-6.2-sol",
            "gpt-6.2-astra",
            "gpt-6.1-terra",
            "gpt-5.4-mini",
        ],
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
        "default_model": "gemini-4-hydrogen",
        "models": [
            "gemini-4-hydrogen",
            "gemini-4-neon",
            "gemini-4-carbon",
            "gemini-3.8-flash",
            "gemini-3.5-flash-lite",
        ],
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
        "default_model": "claude-sonnet-5-5",
        "models": [
            "claude-sonnet-5-5",
            "claude-opus-5-5",
            "claude-haiku-5-5",
            "claude-fable-5-2",
        ],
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
        "default_model": "grok-4.7",
        "models": [
            "grok-4.7",
            "grok-4.6",
            "grok-4.5",
            "grok-4.3",
            "grok-4.20-0309-reasoning",
        ],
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
        "default_model": "deepseek-flash",
        "models": ["deepseek-flash", "deepseek-v4-pro", "deepseek-chat", "deepseek-reasoner"],
        "requires_key": True,
        "local": False,
        "group": "cloud",
        "docs": "https://platform.deepseek.com/api_keys",
        "hint": "Create a key on the DeepSeek platform.",
    },
    "kimi": {
        "label": "Kimi (Moonshot)",
        "kind": "openai",
        "base_url": "https://api.moonshot.ai/v1",
        "default_model": "kimi-k3.1-pro",
        "models": ["kimi-k3.1-pro", "kimi-k3", "kimi-k2-0905-preview"],
        "requires_key": True,
        "local": False,
        "group": "cloud",
        "docs": "https://platform.moonshot.ai/console/api-keys",
        "hint": "Create a key on the Moonshot platform.",
    },
    "glm": {
        "label": "Z.ai GLM",
        "kind": "openai",
        "base_url": "https://api.z.ai/api/paas/v4",
        "default_model": "glm-5",
        "models": ["glm-5", "glm-4.7", "glm-4.5-flash"],
        "requires_key": True,
        "local": False,
        "group": "cloud",
        "docs": "https://z.ai/manage-apikey/apikey-list",
        "hint": "Create a key in the Z.ai console.",
    },
    "openrouter": {
        "label": "OpenRouter",
        "kind": "openai",
        "base_url": "https://openrouter.ai/api/v1",
        "default_model": "openai/gpt-6-luna",
        "models": [
            "openai/gpt-6-luna",
            "anthropic/claude-sonnet-5-5",
            "google/gemini-4-hydrogen",
            "deepseek/deepseek-flash",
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
        "default_model": "qwen3.7-plus",
        "models": ["qwen3.7-plus", "qwen4-max", "qwen-plus", "qwen-turbo"],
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
            "llama-3.3-70b-versatile",
            "llama-3.1-8b-instant",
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
# actually belongs to. Longer, more specific prefixes come first so a
# ``sk-ant-`` key is never mistaken for an OpenAI ``sk-`` key. Bare ``sk-``
# keys are deliberately absent: OpenAI, DeepSeek, Qwen, Moonshot and others all
# use that shape, so guessing would create a new version of the same bug.
KEY_PREFIX_PROVIDERS: Dict[str, str] = {
    "sk-ant-": "claude",
    "sk-or-": "openrouter",
    "sk-proj-": "openai",
    "sk-svcacct-": "openai",
    "gsk_": "groq",
    "xai-": "grok",
    "pplx-": "perplexity",
    "AIza": "gemini",
    # Z.ai/BigModel keys are JWTs and start with the usual JWT header.
    "eyJ": "glm",
}

# Older saved settings and third-party screens sometimes use these names.
PROVIDER_ALIASES: Dict[str, str] = {
    "xai": "grok",
    "x-ai": "grok",
    "google": "gemini",
    "google-gemini": "gemini",
    "googleai": "gemini",
    "anthropic": "claude",
    "moonshot": "kimi",
    "moonshot-ai": "kimi",
    "zhipu": "glm",
    "z-ai": "glm",
    "bigmodel": "glm",
    "dashscope": "qwen",
    "aliyun": "qwen",
    "alibaba": "qwen",
    "together-ai": "together",
    "together_ai": "together",
    "perplexity-ai": "perplexity",
    "open-router": "openrouter",
    "lm-studio": "lmstudio",
    "lm_studio": "lmstudio",
    "llama.cpp": "llamacpp",
    "llama-cpp": "llamacpp",
    "llama_cpp": "llamacpp",
    "kobold": "koboldcpp",
    "ollama-local": "ollama",
    "v-llm": "vllm",
    "custom-openai": "custom",
    "openai-compatible": "custom",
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


def normalize_provider(provider: str) -> str:
    """Map historical/alternative provider names to catalogue ids."""
    value = _clean(provider).lower()
    return PROVIDER_ALIASES.get(value, value)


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
                "key_prefixes": list(
                    meta.get("key_prefixes")
                    or [
                        prefix
                        for prefix, owner in KEY_PREFIX_PROVIDERS.items()
                        if owner == provider_id
                    ]
                ),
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
    provider = normalize_provider(_clean(override.get("provider")))
    if not provider:
        provider = normalize_provider(settings.AGENT_LLM_PROVIDER or "local")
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
