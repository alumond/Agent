import json
import smtplib
import ssl
from email.message import EmailMessage
from typing import Any, Dict, List

from config import Config


def _format_message(decision: Dict[str, Any], config: Config) -> str:
    context = decision.get("context", {}) or {}
    actual = context.get("actual")
    target = context.get("target")
    variance = context.get("variance")
    percent_gap = context.get("percent_gap")
    row_date = context.get("row_date") or "not provided"
    duration_days = context.get("duration_days", 0)
    recurrence = context.get("recurrence", 0)
    trend = context.get("trend") or "not specified"
    confidence = context.get("confidence") or "not specified"
    probable_cause = context.get("probable_cause") or "No probable cause was provided."
    assessment = context.get("assessment") or "No detailed assessment was provided."

    return (
        f"M&E Performance Alert\n\n"
        f"Indicator: {decision.get('indicator')}\n"
        f"Decision Level: {decision.get('decision_level')}\n"
        f"Recommended Action: {decision.get('action_selected')}\n"
        f"Channel: {decision.get('channel')}\n"
        f"Recipients: {', '.join(decision.get('recipients', []))}\n\n"
        f"Why this decision was made\n"
        f"- Current value: {actual}\n"
        f"- Target value: {target}\n"
        f"- Variance: {variance}\n"
        f"- Percent gap: {percent_gap}%\n"
        f"- Reporting period: {row_date}\n"
        f"- Duration: {duration_days} day(s)\n"
        f"- Recurrence count: {recurrence}\n"
        f"- Trend: {trend}\n"
        f"- Confidence: {confidence}\n\n"
        f"Assessment\n"
        f"{assessment}\n\n"
        f"Probable Cause\n"
        f"{probable_cause}\n\n"
        f"Operational Meaning\n"
        f"This decision level was selected because the indicator is below its configured target "
        f"and the analyst assessment classified the deviation as {decision.get('decision_level')}. "
        f"The recommended action should be treated as the next escalation step for this performance gap.\n"
    )


def send_email(subject: str, body: str, recipients: List[str], config: Config) -> str:
    if not recipients:
        return "no recipients"

    if not config.smtp_server or not config.smtp_username or not config.smtp_password:
        return "smtp-not-configured"

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = config.email.sender
    message["To"] = ", ".join(recipients)
    message.set_content(body)

    context = ssl.create_default_context()
    try:
        with smtplib.SMTP(config.smtp_server, config.smtp_port) as server:
            server.starttls(context=context)
            server.login(config.smtp_username, config.smtp_password)
            server.send_message(message)
    except smtplib.SMTPAuthenticationError:
        return "smtp-auth-failed"
    except smtplib.SMTPException as exc:
        return f"smtp-failed:{exc.__class__.__name__}"

    return "sent"


def log_action(decision: Dict[str, Any]) -> str:
    print("--- Decision Execution ---")
    print(_format_message(decision, None))
    print("--------------------------")
    return "logged"


def execute_decision(decision: Dict[str, Any], config: Config) -> str:
    if decision.get("channel") == "email":
        subject = f"{config.email.subject_prefix} {decision.get('indicator')}"
        body = _format_message(decision, config)
        return send_email(subject, body, decision.get("recipients", []), config)

    return log_action(decision)
