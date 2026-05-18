from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional


@dataclass
class Observation:
    indicator: str
    actual: float
    target: float
    variance: float
    percent_gap: float
    status: str
    row_date: Optional[str]
    first_detected: Optional[str]
    duration_days: int
    recurrence: int
    source_row_number: Optional[int] = None
    row_key: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "indicator": self.indicator,
            "actual": self.actual,
            "target": self.target,
            "variance": self.variance,
            "percent_gap": self.percent_gap,
            "status": self.status,
            "row_date": self.row_date,
            "first_detected": self.first_detected,
            "duration_days": self.duration_days,
            "recurrence": self.recurrence,
            "source_row_number": self.source_row_number,
            "row_key": self.row_key,
        }


@dataclass
class Assessment:
    indicator: str
    severity: str
    trend: str
    confidence: str
    probable_cause: str
    assessment: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "indicator": self.indicator,
            "severity": self.severity,
            "trend": self.trend,
            "confidence": self.confidence,
            "probable_cause": self.probable_cause,
            "assessment": self.assessment,
        }


@dataclass
class Decision:
    indicator: str
    decision_level: str
    action_selected: str
    channel: str
    recipients: List[str]
    execution_status: str
    context: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "indicator": self.indicator,
            "decision_level": self.decision_level,
            "action_selected": self.action_selected,
            "channel": self.channel,
            "recipients": self.recipients,
            "execution_status": self.execution_status,
            "context": self.context,
        }
