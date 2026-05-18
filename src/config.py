import os
from dataclasses import dataclass
from pathlib import Path
from typing import List

import yaml
from dotenv import load_dotenv

load_dotenv()


@dataclass
class EmailConfig:
    sender: str
    subject_prefix: str


@dataclass
class Config:
    sheet_url: str
    worksheet_name: str
    client_type: str
    schedule: str
    history_db_path: str
    indicator_column: str
    target_column: str
    actual_column: str
    date_columns: List[str]
    default_target_value: float
    performance_band_column: str
    status_column: str
    default_recipients: dict
    email: EmailConfig

    @classmethod
    def load(cls, path: str = "config.yaml"):
        config_path = Path(path)
        if not config_path.exists():
            raise FileNotFoundError(f"Config file not found: {path}")

        with config_path.open("r", encoding="utf-8") as handle:
            raw = yaml.safe_load(handle)

        raw_date_columns = raw.get("date_columns")
        if raw_date_columns is None:
            raw_date_columns = [raw.get("date_column", "date")]
        elif isinstance(raw_date_columns, str):
            raw_date_columns = [item.strip() for item in raw_date_columns.split(",") if item.strip()]

        return cls(
            sheet_url=raw.get("sheet_url", ""),
            worksheet_name=raw.get("worksheet_name", "Sheet1"),
            client_type=raw.get("client_type", "NGO"),
            schedule=raw.get("schedule", "daily"),
            history_db_path=raw.get("history_db_path", "data/history.db"),
            indicator_column=raw.get("indicator_column", "indicator"),
            target_column=raw.get("target_column", "target"),
            actual_column=raw.get("actual_column", "actual"),
            date_columns=raw_date_columns,
            default_target_value=float(raw.get("default_target_value", 0.0)),
            performance_band_column=raw.get("performance_band_column", ""),
            status_column=raw.get("status_column", "status"),
            default_recipients=raw.get("default_recipients", {}),
            email=EmailConfig(
                sender=raw.get("email", {}).get("sender", "monitor@example.com"),
                subject_prefix=raw.get("email", {}).get("subject_prefix", "[M&E Agent]"),
            ),
        )

    @property
    def openai_api_key(self) -> str:
        return os.getenv("OPENAI_API_KEY", "")

    @property
    def google_credentials(self) -> str:
        return os.getenv("GOOGLE_APPLICATION_CREDENTIALS", "")

    @property
    def smtp_server(self) -> str:
        return os.getenv("EMAIL_SMTP_SERVER", "")

    @property
    def smtp_port(self) -> int:
        try:
            return int(os.getenv("EMAIL_SMTP_PORT", "587"))
        except ValueError:
            return 587

    @property
    def smtp_username(self) -> str:
        return os.getenv("EMAIL_USERNAME", "")

    @property
    def smtp_password(self) -> str:
        return os.getenv("EMAIL_PASSWORD", "")
