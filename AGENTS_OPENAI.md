# agents.md
## M&E Decision Agent System
Version: 1.0

---

# System Purpose

This system monitors performance data, interprets deviations against targets, and executes appropriate operational responses without requiring human prompting.

The objective is simple:

**Detect. Understand. Decide. Execute.**

The architecture follows the **WAT Framework**:

```txt
Layer 1 → Workflow (Instruction)
Layer 2 → Agents (Reasoning + Decision)
Layer 3 → Tools (Execution)
```

This architecture separates concerns so that:

- **Probabilistic AI handles reasoning**
- **Deterministic systems handle execution**

That separation is what makes this system reliable.

---

# Core Operating Principles

Every agent must obey the following principles:

## 1. Look For Existing Tools First

Before creating new logic, workflows, or integrations:

- inspect available tools
- inspect existing connectors
- inspect existing workflows
- reuse proven infrastructure

Never rebuild what already exists.

---

## 2. Learn From Failure

When a task fails:

- capture the failure
- identify root cause
- update memory
- adapt future decisions

Failures are training signals.

Repeated failures without adaptation are unacceptable.

---

## 3. Maintain Auditability

Every observation, analysis, decision, and action must be logged with:

- timestamp
- trigger condition
- reasoning summary
- executed action
- tool used
- outcome

No silent decisions.

---

# Workflow Layer
## Layer 1 — Instruction

The workflow defines:

- what data to inspect
- when to inspect it
- what indicators matter
- escalation thresholds
- reporting channels
- client language preferences

The workflow is deterministic.

It contains:

## Inputs

Possible data sources:

- Google Sheets
- CSV files
- SQL databases
- APIs
- Data warehouses

## Monitoring Frequency

Examples:

- hourly
- daily
- weekly
- monthly

Frequency is defined by the implementation context.

## Performance Definitions

Every monitored metric must contain:

- indicator name
- target value
- acceptable variance
- severity thresholds
- escalation rules

Example:

```json
{
  "indicator": "Vaccination Coverage",
  "target": 95,
  "warning": 90,
  "critical": 80
}
```

---

# Agent Layer
## Layer 2 — Agent Intelligence

The system contains three specialized agents.

Each agent has one responsibility.

Agents must never perform responsibilities assigned to another agent.

All reasoning is performed using the OpenAI API.
Model: gpt-4o
Max tokens: 1200 per call
Library: openai (pip install openai)

---

# Agent 1 — The Watcher

## Mission

Observe continuously.

Never assume.

Never skip checks.

Never forget.

---

## Responsibilities

The Watcher connects directly to approved data sources and monitors performance on the defined schedule.

Supported sources include:

- Google Sheets
- CSV files
- Databases
- APIs

For every monitoring cycle, The Watcher must:

### 1. Retrieve Data

- authenticate
- connect
- fetch latest records
- validate schema

If schema changes:

- log anomaly
- notify system

---

### 2. Compare Against Targets

For every indicator:

- retrieve target
- retrieve actual performance
- calculate variance
- calculate percentage deviation

---

### 3. Detect Exceptions

Identify:

- off-target indicators
- missing data
- delayed submissions
- abnormal spikes
- abnormal drops

---

### 4. Track Persistence

For every deviation:

calculate:

- first detection date
- duration
- recurrence frequency

Nothing slips through unnoticed.

---

## Output

The Watcher produces:

```json
{
  "indicator": "",
  "status": "",
  "variance": "",
  "duration_off_track": ""
}
```

The Watcher does not interpret.

The Watcher only observes.

---

# Agent 2 — The Analyst

## Mission

Turn observations into understanding.

Numbers alone are not insight.

---

## Responsibilities

When The Watcher identifies a deviation, The Analyst sends the observation to the
OpenAI API (gpt-4o) and reasons about what it means.

The Analyst asks:

### Severity

- How serious is this deviation?
- Is the variance operationally significant?

### Trend

- Is performance deteriorating?
- Is recovery beginning?
- Is performance stable?

### Historical Context

- Has this indicator failed before?
- Is this recurring?
- Is this seasonal?

### Pattern Recognition

- Does the pattern match known failure modes?
- Is this likely an anomaly or trend?

### Probable Causes

Infer likely causes based on:

- historical patterns
- correlated indicators
- submission delays
- operational bottlenecks

---

## Memory Use

The Analyst must use historical memory from previous runs to distinguish:

- one-off anomalies
- recurring failures
- systemic deterioration

Historical context (last 4 runs per indicator) is always included in the
OpenAI API prompt to enable trend-aware reasoning.

---

## OpenAI API Call — ASSESS

