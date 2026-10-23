import math
from typing import Any, Dict, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class AnalysisSubmissionRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    projectId: str = Field(..., alias="project_id")
    analysisId: str
    name: str
    transcription: Optional[str] = None
    description: Optional[str] = None
    userId: str
    scenario_type: Optional[str] = "H2_PIPELINE"
    scenario_inputs: Optional[Dict[str, Any]] = Field(default_factory=dict)

    @field_validator("projectId")
    @classmethod
    def validate_project_id(cls, value: str) -> str:
        """Reject missing, blank, or malformed project identifiers before queuing."""
        from uuid import UUID

        normalized = value.strip() if isinstance(value, str) else ""
        if not normalized:
            raise ValueError("project_id is required")
        try:
            UUID(normalized)
        except (ValueError, AttributeError, TypeError) as exc:
            raise ValueError("project_id must be a valid UUID") from exc
        return normalized

    @model_validator(mode="after")
    def validate_scenario_inputs(self):
        inputs = self.scenario_inputs or {}
        is_lh2_scenario = bool(self.scenario_type and "LH2" in self.scenario_type.upper())
        for fluid_key in ("fluid", "fluid_type"):
            fluid = inputs.get(fluid_key)
            if isinstance(fluid, str) and fluid.strip().upper().endswith("_PENDING_APPROVAL"):
                raise ValueError("Hydrogen composition is pending approval; analysis submission is blocked")

        if is_lh2_scenario and not any(inputs.get(key) for key in ("fluid", "fluid_type")):
            raise ValueError("An explicit hydrogen composition is required for LH2 analysis")

        for key in ("initial_temperature_K", "initial_pressure_bar_abs"):
            if is_lh2_scenario and key not in inputs:
                raise ValueError(f"{key} is required for LH2 analysis")
            if key not in inputs:
                continue
            value = inputs[key]
            if isinstance(value, bool):
                raise ValueError(f"{key} must be a finite positive number")
            try:
                numeric_value = float(value)
            except (TypeError, ValueError) as exc:
                raise ValueError(f"{key} must be a finite positive number") from exc
            if not math.isfinite(numeric_value) or numeric_value <= 0:
                raise ValueError(f"{key} must be a finite positive number")

        return self
