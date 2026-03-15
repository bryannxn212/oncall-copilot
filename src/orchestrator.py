from __future__ import annotations

import asyncio
import logging
import os
import time

from anthropic import AsyncAnthropic
from openai import AsyncOpenAI

from src.agents import TriageAgent, SummaryAgent, CommsAgent, PIRAgent
from src.models import IncidentPayload, CopilotResponse, TriageOutput, SummaryOutput, CommsOutput, PIROutput

logger = logging.getLogger(__name__)


def _build_client():
    lm_studio_url = os.environ.get("LM_STUDIO_BASE_URL")
    if lm_studio_url:
        model = os.environ.get("LM_STUDIO_MODEL", "local-model")
        client = AsyncOpenAI(base_url=f"{lm_studio_url.rstrip('/')}/v1", api_key="lm-studio")
        # Default to 1 for local models — most can't handle parallel inference
        concurrency = int(os.environ.get("LM_STUDIO_CONCURRENCY", "1"))
        logger.info("Using LM Studio at %s — model=%s concurrency=%d", lm_studio_url, model, concurrency)
        return client, model, concurrency

    model = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-4-6")
    client = AsyncAnthropic()
    logger.info("Using Anthropic API — model=%s", model)
    return client, model, 4  # Anthropic API handles full concurrency fine


async def process_incident(incident: IncidentPayload) -> CopilotResponse:
    client, model, concurrency = _build_client()

    logger.info(
        "Processing incident %s (severity=%s) with model=%s",
        incident.incident_id,
        incident.severity,
        model,
    )

    start = time.monotonic()

    agents = [
        TriageAgent(client, model),
        SummaryAgent(client, model),
        CommsAgent(client, model),
        PIRAgent(client, model),
    ]

    sem = asyncio.Semaphore(concurrency)

    async def run_with_sem(agent):
        async with sem:
            return await agent.run(incident)

    results = await asyncio.gather(
        *[run_with_sem(a) for a in agents],
        return_exceptions=True,
    )

    elapsed = time.monotonic() - start
    logger.info("All agents completed in %.2fs", elapsed)

    merged: dict = {}
    errors: list[str] = []

    agent_names = ["TriageAgent", "SummaryAgent", "CommsAgent", "PIRAgent"]
    for name, result in zip(agent_names, results):
        if isinstance(result, Exception):
            logger.error("[%s] Failed: %s", name, result)
            errors.append(f"{name}: {result}")
        elif isinstance(result, dict):
            merged.update(result)

    return CopilotResponse(
        incident_id=incident.incident_id,
        triage=TriageOutput(**merged["triage"]) if "triage" in merged else None,
        summary=SummaryOutput(**merged["summary"]) if "summary" in merged else None,
        comms=CommsOutput(**merged["comms"]) if "comms" in merged else None,
        pir=PIROutput(**merged["pir"]) if "pir" in merged else None,
        errors=errors,
    )
