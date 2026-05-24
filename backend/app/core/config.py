"""Central settings — reads from .env via pydantic-settings."""
from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    HOST: str = "0.0.0.0"
    PORT: int = 8000
    DEBUG: bool = False

    CORS_ORIGINS: List[str] = ["http://localhost:5173", "http://localhost:3000"]

    # ── Slouch detection ───────────────────────────────────────────────────
    # Weighted confidence (0–1) above which slouch is flagged.
    # RAISE this if you get false positives (e.g. 0.45)
    # LOWER this if slouch is not detected (e.g. 0.25)
    SLOUCH_CONFIDENCE_THRESHOLD: float = 0.35

    # Seconds user must be slouching before first alert fires
    SLOUCH_GRACE_PERIOD_SEC: float = 4.0

    # Minimum seconds between repeated alerts
    ALERT_COOLDOWN_SEC: float = 30.0

    # MediaPipe model complexity: 0=lite, 1=full, 2=heavy
    MEDIAPIPE_MODEL_COMPLEXITY: int = 1
    MIN_DETECTION_CONFIDENCE: float = 0.6
    MIN_TRACKING_CONFIDENCE: float = 0.6

    # ── Audio alert ────────────────────────────────────────────────────────
    # Path to your custom audio file (mp3/wav), relative to backend/
    # e.g. ALERT_AUDIO_PATH=audio/alert.mp3
    # Leave empty to use the frontend beep instead
    ALERT_AUDIO_PATH: str = "audio/alert.mp3"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
