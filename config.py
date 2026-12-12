import os
from pathlib import Path
from typing import Any
from dotenv import load_dotenv

load_dotenv()

SAVED_CAPTIONS_FILE = Path(__file__).resolve().parent / "saved_captions.json"
DEFAULT_OLLAMA_API_BASE = os.getenv("OLLAMA_API_BASE", "http://localhost:11434")

PROVIDERS: dict[str, dict[str, Any]] = {
    "Google Gemini": {
        "prefix": "gemini/",
        "models": [
            "gemini/gemini-4-hydrogen",
            "gemini/gemini-3.5-flash-lite",
            "gemini/gemini-4-neon",
        ],
        "env_var": "GEMINI_API_KEY",
        "requires_api_key": True,
    },
    "OpenAI": {
        "prefix": "openai/",
        "models": [
            "openai/gpt-4o-mini",
            "openai/gpt-4o",
            "openai/gpt-4.1-mini",
        ],
        "env_var": "OPENAI_API_KEY",
        "requires_api_key": True,
    },
    "Anthropic": {
        "prefix": "anthropic/",
        "models": [
            "anthropic/claude-3-5-sonnet-latest",
            "anthropic/claude-3-5-haiku-latest",
        ],
        "env_var": "ANTHROPIC_API_KEY",
        "requires_api_key": True,
    },
    "Groq": {
        "prefix": "groq/",
        "models": [
            "groq/llama-3.3-70b-versatile",
            "groq/llama-3.2-90b-vision-preview",
        ],
        "env_var": "GROQ_API_KEY",
        "requires_api_key": True,
    },
    "OpenRouter": {
        "prefix": "openrouter/",
        "models": [
            "openrouter/google/gemini-4-hydrogen",
            "openrouter/openai/gpt-4o-mini",
            "openrouter/anthropic/claude-3.5-sonnet",
        ],
        "env_var": "OPENROUTER_API_KEY",
        "requires_api_key": True,
    },
    "Ollama (Local)": {
        "prefix": "ollama/",
        "models": [
            "ollama/llama3.2-vision",
            "ollama/llava",
            "ollama/llama3.2",
        ],
        "env_var": None,
        "requires_api_key": False,
    },
}


def get_provider_api_key(provider_name: str) -> str:
    """Return the configured environment API key for a provider, if any."""
    env_var = PROVIDERS.get(provider_name, {}).get("env_var")
    return os.getenv(env_var, "") if env_var else ""


def resolve_model_name(provider_name: str, model_name: str) -> str:
    """Ensure a model ID carries its provider prefix when custom-entered."""
    cleaned = model_name.strip()
    prefix = PROVIDERS.get(provider_name, {}).get("prefix", "")
    if not cleaned:
        raise ValueError("Model name cannot be empty.")
    if prefix and not cleaned.startswith(prefix):
        return f"{prefix}{cleaned}"
    return cleaned


TONES = [
    "Casual",
    "Inspiring",
    "Witty / Humorous",
    "Aesthetic",
    "Behind the Scenes",
    "Question / Interactive",
]

POST_FORMATS = ["Feed Post", "Reels", "Carousel", "Story"]

LENGTHS = {
    "Short (1–2 lines)": "Keep the caption short and punchy (under 150 characters).",
    "Medium (1 paragraph)": "Write a balanced caption (150–400 characters).",
    "Long (Mini-story)": "Write an engaging mini-story with line breaks (400–800 characters).",
}

EMOJI_LEVELS = [
    "None",
    "Minimal (1–2)",
    "Balanced (3–5)",
    "Expressive (6+)",
]

HASHTAG_COUNTS = [0, 3, 5, 10, 15]

REFINE_OPTIONS = {
    "Shorter": "Make this caption significantly shorter and punchier while keeping the core message.",
    "Funnier": "Rewrite this caption to be funnier, wittier, and more playful.",
    "More Aesthetic": "Rewrite this caption to feel more poetic, minimalist, and aesthetic.",
}
