# M&E Decision Agent

This repository contains a minimal Python implementation of a Monitoring & Evaluation decision agent system that follows the Watcher / Analyst / Decision Maker architecture.

## Setup

1. Install dependencies:

   ```bash
   python3 -m pip install -r requirements.txt
   ```

2. Copy and edit the environment file:

   ```bash
   cp .env.example .env
   ```

3. Update `.env` with your Gemini key, Google service account credentials path, and email SMTP settings.

4. Update `config.yaml` with your Google Sheet URL, worksheet, columns, client type, and recipient groups.

## Google Sheet structure

The sheet can use custom headers, and the configuration maps them into the Watcher.

For the current sheet, the configuration uses:

- `Employee Name` as the indicator
- `KPI Score (%)` as the actual performance value
- `Year` and `Quarter` as the row date context

The agent can also use a default target value instead of an explicit `target` column. In `config.yaml`, `default_target_value` is set to `80.0` for the current setup.

The Watcher compares `actual` against the configured target and detects off-track indicators.

## Email alerts

When a row is off track, the email includes both the decision and the context behind it:

- current value versus target
- variance and percent gap
- reporting period
- duration and recurrence
- trend and confidence
- analyst assessment
- probable cause

This gives recipients the reason for the decision level instead of only receiving a short status line.

## Run

Before running, make sure your Google Cloud project has the Generative Language API enabled:

- https://console.developers.google.com/apis/api/generativelanguage.googleapis.com/overview

Then run:

```bash
python3 src/main.py
```

## Row update trigger

To watch for row updates and send email only when a changed row is off track, first record the current sheet state:

```bash
python3 src/trigger.py --baseline
```

Then start the polling trigger:

```bash
python3 src/trigger.py --interval 60
```

To keep it running in the background on this machine:

```bash
screen -dmS agentss-trigger sh -lc 'cd /Users/admin/Downloads/AGENTss && python3 src/trigger.py --interval 60 >> trigger.log 2>> trigger.err.log'
```

To stop it:

```bash
screen -S agentss-trigger -X quit
```

The trigger checks the sheet every 60 seconds. It only processes rows whose watched values changed, whose current status is off track, and whose exact current row state has not already been alerted.

## File overview

- `src/agents/watcher.py` — reads Google Sheets and creates observations.
- `src/agents/analyst.py` — sends observations and history to Gemini for structured assessment.
- `src/agents/decision_maker.py` — decides the appropriate response and invokes deterministic tools.
- `src/tools/executor.py` — handles notification and logging execution.
- `src/storage.py` — stores observation, assessment, and decision history in SQLite.
- `src/config.py` — loads configuration from YAML and environment variables.
- `src/trigger.py` — polls Google Sheets for changed rows and runs the agent chain only when alert criteria are met.
