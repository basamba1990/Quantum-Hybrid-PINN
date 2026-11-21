#!/usr/bin/env python3
"""Validate a laminar-pipe CFD result JSON using stdlib only.

Usage: python3 verifier/verify.py submission/result.json
Exit codes: 0=PASS, 1=FAIL, 2=usage or unreadable input.
This verifies the submitted summary, not the truth of the underlying CFD run.
"""
from __future__ import annotations
import json
import math
import sys
from pathlib import Path
from typing import Any

CASE_ID = "laminar_pipe_v1"
EXPECTED = {
    "diameter_m": 0.010,
    "length_m": 1.000,
    "density_kg_m3": 1000.0,
    "dynamic_viscosity_Pa_s": 0.001,
    "mean_velocity_m_s": 0.010,
}
# Tolerances calibrated on a real OpenFOAM v2512 run of the reference case
# (wedge, 9600 cells, simpleFoam, 5000 iterations; see submission/report.md):
#   pressure drop measured 3.2051 Pa vs 3.2 Pa analytical  -> +0.159 %
#   mass flow measured 7.8440e-4 kg/s vs 7.8540e-4 nominal  -> -0.127 %
#   relative mass imbalance measured                        -> 9.2e-11
#   worst final residual (Uz) measured                      -> 4.42e-7
# Each gate keeps a wide margin over the measured error while still rejecting
# physically wrong answers (e.g. a 10 % pressure error fails).
PRESSURE_REL_TOL = 0.05        # 31x the measured 0.159 % deviation
MASS_FLOW_REL_TOL = 0.02       # 16x the measured 0.127 % deviation
MASS_BALANCE_REL_TOL = 0.005   # 5e10x the measured imbalance, still strict
REYNOLDS_REL_TOL = 0.01        # 8x the measured 0.127 % deviation
MAX_RESIDUAL = 1.0e-5          # 23x the worst measured final residual
INPUT_REL_TOL = 1.0e-8

class ValidationError(Exception):
    pass

def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValidationError(message)

def obj(value: Any, name: str) -> dict:
    require(isinstance(value, dict), f"{name} must be a JSON object")
    return value

def number(container: dict, key: str, path: str) -> float:
    require(key in container, f"Missing required field: {path}.{key}")
    value = container[key]
    require(isinstance(value, (int, float)) and not isinstance(value, bool),
            f"{path}.{key} must be a number")
    value = float(value)
    require(math.isfinite(value), f"{path}.{key} must be finite")
    return value

def near(actual: float, expected: float, rel_tol: float, label: str) -> None:
    scale = max(abs(expected), 1e-30)
    err = abs(actual - expected) / scale
    require(err <= rel_tol,
            f"{label} outside tolerance: actual={actual:.8g}, expected={expected:.8g}, "
            f"relative_error={err:.3%}, allowed={rel_tol:.1%}")

def validate(data: Any) -> list[str]:
    root = obj(data, "root")
    require(root.get("schema_version") == "1.0", "schema_version must be '1.0'")
    require(root.get("case_id") == CASE_ID, f"case_id must be '{CASE_ID}'")

    geometry = obj(root.get("geometry"), "geometry")
    fluid = obj(root.get("fluid"), "fluid")
    flow = obj(root.get("flow"), "flow")
    solver = obj(root.get("solver"), "solver")
    results = obj(root.get("results"), "results")

    checks = [
        (geometry, "diameter_m", EXPECTED["diameter_m"], "geometry"),
        (geometry, "length_m", EXPECTED["length_m"], "geometry"),
        (fluid, "density_kg_m3", EXPECTED["density_kg_m3"], "fluid"),
        (fluid, "dynamic_viscosity_Pa_s", EXPECTED["dynamic_viscosity_Pa_s"], "fluid"),
        (flow, "mean_velocity_m_s", EXPECTED["mean_velocity_m_s"], "flow"),
    ]
    for section, key, expected, label in checks:
        value = number(section, key, label)
        require(value > 0, f"{label}.{key} must be positive")
        near(value, expected, INPUT_REL_TOL, f"{label}.{key}")

    D = number(geometry, "diameter_m", "geometry")
    L = number(geometry, "length_m", "geometry")
    rho = number(fluid, "density_kg_m3", "fluid")
    mu = number(fluid, "dynamic_viscosity_Pa_s", "fluid")
    U = number(flow, "mean_velocity_m_s", "flow")
    expected_re = rho * U * D / mu
    expected_dp = 32.0 * mu * U * L / (D * D)
    area = math.pi * D * D / 4.0
    expected_mdot = rho * U * area

    re = number(results, "reynolds_number", "results")
    dp = number(results, "pressure_drop_Pa", "results")
    mdot_in = number(results, "inlet_mass_flow_kg_s", "results")
    mdot_out = number(results, "outlet_mass_flow_kg_s", "results")
    require(re > 0 and dp > 0 and mdot_in > 0 and mdot_out > 0,
            "Reynolds number, pressure drop, and mass flow rates must be positive")
    near(re, expected_re, REYNOLDS_REL_TOL, "results.reynolds_number")
    near(dp, expected_dp, PRESSURE_REL_TOL, "results.pressure_drop_Pa vs analytical Poiseuille reference")
    near(mdot_in, expected_mdot, MASS_FLOW_REL_TOL, "results.inlet_mass_flow_kg_s vs specified flow")
    near(mdot_out, expected_mdot, MASS_FLOW_REL_TOL, "results.outlet_mass_flow_kg_s vs specified flow")
    balance = abs(mdot_in - mdot_out) / max(abs(mdot_in), abs(mdot_out), 1e-30)
    require(balance <= MASS_BALANCE_REL_TOL,
            f"mass conservation error {balance:.3%} exceeds {MASS_BALANCE_REL_TOL:.1%}")

    require(solver.get("name") == "simpleFoam", "solver.name must be 'simpleFoam'")
    require(isinstance(solver.get("version"), str) and solver["version"].strip(),
            "solver.version must be a non-empty string")
    require(solver.get("converged") is True, "solver.converged must be true")
    residuals = obj(solver.get("final_residuals"), "solver.final_residuals")
    required_residuals = ("p", "U")
    for key in required_residuals:
        r = number(residuals, key, "solver.final_residuals")
        require(0 <= r <= MAX_RESIDUAL,
                f"final residual {key}={r:.3g} exceeds {MAX_RESIDUAL:.1e}")

    return [
        f"Re = {re:.4g} (expected {expected_re:.4g})",
        f"delta_p = {dp:.6g} Pa (analytic reference {expected_dp:.6g} Pa; tolerance {PRESSURE_REL_TOL:.0%})",
        f"mass balance error = {balance:.3%}",
        f"final residuals p={residuals['p']:.3g}, U={residuals['U']:.3g}",
    ]

def main() -> int:
    if len(sys.argv) != 2:
        print(f"Usage: {Path(sys.argv[0]).name} PATH_TO_RESULT_JSON", file=sys.stderr)
        return 2
    path = Path(sys.argv[1])
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        details = validate(data)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"FAIL: cannot read valid JSON: {exc}", file=sys.stderr)
        return 2
    except ValidationError as exc:
        print(f"FAIL: {exc}")
        return 1
    print("PASS: result summary satisfies all configured checks")
    for line in details:
        print(f"  - {line}")
    print("NOTE: JSON checks alone do not prove the solver run or submitted case is authentic.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
