"""Per-member Ostade provider settings.

Each member can point Ostade at their own model provider (OpenAI, Gemini,
Claude, OpenRouter, …) and supply their own API key. The row is created the
first time they save the settings screen; deleting it falls back to the
operator-wide configuration in ``app.core.config.Settings``.

Keys are kept per provider (``keys_json``) so switching between, say, OpenAI
and Gemini does not silently reuse the wrong secret.

The table is created automatically by ``Base.metadata.create_all`` at startup,
so no migration is needed for existing databases.
"""

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.sql import func

from app.core.database import Base


class AgentSettings(Base):
    __tablename__ = "agent_settings"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True, nullable=False
    )
    provider = Column(String(40), nullable=False, default="")
    # JSON object: {"openai": "sk-...", "gemini": "AIza..."}
    keys_json = Column(Text, nullable=False, default="{}")
    base_url = Column(String(500), nullable=False, default="")
    model = Column(String(200), nullable=False, default="")
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
