from pydantic_settings import BaseSettings
from functools import lru_cache
import json
import os
import shutil
import sys


# Secrets that must never protect a publicly reachable deployment. They are
# either documented in the README or hardcoded in the desktop shell, so anyone
# holding the installer can sign a token with them.
WEAK_SECRETS = {
    "",
    "change-this-secret-key-in-production",
    "changethis",
    "mizan-desktop-local-secret-key-2026",
    "convertx-desktop-secret-key",
}
MIN_SECRET_LENGTH = 32


def _base_dir() -> str:
    """Folder the backend should treat as its home.

    Inside a PyInstaller bundle ``__file__`` points at the temporary
    extraction folder (``_MEIPASS``), which is wiped when the process exits.
    In that case use the folder that holds the actual executable instead, so
    the SQLite database and uploads survive restarts.
    """
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class Settings(BaseSettings):
    PROJECT_NAME: str = "Ostade"
    VERSION: str = "1.1.0"

    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/convertx"
    REDIS_URL: str = "redis://localhost:6379"

    SECRET_KEY: str = "change-this-secret-key-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7

    UPLOAD_DIR: str = ""
    PROCESSED_DIR: str = ""
    MAX_FILE_SIZE: int = 500 * 1024 * 1024
    ALLOWED_EXTENSIONS: list = [
        "pdf", "doc", "docx", "xls", "xlsx", "ppt", "pptx", "txt", "md",
        "jpg", "jpeg", "png", "gif", "webp", "tiff", "bmp", "svg",
        "mp3", "wav", "ogg", "flac", "mp4", "avi", "mkv", "mov", "webm"
    ]

    FREE_DAILY_LIMIT: int = 5
    FREE_MAX_FILE_SIZE: int = 10 * 1024 * 1024
    FREE_OCR_PAGES_PER_MONTH: int = 10
    FREE_BATCH_SIZE: int = 3

    STRIPE_API_KEY: str = ""
    STRIPE_WEBHOOK_SECRET: str = ""
    PAYPAL_CLIENT_ID: str = ""
    PAYPAL_CLIENT_SECRET: str = ""
    CHARGILY_API_KEY: str = ""
    STRIPE_SUCCESS_URL: str = ""
    STRIPE_CANCEL_URL: str = ""

    # Manual plan payments (offline friendly). Leave the account fields empty
    # until the real collection details are known; the billing page then asks
    # members to contact support for them.
    BILLING_ADMIN_KEY: str = ""
    BILLING_PAYPAL_EMAIL: str = ""
    BILLING_CIB_ACCOUNT: str = ""
    BILLING_EDAHABIA_ACCOUNT: str = ""
    BILLING_SUPPORT_EMAIL: str = ""

    # ------------------------------------------------------------------
    # Outbound notifications. All optional: with no provider configured,
    # messages are recorded in the outbox instead of being lost.
    # ------------------------------------------------------------------
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = ""
    SMTP_TLS: bool = True
    WHATSAPP_TOKEN: str = ""
    WHATSAPP_PHONE_ID: str = ""

    # ------------------------------------------------------------------
    # Online checkout (Chargily / SATIM-compatible). When the key is empty
    # the billing page falls back to the manual CIB/Edahabia/PayPal flow.
    # ------------------------------------------------------------------
    CHARGILY_SECRET: str = ""
    CHARGILY_WEBHOOK_SECRET: str = ""
    CHARGILY_MODE: str = "test"                # test | live
    WEB_BASE_URL: str = ""                    # public URL used in portal links

    # ------------------------------------------------------------------
    # Practice module switches
    # ------------------------------------------------------------------
    PORTAL_LINK_TTL_DAYS: int = 365
    SIGNATURE_LINK_TTL_DAYS: int = 30
    INVOICE_DUE_DAYS: int = 30
    INVOICE_TAX_RATE: float = 0.0

    IS_DESKTOP: bool = False
    FRONTEND_DIR: str = ""
    # Writable folder for the SQLite database, uploads and processed files.
    # Electron sets this to the per-user application data folder so the app also
    # works when it is installed read-only (macOS .app bundles, /opt, AppImage).
    DATA_DIR: str = ""
    POPPLER_PATH: str = ""
    TESSERACT_PATH: str = ""

    # ------------------------------------------------------------------
    # Online deployment. Everything here is inert for the desktop app, which
    # binds loopback and serves its own UI, so the defaults keep desktop
    # behaviour unchanged; set ENVIRONMENT=production on a hosted instance.
    # ------------------------------------------------------------------
    ENVIRONMENT: str = "development"          # development | production
    BIND_HOST: str = ""                       # empty -> loopback
    PUBLIC_ORIGIN: str = ""                   # https://ostade.example.dz
    ALLOWED_ORIGINS: str = ""                 # extra comma-separated origins
    ADMIN_EMAILS: str = ""                    # comma-separated admin/owner accounts
    REGISTRATION_OPEN: bool = True            # close public signup during a pilot
    VERIFY_LAWYERS: bool = False              # only bar-verified lawyers may post
    AUTH_RATE_LIMIT_PER_MINUTE: int = 12      # per IP, on login/register
    TRUST_PROXY_HEADERS: bool = False         # true behind nginx/traefik

    # ------------------------------------------------------------------
    # Ostade LLM — which provider to use and its credentials.
    #
    # These are the operator-wide defaults. A signed-in member can override
    # them from the Ostade settings panel; their choice is stored per account
    # in the ``agent_settings`` table and takes precedence for their requests.
    #
    # Supported providers (see ``app/agent/providers.py`` for the catalogue):
    #   local, openai, gemini, claude, grok, deepseek, kimi, glm,
    #   openrouter, mistral, qwen, groq, together, perplexity,
    #   ollama, lmstudio, llamacpp, vllm, jan, koboldcpp, custom
    #
    # When the provider is "local" and no base URL is given, Ostade answers
    # from the built-in law-retrieval base only (no external call).
    # ------------------------------------------------------------------
    AGENT_LLM_PROVIDER: str = "local"
    # Legacy base URL / key for the bundled llama.cpp server (provider "local").
    AGENT_LLM_BASE_URL: str = ""
    AGENT_LLM_API_KEY: str = ""
    AGENT_LLM_MODEL: str = "qwen3-4b-instruct-2507"
    AGENT_LLM_CTX_SIZE: int = 8192
    AGENT_LLM_THREAD_COUNT: int = 4
    AGENT_LLM_TIMEOUT: int = 420
    # Let the assistant call Ostade's own retrieval tools (corpus search,
    # exact article, citation check, OCR'd uploads, web search) before it
    # writes the answer. Hosted OpenAI-compatible providers only.
    AGENT_TOOLS_ENABLED: bool = True
    AGENT_TOOLS_MAX_ROUNDS: int = 2

    # --- OpenAI / OpenAI-compatible ---
    AGENT_OPENAI_API_KEY: str = ""
    AGENT_OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    AGENT_OPENAI_MODEL: str = "gpt-6-luna"

    # --- Google Gemini ---
    AGENT_GEMINI_API_KEY: str = ""
    AGENT_GEMINI_BASE_URL: str = "https://generativelanguage.googleapis.com/v1beta"
    AGENT_GEMINI_MODEL: str = "gemini-4-hydrogen"

    # --- Anthropic Claude ---
    AGENT_CLAUDE_API_KEY: str = ""
    AGENT_CLAUDE_BASE_URL: str = "https://api.anthropic.com"
    AGENT_CLAUDE_MODEL: str = "claude-sonnet-5-5"

    # --- xAI Grok ---
    AGENT_GROK_API_KEY: str = ""
    AGENT_GROK_BASE_URL: str = "https://api.x.ai/v1"
    AGENT_GROK_MODEL: str = "grok-4.7"

    # --- DeepSeek ---
    AGENT_DEEPSEEK_API_KEY: str = ""
    AGENT_DEEPSEEK_BASE_URL: str = "https://api.deepseek.com"
    AGENT_DEEPSEEK_MODEL: str = "deepseek-flash"

    # --- Kimi (Moonshot) ---
    AGENT_KIMI_API_KEY: str = ""
    AGENT_KIMI_BASE_URL: str = "https://api.moonshot.ai/v1"
    AGENT_KIMI_MODEL: str = "kimi-k3.1-pro"

    # --- Z.ai GLM ---
    AGENT_GLM_API_KEY: str = ""
    AGENT_GLM_BASE_URL: str = "https://api.z.ai/api/paas/v4"
    AGENT_GLM_MODEL: str = "glm-5"

    # --- OpenRouter ---
    AGENT_OPENROUTER_API_KEY: str = ""
    AGENT_OPENROUTER_BASE_URL: str = "https://openrouter.ai/api/v1"
    AGENT_OPENROUTER_MODEL: str = "openai/gpt-6-luna"

    # --- Mistral AI ---
    AGENT_MISTRAL_API_KEY: str = ""
    AGENT_MISTRAL_BASE_URL: str = "https://api.mistral.ai/v1"
    AGENT_MISTRAL_MODEL: str = "mistral-small-latest"

    # --- Qwen (Alibaba DashScope, OpenAI-compatible) ---
    AGENT_QWEN_API_KEY: str = ""
    AGENT_QWEN_BASE_URL: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    AGENT_QWEN_MODEL: str = "qwen3.7-plus"

    # --- Groq ---
    AGENT_GROQ_API_KEY: str = ""
    AGENT_GROQ_BASE_URL: str = "https://api.groq.com/openai/v1"
    AGENT_GROQ_MODEL: str = "qwen/qwen3.8-27b"

    # --- Together AI ---
    AGENT_TOGETHER_API_KEY: str = ""
    AGENT_TOGETHER_BASE_URL: str = "https://api.together.xyz/v1"
    AGENT_TOGETHER_MODEL: str = "meta-llama/Llama-3.3-70B-Instruct-Turbo"

    # --- Perplexity ---
    AGENT_PERPLEXITY_API_KEY: str = ""
    AGENT_PERPLEXITY_BASE_URL: str = "https://api.perplexity.ai"
    AGENT_PERPLEXITY_MODEL: str = "sonar"

    # --- Ollama (local, OpenAI-compatible) ---
    AGENT_OLLAMA_API_KEY: str = ""
    AGENT_OLLAMA_BASE_URL: str = "http://localhost:11434/v1"
    AGENT_OLLAMA_MODEL: str = "llama3.2"

    # --- Custom OpenAI-compatible endpoint ---
    AGENT_CUSTOM_API_KEY: str = ""
    AGENT_CUSTOM_BASE_URL: str = ""
    AGENT_CUSTOM_MODEL: str = ""

    # ------------------------------------------------------------------
    # Local-model overrides (agent.json / appdata). Kept for backward
    # compatibility; only the ``provider`` / per‑key fields above are used
    # at runtime.
    # ------------------------------------------------------------------
    def _load_agent_config_from_file(self) -> None:
        """Load optional local-model overrides from a small local JSON file.

        This mirrors the previous behaviour where ``agent.json`` could set
        ``llm_base_url`` / ``llm_model``. The new provider / key fields take
        precedence.
        """
        import json as _json
        candidates = []
        try:
            base_dir = _base_dir()
            candidates.append(os.path.join(base_dir, "data", "agent.json"))
        except Exception:
            pass
        appdata = (os.environ.get("APPDATA") or "").strip()
        if appdata:
            candidates.append(os.path.join(appdata, "Ostade", "agent.json"))
            candidates.append(os.path.join(appdata, "ostade-desktop", "agent.json"))
            # Legacy folder names, kept so an existing install keeps its settings.
            candidates.append(os.path.join(appdata, "mizan-desktop", "agent.json"))
            candidates.append(os.path.join(appdata, "Mizan", "agent.json"))
        candidates.append(os.path.join(os.getcwd(), "data", "agent.json"))
        for path in candidates:
            if not os.path.isfile(path):
                continue
            try:
                with open(path, "r", encoding="utf-8") as handle:
                    config = _json.load(handle)
            except (OSError, ValueError):
                continue
            if not isinstance(config, dict):
                continue
            # Only override when the same value was not set explicitly through
            # the environment or a .env file.
            explicit = getattr(self, "model_fields_set", set())
            provider = str(
                config.get("provider") or config.get("llm_provider") or ""
            ).strip().lower()
            if provider and "AGENT_LLM_PROVIDER" not in explicit:
                self.AGENT_LLM_PROVIDER = provider
            # If the user explicitly chose a non-local provider, the legacy
            # llm_base_url / llm_model keys below belong to the bundled model
            # and must not leak into that provider's request.
            if "AGENT_LLM_PROVIDER" in explicit and self.AGENT_LLM_PROVIDER != "local":
                return
            base_url = str(config.get("llm_base_url") or config.get("base_url") or "").strip()
            if base_url and "AGENT_LLM_BASE_URL" not in explicit:
                self.AGENT_LLM_BASE_URL = base_url
            model = str(config.get("llm_model") or config.get("model") or "").strip()
            if model and "AGENT_LLM_MODEL" not in explicit:
                self.AGENT_LLM_MODEL = model
            api_key = str(config.get("llm_api_key") or config.get("api_key") or "").strip()
            if api_key and "AGENT_LLM_API_KEY" not in explicit:
                self.AGENT_LLM_API_KEY = api_key

    def model_post_init(self, __context) -> None:
        raw = os.environ.get("IS_DESKTOP", "").strip().lower()
        is_desktop = self.IS_DESKTOP or raw in ("true", "1", "yes", "on")
        if is_desktop:
            self.IS_DESKTOP = True
            base_dir = _base_dir()
            # Packaged installs (macOS .app, Linux /opt, AppImage) are read-only.
            # Prefer an explicit writable folder supplied by the desktop shell.
            data_dir = (
                (self.DATA_DIR or os.environ.get("OSTADE_DATA_DIR") or os.environ.get("MIZAN_DATA_DIR") or "").strip()
            ) or os.path.join(base_dir, "data")
            os.makedirs(data_dir, exist_ok=True)
            # Expose the resolved folder so other modules (Ostade's web cache,
            # logs, …) write next to the database instead of guessing.
            self.DATA_DIR = data_dir
            db_path = os.path.join(data_dir, "convertx.db")
            # First launch (or a deleted database): restore the seeded demo
            # database that ships next to the backend executable.
            seed_db = os.path.join(base_dir, "seed", "convertx.db")
            if not os.path.exists(db_path) and os.path.isfile(seed_db):
                try:
                    shutil.copy2(seed_db, db_path)
                except OSError:
                    pass
            self.UPLOAD_DIR = os.path.join(data_dir, "uploads")
            self.PROCESSED_DIR = os.path.join(data_dir, "processed")
            os.makedirs(self.UPLOAD_DIR, exist_ok=True)
            os.makedirs(self.PROCESSED_DIR, exist_ok=True)
            if not self.FRONTEND_DIR:
                frontend_candidates = [
                    os.path.join(base_dir, "frontend-out"),
                    os.path.join(os.path.dirname(base_dir), "frontend-out"),
                    os.path.join(os.path.dirname(base_dir), "frontend"),
                    os.path.join(os.path.dirname(base_dir), "frontend", "out"),
                ]
                for cand in frontend_candidates:
                    if os.path.isdir(cand):
                        self.FRONTEND_DIR = cand
                        break
            self.DATABASE_URL = f"sqlite+aiosqlite:///{db_path}"
            self.REDIS_URL = ""
            if not self.POPPLER_PATH:
                poppler_candidates = [
                    shutil.which("pdfinfo") or "",
                    os.path.join(base_dir, "poppler_temp", "poppler-24.08.0", "Library", "bin"),
                    os.path.join(base_dir, "poppler", "bin"),
                    os.path.join(base_dir, "bin"),
                ]
                for cand in poppler_candidates:
                    if not cand:
                        continue
                    if os.path.isdir(cand) and os.path.isfile(os.path.join(cand, "pdfinfo.exe")):
                        self.POPPLER_PATH = cand
                        break
                    if os.path.isfile(os.path.join(cand, "pdfinfo")):
                        self.POPPLER_PATH = os.path.dirname(cand)
                        break
        else:
            if not self.UPLOAD_DIR:
                self.UPLOAD_DIR = "./uploads"
            if not self.PROCESSED_DIR:
                self.PROCESSED_DIR = "./processed"
        # OCR must work in every mode, not just the packaged desktop app: the
        # server build and development runs analyse scans too. Prefer an
        # operator setting, then the bundled engine next to the backend, then a
        # system install.
        if not self.TESSERACT_PATH:
            tesseract_base = _base_dir()
            tesseract_candidates = [
                shutil.which("tesseract") or "",
                os.path.join(tesseract_base, "tesseract", "tesseract.exe"),
                os.path.join(tesseract_base, "tesseract", "tesseract"),
                "C:\\Program Files\\Tesseract-OCR\\tesseract.exe",
                "/opt/homebrew/bin/tesseract",
                "/usr/local/bin/tesseract",
                "/usr/bin/tesseract",
            ]
            for cand in tesseract_candidates:
                if cand and os.path.isfile(cand):
                    self.TESSERACT_PATH = cand
                    break
        self._load_agent_config_from_file()
        self._enforce_server_safety()

    def cors_origins(self) -> list:
        """Origins allowed to call the API from a browser.

        Empty means no cross-origin access at all, which is correct for the
        desktop app and for a same-origin static export.
        """
        raw = [item.strip().rstrip("/") for item in (self.ALLOWED_ORIGINS or "").split(",") if item.strip()]
        if (self.PUBLIC_ORIGIN or "").strip():
            raw.append(self.PUBLIC_ORIGIN.strip().rstrip("/"))
        unique, seen = [], set()
        for origin in raw:
            if origin not in seen:
                seen.add(origin)
                unique.append(origin)
        return unique

    def admin_emails(self) -> set:
        return {item.strip().lower() for item in (self.ADMIN_EMAILS or "").split(",") if item.strip()}

    def _enforce_server_safety(self) -> None:
        """Refuse to expose Ostade with a signing key that ships publicly."""
        if self.IS_DESKTOP:
            # The desktop shell talks to the API over loopback only. Anyone who
            # needs to demo it on a LAN must opt in explicitly with BIND_HOST.
            if not self.BIND_HOST:
                self.BIND_HOST = "127.0.0.1"
            return

        environment = (self.ENVIRONMENT or "development").strip().lower()
        if not self.BIND_HOST:
            self.BIND_HOST = "0.0.0.0" if environment == "production" else "127.0.0.1"

        secret = (self.SECRET_KEY or "").strip()
        weak = secret in WEAK_SECRETS or len(secret) < MIN_SECRET_LENGTH
        if environment == "production" and weak:
            raise RuntimeError(
                "Refusing to start: SECRET_KEY is missing, a documented default, or shorter "
                f"than {MIN_SECRET_LENGTH} characters. Generate one with "
                'python -c "import secrets; print(secrets.token_urlsafe(48))"'
                " and set it in the environment before starting Ostade in production."
            )
        if weak:
            print(
                "WARNING: SECRET_KEY is weak (a documented default or under "
                f"{MIN_SECRET_LENGTH} characters). Acceptable for local development only — "
                "set a strong SECRET_KEY before letting other machines reach this API.",
                flush=True,
            )

@lru_cache()
def get_settings() -> Settings:
    return Settings()

settings = get_settings()