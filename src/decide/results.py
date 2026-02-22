"""Pydantic models for simulation results."""

from __future__ import annotations

import json

from pydantic import BaseModel


class OutcomeResult(BaseModel):
    """Metrics for a single outcome."""

    name: str
    mean: float
    std: float
    min: float
    max: float
    quantiles: dict[str, float]  # e.g. {"P10": ..., "P50": ..., "P90": ...}


class ConstraintResult(BaseModel):
    """Violation summary for a single constraint."""

    name: str
    severity: str
    violation_rate: float  # 0.0 to 1.0


class SensitivityEntry(BaseModel):
    """Spearman correlation between an assumption and an outcome."""

    assumption: str
    outcome: str
    rho: float


class SimulationMeta(BaseModel):
    """Metadata about the simulation run."""

    decision_name: str
    n: int
    seed: int


class Results(BaseModel):
    """Full simulation results."""

    meta: SimulationMeta
    outcomes: list[OutcomeResult]
    sensitivity: list[SensitivityEntry]
    constraints: list[ConstraintResult]

    def to_json(self, indent: int = 2) -> str:
        return self.model_dump_json(indent=indent)

    def to_dict(self) -> dict:
        return self.model_dump()
