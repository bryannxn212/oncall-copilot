from __future__ import annotations

import json
import logging
import re
from abc import ABC
from typing import Union

from anthropic import AsyncAnthropic
from openai import AsyncOpenAI

from src.models import IncidentPayload

logger = logging.getLogger(__name__)

AnyClient = Union[AsyncAnthropic, AsyncOpenAI]


class BaseAgent(ABC):
    SYSTEM_PROMPT: str = ""
    OUTPUT_KEY: str = ""

    def __init__(self, client: AnyClient, model: str) -> None:
        self.client = client
        self.model = model

    async def run(self, incident: IncidentPayload) -> dict:
        agent_name = self.__class__.__name__
        logger.info("[%s] Starting", agent_name)

        if isinstance(self.client, AsyncAnthropic):
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=2048,
                system=self.SYSTEM_PROMPT,
                messages=[{"role": "user", "content": incident.model_dump_json()}],
            )
            raw = response.content[0].text
        else:
            # OpenAI-compatible (LM Studio, Ollama, etc.)
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.SYSTEM_PROMPT},
                    {"role": "user", "content": incident.model_dump_json()},
                ],
            )
            raw = response.choices[0].message.content

        logger.info("[%s] Received response (%d chars)", agent_name, len(raw))

        parsed = self._parse_json(raw, agent_name)
        return {self.OUTPUT_KEY: parsed}

    def _parse_json(self, text: str, agent_name: str) -> dict:
        # Try direct parse first
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass

        # Extract JSON from markdown code block
        match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                pass

        # Find first { ... } block
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError:
                pass

        logger.error("[%s] Failed to parse JSON from response: %s", agent_name, text[:200])
        raise ValueError(f"{agent_name} returned non-JSON output")
