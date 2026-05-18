import json
import re
from typing import Any, Dict, List

from config import Config
from llm.gemini_client import generate_text
from models import Assessment, Observation


class Analyst:
    def __init__(self, config: Config):
        self.config = config

    def _build_prompt(self, observation: Observation, history: List[Dict[str, Any]]) -> str:
        history_payloads = [item["payload"] for item in history]
        client_context = (
            "Use NGO vocabulary: indicators, implementation gaps, corrective actions, and program performance."
            if self.config.client_type.lower() == "ngo"
            else "Use corporate vocabulary: KPIs, operational risks, performance gaps, and recommended actions."
        )

        return (
            f"You are a senior performance analyst. Reason carefully and return only valid JSON with the keys: "
            f"severity, trend, confidence, probable_cause, assessment.\n\n"
            f"{client_context}\n\n"
            f"Current observation:\n{json.dumps(observation.to_dict(), indent=2)}\n\n"
            f"Historical context for the same indicator (most recent first):\n{json.dumps(history_payloads, indent=2)}\n\n"
            "Answer these questions in the JSON output:\n"
            "- How serious is this deviation?\n"
            "- Is performance getting worse or showing signs of recovery?\n"
            "- Has this indicator missed target before, or is this the first time?\n"
            "- What is the most likely cause based on the pattern and persistence?\n"
        )

    def _parse_response(self, text: str) -> Dict[str, Any]:
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", text, re.DOTALL)
            if match:
                return json.loads(match.group(0))
            raise

    def _fallback_assessment(self, observation: Observation) -> Assessment:
        gap = abs(observation.percent_gap)
        if gap >= 25 or observation.recurrence >= 3:
            severity = "critical"
        elif gap >= 15 or observation.recurrence >= 2:
            severity = "serious"
        elif observation.status == "off_track":
            severity = "warning"
        else:
            severity = "normal"

        trend = "persistent" if observation.recurrence > 1 else "new deviation"
        probable_cause = "Performance is below target; review implementation constraints and recent delivery conditions."
        assessment = (
            f"{observation.indicator} is {observation.percent_gap:.1f}% below target "
            f"({observation.actual} vs {observation.target})."
        )
        return Assessment(
            indicator=observation.indicator,
            severity=severity,
            trend=trend,
            confidence="medium",
            probable_cause=probable_cause,
            assessment=assessment,
        )

    def assess(self, observation: Observation, history: List[Dict[str, Any]]) -> Assessment:
        prompt = self._build_prompt(observation, history)
        content = generate_text(prompt, model="gemini-flash", max_tokens=4096, temperature=0.2).strip()
        payload = self._parse_response(content)

        return Assessment(
            indicator=observation.indicator,
            severity=str(payload.get("severity", "unknown")),
            trend=str(payload.get("trend", "unknown")),
            confidence=str(payload.get("confidence", "unknown")),
            probable_cause=str(payload.get("probable_cause", "")),
            assessment=str(payload.get("assessment", "")),
        )
