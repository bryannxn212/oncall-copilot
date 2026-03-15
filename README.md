# On-Call Copilot

An AI-powered incident management system that runs 4 specialized agents **in parallel** to process raw incident signals and produce triage, summary, communications, and post-incident reports — typically in under 10 seconds.

Built with the [Anthropic Python SDK](https://github.com/anthropics/anthropic-sdk-python) and FastAPI. This is an Anthropic SDK port of the Microsoft Agent Framework "On-Call Copilot" pattern.

## Architecture

```
POST /process (IncidentPayload)
        │
        ▼
   orchestrator.py
        │
   asyncio.gather()
   ┌────┼────┬────┐
   ▼    ▼    ▼    ▼
Triage Summary Comms PIR
Agent  Agent  Agent Agent
   └────┼────┴────┘
        ▼
  CopilotResponse (merged)
```

All 4 agents call `claude-sonnet-4-6` concurrently — the total latency equals the slowest single agent, not the sum.

## Agents

| Agent | Role | Output Key |
|-------|------|------------|
| **Triage** | Root cause analysis, confidence scores, P0–P3 actions, runbook alignment | `triage` |
| **Summary** | Incident narrative, current status (ONGOING/MITIGATED/RESOLVED) | `summary` |
| **Comms** | Slack channel update + non-technical stakeholder brief | `comms` |
| **PIR** | Post-incident report: timeline, customer impact, prevention actions | `pir` |

## Setup

### 1. Install dependencies

```bash
cd oncall-copilot
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env and set your ANTHROPIC_API_KEY
```

### 3. Run the server

```bash
# From the oncall-copilot/ directory:
uvicorn src.server:app --reload --port 8000
```

### 4. Open the UI

Visit [http://localhost:8000](http://localhost:8000) — the demo UI pre-fills the sample incident.

## API

### `POST /process`

Accepts an `IncidentPayload` JSON body, returns a `CopilotResponse`.

**Request:**
```json
{
  "incident_id": "INC-2024-0847",
  "severity": "SEV1",
  "title": "Primary database cluster unresponsive",
  "alerts": [...],
  "logs": [...],
  "metrics": {...},
  "runbook": "..."
}
```

**Response:**
```json
{
  "incident_id": "INC-2024-0847",
  "triage": {
    "root_cause": "...",
    "confidence": 0.92,
    "priority": "P0",
    "actions": ["...", "...", "..."],
    "runbook_alignment": "..."
  },
  "summary": { "narrative": "...", "status": "ONGOING", "affected_systems": [...], "duration_estimate": "..." },
  "comms": { "slack_update": "...", "stakeholder_brief": "..." },
  "pir": { "timeline": [...], "customer_impact": "...", "prevention_actions": [...], "lessons_learned": "..." },
  "errors": []
}
```

### `GET /health`

Returns `{"status": "ok", "model": "claude-sonnet-4-6"}`.

## CLI Testing

```bash
# Process sample incident
curl -X POST http://localhost:8000/process \
  -H "Content-Type: application/json" \
  -d @examples/sample_incident.json | python -m json.tool

# Health check
curl http://localhost:8000/health
```

## Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `ANTHROPIC_API_KEY` | *(required)* | Your Anthropic API key |
| `ANTHROPIC_MODEL` | `claude-sonnet-4-6` | Model to use for all agents |

## Project Structure

```
oncall-copilot/
├── src/
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── base_agent.py        # Async API call + JSON parsing with retry
│   │   ├── triage_agent.py
│   │   ├── summary_agent.py
│   │   ├── comms_agent.py
│   │   └── pir_agent.py
│   ├── orchestrator.py          # asyncio.gather() coordinator
│   ├── models.py                # Pydantic models
│   └── server.py                # FastAPI server
├── ui/
│   └── index.html               # Single-file demo UI
├── examples/
│   └── sample_incident.json     # SEV1 DB connection exhaustion scenario
├── requirements.txt
├── .env.example
└── README.md
```

## Comparison: Microsoft vs Anthropic

| Microsoft Version | This Implementation |
|-------------------|---------------------|
| Azure OpenAI Model Router | `claude-sonnet-4-6` (via `ANTHROPIC_MODEL`) |
| `ConcurrentBuilder` | `asyncio.gather()` |
| `DefaultAzureCredential` | `ANTHROPIC_API_KEY` env var |
| Microsoft Agent Framework | `anthropic` Python SDK (`AsyncAnthropic`) |
| Foundry Hosted Agent | FastAPI + uvicorn |
| `azd up` | `pip install -r requirements.txt && uvicorn src.server:app` |
