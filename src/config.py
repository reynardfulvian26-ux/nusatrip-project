import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


def env(key: str, default: str = "") -> str:
    return os.getenv(key, default).strip()


DATABASE_URL = env("DATABASE_URL") or f"sqlite:///{ROOT / 'data' / 'nusatrip.db'}"
WA_NUMBER = env("WA_NUMBER")
ADMIN_TOKEN = env("ADMIN_TOKEN")
LLM_API_KEY = env("GROQ_API_KEY") or env("LLM_API_KEY")
LLM_MODEL = env("LLM_MODEL")
LLM_BASE_URL = env("LLM_BASE_URL") or "https://api.groq.com/openai/v1"
WHISPER_MODEL = env("WHISPER_MODEL") or "base"
FACE_MODEL = env("FACE_MODEL") or "buffalo_sc"
FACE_THRESHOLD = float(env("FACE_THRESHOLD") or "0.45")
