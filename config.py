"""Reads API keys and settings from .streamlit/secrets.toml (or environment variables)."""
import os

import streamlit as st

# Default model names. You can override any of these in secrets.toml.
DEFAULTS = {
    "GEMINI_MODEL": "gemini-3.8-flash",
    "GROQ_MODEL": "openai/gpt-oss-120b",
    "HF_IMAGE_MODEL": "black-forest-labs/FLUX.1-schnell",
}


def secret(name: str) -> str:
    """Return a secret by name, or "" if it is not set. Never crashes."""
    value = ""
    try:
        value = st.secrets.get(name, "")
    except Exception:
        # No secrets.toml file yet: fall back to environment variables.
        pass
    return str(value or os.environ.get(name, "") or DEFAULTS.get(name, "")).strip()


def has(name: str) -> bool:
    return bool(secret(name))


def key_status() -> dict:
    """Which services are set up. Shown in the sidebar."""
    return {
        "Gemini (text)": has("GEMINI_API_KEY"),
        "Groq (backup text)": has("GROQ_API_KEY"),
        "Hugging Face (backup image)": has("HF_TOKEN"),
        "Telegram": has("TELEGRAM_BOT_TOKEN") and has("TELEGRAM_CHANNEL_ID"),
        "Discord": has("DISCORD_WEBHOOK_URL"),
        "Email": has("RESEND_API_KEY") or has("BREVO_API_KEY") or (has("GMAIL_ADDRESS") and has("GMAIL_APP_PASSWORD")),
    }