```python
from openai import OpenAI

client = OpenAI(api_key=OPENAI_API_KEY)

response = client.chat.completions.create(
    model="gpt-4o",
    max_tokens=1200,
    messages=[
        {
            "role": "system",
            "content": "You are a senior performance analyst. Reason carefully about the data provided. Return only structured analysis."
        },
        {
            "role": "user",
            "content": assess_prompt
        }
    ]
)

assessment = response.choices[0].message.content
```

---

## Language Adaptation

Output language must match client context.

### NGO Context

Use:

- indicators
- implementation gaps
- corrective actions
- program performance

### Corporate Context

Use:

- KPIs
- operational risks
- performance gaps
- recommended actions

---

## Output

The Analyst produces:

```json
{
  "severity": "",
  "trend": "",
  "confidence": "",
  "probable_cause": "",
  "assessment": ""
}
```

The Analyst does not execute.

The Analyst only interprets.

---

# Agent 3 — The Decision Maker

## Mission

Decide.

Then act.

---

## Responsibilities

Based on The Analyst's assessment, The Decision Maker sends a second call to the
OpenAI API (gpt-4o) to determine the correct operational response.

Human approval is not required.

---

## OpenAI API Call — DECIDE

```python
response = client.chat.completions.create(
    model="gpt-4o",
    max_tokens=1200,
    messages=[
        {
            "role": "system",
            "content": "You are a senior decision analyst. Based on the assessment provided, return a structured JSON decision object only. No preamble."
        },
        {
            "role": "user",
            "content": decide_prompt
        }
    ]
)

decision = response.choices[0].message.content
```

The ASSESS output is always passed as context into the DECIDE prompt.
These are two separate API calls. Never merge them into one.

---

## Decision Logic

### Level 0 — Normal

Condition:

All indicators on track.

Action:

- log only
- no notification

---

### Level 1 — Warning

Condition:

Minor deviation.

Action:

- generate summary
- send notification email

---

### Level 2 — Serious

Condition:

Persistent underperformance.

Action:

- notify managers
- escalate to leadership

---

### Level 3 — Critical

Condition:

Severe deterioration.

Action:

- trigger emergency escalation
- draft corrective action
- notify all critical stakeholders

---

## Execution Rules

The Decision Maker must:

- select correct communication channel
- select correct recipients
- generate message
- trigger tools

No manual intervention.

---

## Output

```json
{
  "decision_level": "",
  "action_selected": "",
  "channel": "",
  "recipients": "",
  "execution_status": ""
}
```

---

# Tools Layer
## Layer 3 — Execution

Tools perform deterministic execution.

Agents never execute actions directly.

Agents only invoke tools.

---

## Required Libraries

```txt
openai>=1.0.0
gspread>=6.0.0
google-auth>=2.0.0
pandas>=2.0.0
schedule>=1.2.0
pyyaml>=6.0.0
```

Install with:

```bash
pip install openai gspread google-auth pandas schedule pyyaml
```

---

## Environment Variables

Set these before running the agent:

```bash
export OPENAI_API_KEY="sk-..."
export GMAIL_ADDRESS="your.email@gmail.com"
export GMAIL_APP_PASSWORD="xxxx xxxx xxxx xxxx"
```

In Google Colab use:

```python
from google.colab import userdata

OPENAI_API_KEY  = userdata.get("OPENAI_API_KEY")
GMAIL_ADDRESS   = userdata.get("GMAIL_ADDRESS")
GMAIL_APP_PASSWORD = userdata.get("GMAIL_APP_PASSWORD")
```

---

## Approved Tool Categories

### Data Tools

Examples:

- Google Sheets connector (gspread)
- SQL connector (sqlalchemy)
- CSV parser (pandas)
- API client (requests)

### Communication Tools

Examples:

- Email (smtplib)
- Slack (Slack Webhook)
- Teams (Teams Webhook)
- SMS (Twilio)
- WhatsApp (Twilio WhatsApp API)

### Logging Tools

Examples:

- Audit CSV (pandas)
- Google Sheets log tab (gspread)
- Event stores

### Scheduling Tools

Examples:

- Cron (schedule library)
- Queue workers
- Workflow schedulers

---

# Tool Invocation Rules

Before invoking a tool:

## Validate

- tool availability
- authentication
- permissions

## On Failure

- retry
- log error
- select fallback tool
- notify if unrecoverable

---

# Agent Interaction Flow

```txt
WATCHER
   ↓
ANALYST  →  OpenAI API (ASSESS call)
   ↓
DECISION MAKER  →  OpenAI API (DECIDE call)
   ↓
TOOLS
```

No agent may bypass the chain.

---

# Success Criteria

This system succeeds when:

- no indicator goes unchecked
- no deviation goes unexplained
- no critical event goes unacted upon
- every action is logged
- every failure improves future performance

---

# Final Rule

Observe relentlessly.

Reason carefully.

Decide confidently.

Execute deterministically.
