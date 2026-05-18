import datetime
from typing import Any, Dict, List, Optional

import gspread

from config import Config
from models import Observation
from storage import Storage


class Watcher:
    def __init__(self, config: Config, storage: Storage):
        self.config = config
        self.storage = storage

    def _open_worksheet(self):
        credentials_path = self.config.google_credentials
        if not credentials_path:
            raise ValueError("Google credentials path is not defined in GOOGLE_APPLICATION_CREDENTIALS")

        client = gspread.service_account(filename=credentials_path)
        spreadsheet = client.open_by_url(self.config.sheet_url)
        return spreadsheet.worksheet(self.config.worksheet_name)

    def _parse_float(self, value: Any) -> Optional[float]:
        if value is None or value == "":
            return None
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    def _parse_date(self, value: Any) -> Optional[str]:
        if isinstance(value, str) and value.strip():
            return value.strip()
        return None

    def _history_off_track(self, indicator: str) -> List[Dict[str, Any]]:
        history = self.storage.load_recent_observations(indicator, limit=4)
        return [item for item in history if item["payload"].get("status") == "off_track"]

    def _build_observation(self, row: Dict[str, Any], row_number: Optional[int] = None) -> Observation:
        indicator = str(row.get(self.config.indicator_column, "")).strip()
        target_value = self._parse_float(row.get(self.config.target_column))
        if target_value is None or self.config.target_column == "":
            target_value = self.config.default_target_value

        actual = self._parse_float(row.get(self.config.actual_column)) or 0.0
        row_date = self._build_row_date(row)

        variance = actual - target_value
        percent_gap = 0.0
        if target_value != 0:
            percent_gap = round((variance / target_value) * 100, 2)

        status = "on_track" if actual >= target_value else "off_track"
        row_key = self._build_row_key(indicator, row_date, row_number)

        history = self._history_off_track(indicator)
        first_detected = None
        duration_days = 0
        recurrence = len(history)

        if status == "off_track":
            recurrence += 1
            if history:
                previous_dates = [item["payload"].get("first_detected") for item in history if item["payload"].get("first_detected")]
                previous_dates = [d for d in previous_dates if d]
                first_detected = previous_dates[-1] if previous_dates else datetime.datetime.utcnow().isoformat()
            else:
                first_detected = datetime.datetime.utcnow().isoformat()

            try:
                first_dt = datetime.datetime.fromisoformat(first_detected)
                duration_days = max(1, (datetime.datetime.utcnow() - first_dt).days)
            except (TypeError, ValueError):
                duration_days = 1

        return Observation(
            indicator=indicator,
            actual=actual,
            target=target_value,
            variance=variance,
            percent_gap=percent_gap,
            status=status,
            row_date=row_date,
            first_detected=first_detected,
            duration_days=duration_days,
            recurrence=recurrence,
            source_row_number=row_number,
            row_key=row_key,
        )

    def _build_row_date(self, row: Dict[str, Any]) -> Optional[str]:
        date_values = [str(row.get(column, "")).strip() for column in self.config.date_columns if row.get(column)]
        if not date_values:
            return None
        return " - ".join(date_values)

    def _build_row_key(self, indicator: str, row_date: Optional[str], row_number: Optional[int]) -> str:
        if row_number is not None:
            return f"row:{row_number}"
        if row_date:
            return f"{indicator}:{row_date}"
        return indicator

    def run(self) -> List[Observation]:
        worksheet = self._open_worksheet()
        rows = worksheet.get_all_records()
        observations: List[Observation] = []

        for index, row in enumerate(rows, start=2):
            if not row.get(self.config.indicator_column):
                continue
            observation = self._build_observation(row, row_number=index)
            observations.append(observation)

        return observations
