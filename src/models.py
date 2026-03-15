from __future__ import annotations

from typing import Any
from pydantic import BaseModel, Field


class IncidentPayload(BaseModel):
    incident_id: str
    severity: str  # SEV1, SEV2, SEV3, SEV4
    title: str
    alerts: list[dict[str, Any]] = Field(default_factory=list)
    logs: list[str] = Field(default_factory=list)
    metrics: dict[str, Any] = Field(default_factory=dict)
    runbook: str = ""


class TriageOutput(BaseModel):
    root_cause: str
    confidence: float  # 0.0–1.0
    priority: str  # P0–P3
    actions: list[str]
    runbook_alignment: str


class SummaryOutput(BaseModel):
    narrative: str
    status: str  # ONGOING | MITIGATED | RESOLVED
    affected_systems: list[str]
    duration_estimate: str


class CommsOutput(BaseModel):
    slack_update: str
    stakeholder_brief: str


class PIROutput(BaseModel):
    timeline: list[dict[str, str]]  # [{"time": ..., "event": ...}]
    customer_impact: str
    prevention_actions: list[str]
    lessons_learned: str


class CopilotResponse(BaseModel):
    incident_id: str
    triage: TriageOutput | None = None
    summary: SummaryOutput | None = None
    comms: CommsOutput | None = None
    pir: PIROutput | None = None
    errors: list[str] = Field(default_factory=list)
