from pathlib import Path
import os

from dotenv import load_dotenv

# Always load the backend/.env file, even when the application is started from
# the project root. Environment variables already supplied by the OS are kept.
BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")


def _env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name, str(default)).strip().lower()
    return value in {"1", "true", "yes", "on"}


class Settings:
    APP_NAME = os.getenv("APP_NAME", "InsureAI Insurance Assistant")
    APP_ENV = os.getenv("APP_ENV", "local")
    DEBUG = _env_bool("DEBUG", True)

    SECRET_KEY = os.getenv("SECRET_KEY", "local-development-secret-key-32chars")
    JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
    JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "120"))

    _default_database_path = (BACKEND_DIR / "insurance_ai.db").resolve()
    _database_url = os.getenv("DATABASE_URL", "").strip()
    if not _database_url:
        DATABASE_URL = f"sqlite:///{_default_database_path.as_posix()}"
    elif _database_url.startswith("sqlite:///./"):
        _relative_sqlite_path = _database_url.removeprefix("sqlite:///./")
        DATABASE_URL = f"sqlite:///{(BACKEND_DIR / _relative_sqlite_path).resolve().as_posix()}"
    else:
        DATABASE_URL = _database_url

    NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY", "")
    NVIDIA_BASE_URL = os.getenv(
        "NVIDIA_BASE_URL",
        "https://integrate.api.nvidia.com/v1",
    )
    NVIDIA_MODEL = os.getenv("NVIDIA_MODEL", "")

    # Optional observability. Disabled by default for local development.
    LANGFUSE_ENABLED = _env_bool("LANGFUSE_ENABLED", False)
    LANGFUSE_PUBLIC_KEY = os.getenv("LANGFUSE_PUBLIC_KEY", "")
    LANGFUSE_SECRET_KEY = os.getenv("LANGFUSE_SECRET_KEY", "")
    LANGFUSE_BASE_URL = os.getenv(
        "LANGFUSE_BASE_URL",
        "https://cloud.langfuse.com",
    )

    SARVAM_API_KEY = os.getenv("SARVAM_API_KEY", "")
    SARVAM_BASE_URL = os.getenv("SARVAM_BASE_URL", "https://api.sarvam.ai")
    SARVAM_STT_MODEL = os.getenv("SARVAM_STT_MODEL", "saaras:v4")
    SARVAM_TTS_MODEL = os.getenv("SARVAM_TTS_MODEL", "bulbul:v4-flash")
    SARVAM_TTS_SPEAKER = os.getenv(
        "SARVAM_TTS_SPEAKER",
        "simran_en_customer",
    )

    # Local corporate development switch. Secure default is False.
    DISABLE_SSL_VERIFY = _env_bool("DISABLE_SSL_VERIFY", False)

    MAX_QUESTION_LENGTH = int(os.getenv("MAX_QUESTION_LENGTH", "1000"))


settings = Settings()
