from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUTBOX_DIR = DATA_DIR / "outbox"
UPLOAD_DIR = DATA_DIR / "uploads"
DB_PATH = DATA_DIR / "followthrough.db"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    slack_webhook_url: str = ""
    slack_bot_token: str = ""
    slack_default_channel: str = "#team-followthrough"
    slack_signing_secret: str = ""
    # JSON map email -> Slack user id, e.g. {"priya@startup.example":"U0123"}
    slack_email_map: str = "{}"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = "followthrough@localhost"
    nudge_max_per_day: int = 1
    nudge_max_ignored: int = 2
    quiet_hours_start: int = 22
    quiet_hours_end: int = 8
    base_url: str = "http://127.0.0.1:8765"
    database_url: str = f"sqlite:///{DB_PATH}"


settings = Settings()
DATA_DIR.mkdir(exist_ok=True)
OUTBOX_DIR.mkdir(exist_ok=True)
UPLOAD_DIR.mkdir(exist_ok=True)