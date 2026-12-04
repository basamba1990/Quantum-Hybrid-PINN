#!/usr/bin/env python3
"""Re-check the archived OpenFOAM laminar-pipe evidence using Python stdlib only.

This script does NOT run OpenFOAM. It recalculates analytical references,
checks the archived CFD summary against documented tolerances, and confirms
that the four archived solver logs are present and ended normally.
Run from any working directory:
    python3 tools/reproduce_laminar_pipe_evidence.py
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / "pilot_case" / "FRONTIER-LAMINAR-PIPE"
RESULT_PATH = CASE / "submission" / "result.json"
LOG_DIR = CASE / "submission" / "logs"

PRESSURE_REL_TOL = 0.05
MASS_FLOW_REL_TOL = 0.02
REYNOLDS_REL_TOL = 0.01
MASS_BALANCE_REL_TOL = 0.005
MAX_RESIDUAL = 1e-5


class EvidenceError(Exception):
    """Raised when archived evidence is missing or outside declared checks."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise EvidenceError(message)


def close_rel(actual: float, expected: float, tolerance: float, label: str) -> float:
    error = abs(actual - expected) / max(abs(expected), 1e-30)
    require(error <= tolerance,
            f"{label}: relative error {error:.4%} exceeds {tolerance:.2%}")
    return error


def main() -> int:
    try:
        data = json.loads(RESULT_PATH.read_text(encoding="utf-8"))
        require(data.get("schema_version") == "1.0", "unexpected result schema")
        require(data.get("case_id") == "laminar_pipe_v1", "unexpected case_id")

        geometry = data["geometry"]
        fluid = data["fluid"]
        flow = data["flow"]
        solver = data["solver"]
        results = data["results"]

        diameter = float(geometry["diameter_m"])
        length = float(geometry["length_m"])
        density = float(fluid["density_kg_m3"])
        viscosity = float(fluid["dynamic_viscosity_Pa_s"])
        velocity = float(flow["mean_velocity_m_s"])
        require(min(diameter, length, density, viscosity, velocity) > 0,
                "physical inputs must be positive")

        area = math.pi * diameter**2 / 4.0
        expected_re = density * velocity * diameter / viscosity
        expected_dp = 32.0 * viscosity * velocity * length / diameter**2
        expected_mdot = density * area * velocity

        re_error = close_rel(float(results["reynolds_number"]), expected_re,
                             REYNOLDS_REL_TOL, "Reynolds number")
        dp_error = close_rel(float(results["pressure_drop_Pa"]), expected_dp,
                             PRESSURE_REL_TOL, "pressure drop vs Poiseuille reference")
        mdot_in = float(results["inlet_mass_flow_kg_s"])
        mdot_out = float(results["outlet_mass_flow_kg_s"])
        close_rel(mdot_in, expected_mdot, MASS_FLOW_REL_TOL, "inlet mass flow")
        close_rel(mdot_out, expected_mdot, MASS_FLOW_REL_TOL, "outlet mass flow")
        imbalance = abs(mdot_in - mdot_out) / max(abs(mdot_in), abs(mdot_out), 1e-30)
        require(imbalance <= MASS_BALANCE_REL_TOL,
                f"mass imbalance {imbalance:.4%} exceeds {MASS_BALANCE_REL_TOL:.2%}")

        require(solver.get("name") == "simpleFoam", "solver is not simpleFoam")
        require(solver.get("version") == "OpenFOAM-v2512", "unexpected solver version")
        require(solver.get("converged") is True, "archived summary is not marked converged")
        residuals = solver["final_residuals"]
        for field in ("p", "U"):
            residual = float(residuals[field])
            require(math.isfinite(residual) and 0 <= residual <= MAX_RESIDUAL,
                    f"residual {field}={residual:g} exceeds {MAX_RESIDUAL:g}")

        required_logs = ("blockMesh.log", "checkMesh.log", "simpleFoam.log", "postProcess.log")
        for filename in required_logs:
            path = LOG_DIR / filename
            require(path.is_file() and path.stat().st_size > 0, f"missing/empty log: {path}")
            text = path.read_text(encoding="utf-8", errors="replace")
            require("End" in text, f"normal End marker missing from {filename}")
        mesh_log = (LOG_DIR / "checkMesh.log").read_text(encoding="utf-8", errors="replace")
        require("Mesh OK" in mesh_log, "checkMesh log does not contain 'Mesh OK'")
        solver_log = (LOG_DIR / "simpleFoam.log").read_text(encoding="utf-8", errors="replace")
        require("Time = 5000" in solver_log, "simpleFoam log does not show Time = 5000")

        print("PASS: archived laminar-pipe evidence satisfies the documented checks")
        print(f"  case: {data['case_id']} | {solver['name']} {solver['version']}")
        print(f"  analytical reference: Re={expected_re:.6g}, delta_p={expected_dp:.6g} Pa")
        print(f"  archived CFD: Re={float(results['reynolds_number']):.6g}, "
              f"delta_p={float(results['pressure_drop_Pa']):.6g} Pa")
        print(f"  relative differences: Re={re_error:.3%}, pressure={dp_error:.3%}")
        print(f"  relative mass imbalance: {imbalance:.3e}")
        print(f"  archived logs checked: {len(required_logs)}")
        print("LIMIT: this checks committed files and reported measurements; it does not rerun OpenFOAM,")
        print("       independently authenticate provenance, or validate PINNs, LH2 phase change, or quantum advantage.")
        return 0
    except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError, EvidenceError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
