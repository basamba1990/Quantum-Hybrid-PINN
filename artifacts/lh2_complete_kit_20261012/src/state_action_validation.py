"""Strict validation primitives for subcritical LH2 state-action inference.

This module never fabricates CFD evidence, uncertainty calibration, residuals or
safety decisions. Missing evidence returns UNVALIDATED/UNDETERMINED.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any, Iterable, Sequence

import numpy as np

from lh2_thermo_contract import LH2ThermoContract


@dataclass(frozen=True)
class StateAction:
    """One transition input for x[t+dt] = F_theta(x[t], a[t], dt) + eps[t]."""

    case_id: str
    time_s: float
    delta_t_s: float
    state: dict[str, float]
    action: dict[str, float]

    def validate(self, thermo: LH2ThermoContract | None = None) -> None:
        if not self.case_id.strip() or not math.isfinite(self.time_s) or self.time_s < 0:
            raise ValueError("case_id and non-negative finite time_s are required")
        if not math.isfinite(self.delta_t_s) or self.delta_t_s <= 0:
            raise ValueError("delta_t_s must be positive and finite")
        for name, values in (("state", self.state), ("action", self.action)):
            if not isinstance(values, dict) or not values:
                raise ValueError(f"{name} must be a non-empty mapping")
            if any(not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(float(v)) for v in values.values()):
                raise ValueError(f"{name} contains a non-finite or non-numeric value")
        if thermo is not None:
            if "pressure_abs_pa" not in self.state or "temperature_k" not in self.state:
                raise ValueError("state must contain pressure_abs_pa and temperature_k")
            thermo.state_from_pt(self.state["pressure_abs_pa"], self.state["temperature_k"])


@dataclass(frozen=True)
class ConformalCalibration:
    alpha: float
    absolute_residual_quantile_pa: float
    calibration_count: int
    method: str = "split_conformal_absolute_residual"

    def interval(self, prediction_pa: float) -> tuple[float, float]:
        if not math.isfinite(prediction_pa) or self.absolute_residual_quantile_pa < 0:
            raise ValueError("prediction and calibration radius must be finite")
        radius = self.absolute_residual_quantile_pa
        return prediction_pa - radius, prediction_pa + radius


def calibrate_absolute_pressure(
    predictions_pa: Sequence[float], references_pa: Sequence[float], alpha: float = 0.1
) -> ConformalCalibration:
    """Calibrate an absolute-error interval on an independent calibration split."""
    if not 0 < alpha < 1:
        raise ValueError("alpha must be strictly between 0 and 1")
    pred = np.asarray(predictions_pa, dtype=float)
    ref = np.asarray(references_pa, dtype=float)
    if pred.ndim != 1 or ref.ndim != 1 or pred.size != ref.size or pred.size < 2:
        raise ValueError("calibration arrays must be 1-D, equal length and contain >=2 samples")
    if not np.isfinite(pred).all() or not np.isfinite(ref).all():
        raise ValueError("calibration arrays must contain only finite values")
    residuals = np.abs(pred - ref)
    # Finite-sample split-conformal quantile: ceil((n+1)(1-alpha))/n.
    q_level = min(1.0, math.ceil((pred.size + 1) * (1 - alpha)) / pred.size)
    radius = float(np.quantile(residuals, q_level, method="higher"))
    return ConformalCalibration(alpha=float(alpha), absolute_residual_quantile_pa=radius, calibration_count=int(pred.size))


def coverage(predictions_pa: Sequence[float], references_pa: Sequence[float], calibration: ConformalCalibration) -> float:
    pred = np.asarray(predictions_pa, dtype=float)
    ref = np.asarray(references_pa, dtype=float)
    if pred.shape != ref.shape or pred.ndim != 1 or not np.isfinite(pred).all() or not np.isfinite(ref).all():
        raise ValueError("coverage arrays must be equal-shaped finite 1-D arrays")
    return float(np.mean(np.abs(pred - ref) <= calibration.absolute_residual_quantile_pa))


def _finite(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value))


def validate_state_action_evidence(evidence: dict[str, Any]) -> dict[str, Any]:
    """Return a server-authoritative validation decision; absent proof blocks promotion."""
    reasons: list[str] = []
    if not isinstance(evidence.get("oracle_run_id"), str) or not evidence["oracle_run_id"].strip():
        reasons.append("missing evidence: oracle_run_id")
    for key in ("state_action_contract", "calibration", "residuals", "comparison", "policy"):
        if not isinstance(evidence.get(key), dict):
            reasons.append(f"missing evidence: {key}")
    calibration = evidence.get("calibration") if isinstance(evidence.get("calibration"), dict) else {}
    for key in ("alpha", "radius_pa", "calibration_count", "method"):
        if not _finite(calibration.get(key)) and key != "method":
            reasons.append(f"missing or non-finite calibration.{key}")
        if key == "method" and not isinstance(calibration.get(key), str):
            reasons.append("missing calibration.method")
    residuals = evidence.get("residuals") if isinstance(evidence.get("residuals"), dict) else {}
    for key in ("mass", "momentum", "energy", "phase_change"):
        if not _finite(residuals.get(key)):
            reasons.append(f"missing or non-finite residuals.{key}")
    comparison = evidence.get("comparison") if isinstance(evidence.get("comparison"), dict) else {}
    for key in ("cfd_mae_pa", "cfd_rmse_pa", "cfd_bias_pa"):
        if not _finite(comparison.get(key)):
            reasons.append(f"missing or non-finite comparison.{key}")
    policy = evidence.get("policy") if isinstance(evidence.get("policy"), dict) else {}
    for key in ("rule_id", "version", "approved_by"):
        if not isinstance(policy.get(key), str) or not policy[key].strip():
            reasons.append(f"missing approved policy.{key}")
    if evidence.get("domain_status") != "SUBCRITICAL_VALIDATED_DOMAIN":
        reasons.append("thermodynamic domain is not explicitly subcritical")
    if evidence.get("oracle_independent") is not True:
        reasons.append("independent CFD oracle evidence is missing")
    if evidence.get("split_protocol") != "train_calibration_test_trajectory_disjoint":
        reasons.append("trajectory-disjoint train/calibration/test split is missing")
    return {
        "status": "VALIDATED" if not reasons else "UNVALIDATED",
        "decision": "ACTION_ELIGIBLE" if not reasons else "UNDETERMINED",
        "blocking_reasons": reasons,
        "rule": "x_t -> a_t -> F_theta(x_t,a_t,dt) -> p_abs -> calibrated_interval -> approved_policy",
    }


__all__ = [
    "StateAction",
    "ConformalCalibration",
    "calibrate_absolute_pressure",
    "coverage",
    "validate_state_action_evidence",
]
