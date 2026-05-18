# AGENTS.md

## Purpose

This repository is a design/specification document for an M&E decision agent system, not a complete application. The root file `AGENTS_OPENAI.md` is the primary source of truth for system architecture and agent behavior.

## What an AI coding agent should know

- The repo defines a layered agent architecture: Workflow, Agents, Tools.
- There are three reasoning agents:
  - **Watcher**: observes data sources, validates inputs, and detects anomalies.
  - **Analyst**: interprets deviations, assesses severity/trend/probable causes, and produces structured analysis.
  - **Decision Maker**: chooses actions, selects channels and recipients, and triggers execution tools.
- Execution is handled by deterministic tools; agents should not execute actions directly.
- The design uses OpenAI calls with `gpt-4o` and separates assessment from decision-making into two prompts.

## How to work in this repo

- Treat `AGENTS_OPENAI.md` as the core spec. Link back to it rather than duplicating large sections.
- If asked to implement code, verify requirements and infer the system design from the spec before generating scaffolding.
- Avoid inventing additional architecture beyond what is described in `AGENTS_OPENAI.md`.
- Preserve the separation between observation, analysis, and decision in any implementation.

## Useful file

- `AGENTS_OPENAI.md` — full design document for the M&E decision agent system.
