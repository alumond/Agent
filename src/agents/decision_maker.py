import json
import re
from typing import Any, Dict, List

from config import Config
from llm.gemini_client import generate_text
from models import Assessment, Decision, Observation
from tools.executor import execute_decision


class DecisionMaker:
    def __init__(self, config: Config):
        self.config = config

    def _build_prompt(
        self,
        observation: Observation,
        assessment: Assessment,
        recipients: Dict[str, List[str]],
    ) -> str:
        return (
            "You are a senior decision analyst. Based on the assessment provided, return a single valid JSON object with the fields: "
            "decision_level, action_selected, channel, recipients, execution_status. No additional text.\n\n"
            f"Assessment:\n{json.dumps(assessment.to_dict(), indent=2)}\n\n"
            f"Observation:\n{json.dumps(observation.to_dict(), indent=2)}\n\n"
            "Severity mapping:\n"
            "- Normal: log only and do not notify anyone.\n"
            "- Warning: send summary email.\n"
            "- Serious: notify managers and escalate to leadership.\n"
            "- Critical: trigger emergency escalation with a drafted corrective action.\n\n"
            f"Recipients:\n{json.dumps(recipients, indent=2)}\n\n"
            "Select the right channel and recipients, and return only the JSON object."
        )

    def _parse_response(self, text: str) -> Dict[str, Any]:
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", text, re.DOTALL)
            if match:
                return json.loads(match.group(0))
            raise

    def _normalize_level(self, severity: str) -> str:
        severity_text = severity.lower()
        if "critical" in severity_text:
            return "critical"
        if "serious" in severity_text or "major" in severity_text:
            return "serious"
        if "warning" in severity_text or "minor" in severity_text:
            return "warning"
        if "normal" in severity_text or "on track" in severity_text or "on_track" in severity_text:
            return "normal"
        return "warning"

    def _fallback_decision(self, observation: Observation, assessment: Assessment) -> Dict[str, Any]:
        decision_level = self._normalize_level(assessment.severity)
        recipients = self.config.default_recipients.get(decision_level, [])
        if decision_level == "normal":
            action_selected = "log_only"
            channel = "log"
            recipients = []
        elif decision_level == "critical":
            action_selected = "trigger_emergency_escalation"
            channel = "email"
        elif decision_level == "serious":
            action_selected = "escalate_to_managers"
            channel = "email"
        else:
            action_selected = "send_summary_email"
            channel = "email"

        return {
            "decision_level": decision_level,
            "action_selected": action_selected,
            "channel": channel,
            "recipients": recipients,
        }

    def decide(self, observation: Observation, assessment: Assessment) -> Decision:
        normalized_level = self._normalize_level(assessment.severity)
        payload = self._build_prompt(observation, assessment, self.config.default_recipients)
        content = generate_text(payload, model="gemini-flash", max_tokens=4096, temperature=0.2).strip()
        parsed = self._parse_response(content)

        decision_level = str(parsed.get("decision_level", normalized_level)).lower()
        action_selected = parsed.get("action_selected", "log_only")
        channel = str(parsed.get("channel", "log")).lower()
        recipients = parsed.get("recipients", [])

        if isinstance(recipients, str):
            recipients = [recipients]

        decision_data = {
            "indicator": observation.indicator,
            "decision_level": decision_level,
            "action_selected": action_selected,
            "channel": channel,
            "recipients": recipients,
            "execution_status": "pending",
            "context": {
                "actual": observation.actual,
                "target": observation.target,
                "variance": observation.variance,
                "percent_gap": observation.percent_gap,
                "status": observation.status,
                "row_date": observation.row_date,
                "duration_days": observation.duration_days,
                "recurrence": observation.recurrence,
                "severity": assessment.severity,
                "trend": assessment.trend,
                "confidence": assessment.confidence,
                "probable_cause": assessment.probable_cause,
                "assessment": assessment.assessment,
            },
        }

        execution_status = execute_decision(decision_data, self.config)
        decision_data["execution_status"] = execution_status

        return Decision(
            indicator=observation.indicator,
            decision_level=decision_data["decision_level"],
            action_selected=decision_data["action_selected"],
            channel=decision_data["channel"],
            recipients=decision_data["recipients"],
            execution_status=execution_status,
            context=decision_data["context"],
        )
