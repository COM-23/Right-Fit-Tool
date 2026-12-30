import os
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict

_BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../"))
_DATA_DIR = (os.environ.get("DATA_DIR") or "").strip()
_ROOT_DB_PATH = os.path.join(_BASE_DIR, "rightfit.db")
_BACKEND_DB_PATH = os.path.join(_BASE_DIR, "backend", "rightfit.db")
if _DATA_DIR:
    os.makedirs(_DATA_DIR, exist_ok=True)
    _DEFAULT_DB_PATH = os.path.join(_DATA_DIR, "rightfit.db")
else:
    _DEFAULT_DB_PATH = _ROOT_DB_PATH if os.path.exists(_ROOT_DB_PATH) else _BACKEND_DB_PATH


class Settings(BaseSettings):
    PROJECT_NAME: str = "Right Fit AI Assistant"
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str = "SUPER_SECRET_PRODUCTION_KEY_LEARN_OVERSEAS_2026_CHANGE_IN_PROD"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    ALGORITHM: str = "HS256"
    
    # Superleap CRM Webhook Security
    SUPERLEAP_WEBHOOK_SECRET: str = "superleap_whsec_learnoverseas_secret_key_prod_2026"
    SUPERLEAP_API_BASE_URL: str = "https://api.superleapcrm.com/v1"
    SUPERLEAP_API_KEY: str = "dummy_superleap_key_for_testing"
    
    # Database
    DATABASE_URL: str = f"sqlite+aiosqlite:///{_DEFAULT_DB_PATH}"
    
    # CORS
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:8000",
        "https://counsellor.learnoverseas.com",
        "https://rightfitapp.netlify.app",
    ]
    
    # AI Engine Settings
    AI_PROVIDER: str = "deterministic_with_llm_fallback"
    LLM_API_KEY: str = "lo_live_qDYoGoQFKz7bM35ijtVa-9BwznoFZhqO"
    LLM_MODEL: str = "qwen2.5:3b"
    OLLAMA_BASE_URL: str = "http://127.0.0.1:11434"
    OLLAMA_MODEL: str = "qwen2.5:3b"
    OLLAMA_API_KEY: str = ""
    # Cloud OpenAI-compatible LLM Settings (used automatically on Render/cloud when set)
    LLM_API_BASE_URL: str = ""
    CLOUD_LLM_API_KEY: str = ""
    CLOUD_LLM_MODEL: str = ""
    GROQ_API_KEY: str = ""
    GEMINI_API_KEY: str = ""
    OPENROUTER_API_KEY: str = ""
    OPENAI_API_KEY: str = ""
    
    model_config = SettingsConfigDict(case_sensitive=True, env_file=".env")


settings = Settings()
