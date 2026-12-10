"""Central configuration.

All tunable values live here and can be overridden with environment variables
(see .env.example). Keeping them in one place makes the design choices explicit
and easy to explain in the report / viva.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")


def _env(name: str, default: str) -> str:
    return os.getenv(name, default)


@dataclass
class Settings:
    # --- data & index (L6) -------------------------------------------------
    policy_dir: Path = PROJECT_ROOT / "data" / "policies"
    chroma_dir: Path = Path(_env("CHROMA_DIR", str(PROJECT_ROOT / "chroma_db")))
    collection: str = "insurance_policies"
    embed_model: str = _env("EMBED_MODEL", "sentence-transformers/all-MiniLM-L6-v2")

    # --- retrieval (L6) ----------------------------------------------------
    top_k: int = int(_env("TOP_K", "4"))
    # hybrid score (cosine + keyword overlap) below this => "no evidence" (grounding guard, L7-L8)
    min_similarity: float = float(_env("MIN_SIMILARITY", "0.45"))
    # if best two policies are within this margin we ask the user to clarify
    ambiguity_margin: float = float(_env("AMBIGUITY_MARGIN", "0.06"))

    # --- generation (L2 / L7-L8) ---------------------------------------------
    # "extractive" = no LLM needed (deterministic, offline);
    # "openai_compat" = any OpenAI-compatible /chat/completions endpoint (Ollama, Groq, OpenAI...)
    llm_backend: str = _env("LLM_BACKEND", "extractive")
    llm_base_url: str = _env("LLM_BASE_URL", "http://localhost:11434/v1")
    llm_model: str = _env("LLM_MODEL", "qwen2.5:1.5b-instruct")
    llm_api_key: str = _env("LLM_API_KEY", "not-needed-for-ollama")
    llm_timeout_s: float = float(_env("LLM_TIMEOUT_S", "60"))
    max_answer_words: int = 150

    # --- conversation (L1-L3) ----------------------------------------------
    history_turns: int = 4          # turns kept in the sliding window
    max_input_chars: int = 500

    log_dir: Path = Path(_env("LOG_DIR", str(PROJECT_ROOT / "evidence" / "logs")))

    policy_names: dict = field(default_factory=lambda: {
        "HEALTH": "SecureCare Individual Health Plan",
        "MOTOR": "DriveSafe Private Car Package Policy",
        "TRAVEL": "GlobeGuard International Travel Policy",
    })


SETTINGS = Settings()

DISCLAIMER = (
    "ℹ️ Informational only — based on sample policy wording. "
    "This is not advice; the insurer's final policy document prevails."
)
