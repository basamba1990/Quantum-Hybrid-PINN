#!/usr/bin/env python3
"""Independent balance exporter for a completed OpenFOAM multi-region run.

It reads solver-written fields and wallHeatFlux function-object files. It does
not reuse solver residuals and marks model-dependent approximations explicitly.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import math
from pathlib import Path

import numpy as np


def scalar_field(path: Path) -> np.ndarray:
    text = path.read_text(errors="replace")
    match = re.search(r"internalField\s+nonuniform\s+List<scalar>\s+(\d+)\s*\((.*?)\)\s*;", text, re.S)
    if not match:
        match = re.search(r"internalField\s+uniform\s+([^;]+);", text)
        if match:
            return np.array([float(match.group(1).strip())], dtype=float)
        raise ValueError(f"no scalar internalField in {path}")
    n = int(match.group(1))
    values = np.fromstring(match.group(2), sep=" ", dtype=float)
    if values.size != n:
        raise ValueError(f"field count mismatch in {path}: {values.size} != {n}")
    return values


def vector_field(path: Path) -> np.ndarray:
    text = path.read_text(errors="replace")
    match = re.search(r"internalField\s+nonuniform\s+List<vector>\s+(\d+)\s*\((.*?)\)\s*;", text, re.S)
    if not match:
        raise ValueError(f"no vector internalField in {path}")
    rows = re.findall(r"\(\s*([+\-0-9.eE]+)\s+([+\-0-9.eE]+)\s+([+\-0-9.eE]+)\s*\)", match.group(2))
    values = np.array(rows, dtype=float)
    if values.shape != (int(match.group(1)), 3):
        raise ValueError(f"vector count mismatch in {path}")
    return values


def times(case: Path) -> list[str]:
    result = []
    for p in case.iterdir():
        if p.is_dir() and re.fullmatch(r"(?:0|0\.[0-9]+|[1-9][0-9]*(?:\.[0-9]+)?)", p.name):
            result.append(p.name)
    return sorted(result, key=float)


def integrate(values: np.ndarray, volumes: np.ndarray) -> float:
    if values.size == 1:
        values = np.full(volumes.size, values.item())
    if values.size != volumes.size:
        raise ValueError(f"field and volume sizes differ: {values.size} != {volumes.size}")
    return float(np.dot(values, volumes))


def wall_flux(path: Path) -> dict[float, float]:
    result: dict[float, float] = {}
    if not path.exists():
        return result
    for line in path.read_text(errors="replace").splitlines():
        if not line or line.startswith("#"):
            continue
        fields = line.split()
        if len(fields) >= 6:
            result[float(fields[0])] = result.get(float(fields[0]), 0.0) + float(fields[4])
    return result


def run(case: Path, output: Path) -> dict[str, object]:
    regions = {"fluid": case, "aluminium": case, "insulation": case}
    rows: list[dict[str, float]] = []
    for t in times(case):
        fluid = case / t / "fluid"
        if not all((fluid / name).exists() for name in ("Vc", "rho", "rhoh", "alpha.liquid", "T", "U", "p", "qEvap", "qCond")) or not all((case / t / region / name).exists() for region in ("aluminium", "insulation") for name in ("Vc", "T")):
            continue
        aluminium = case / t / "aluminium"
        insulation = case / t / "insulation"
        vf = scalar_field(fluid / "Vc")
        va = scalar_field(aluminium / "Vc")
        vi = scalar_field(insulation / "Vc")
        rho = scalar_field(fluid / "rho")
        rhoh = scalar_field(fluid / "rhoh")
        alpha = scalar_field(fluid / "alpha.liquid")
        u = vector_field(fluid / "U")
        tf = scalar_field(fluid / "T")
        ta = scalar_field(aluminium / "T")
        ti = scalar_field(insulation / "T")
        row = {
            "time_s": float(t),
            "mass_fluid_kg": integrate(rho, vf),
            "energy_fluid_rhoh_J": integrate(rhoh, vf),
            "energy_aluminium_J": integrate(2840.0 * 864.0 * ta, va),
            "energy_insulation_J": integrate(35.0 * 1674.0 * ti, vi),
            "temperature_fluid_mean_K": integrate(tf, vf) / float(vf.sum()),
            "pressure_abs_mean_Pa": integrate(scalar_field(fluid / "p"), vf) / float(vf.sum()),
            "liquid_volume_fraction": integrate(alpha, vf) / float(vf.sum()),
            "momentum_x_kg_m_s": integrate(rho * u[:, 0], vf),
            "momentum_y_kg_m_s": integrate(rho * u[:, 1], vf),
            "momentum_z_kg_m_s": integrate(rho * u[:, 2], vf),
            "latent_source_W": integrate(scalar_field(fluid / "qEvap"), vf) - integrate(scalar_field(fluid / "qCond"), vf),
        }
        rows.append(row)

    fluxes = {
        "fluid_to_wall_W": wall_flux(case / "postProcessing/fluid/wallFluxFluid/0/wallHeatFlux.dat"),
        "wall_to_fluid_W": wall_flux(case / "postProcessing/aluminium/wallFluxAluminium/0/wallHeatFlux.dat"),
        "ambient_W": wall_flux(case / "postProcessing/insulation/wallFluxAmbient/0/wallHeatFlux.dat"),
    }
    for row in rows:
        t = row["time_s"]
        row["flux_fluid_to_wall_W"] = fluxes["fluid_to_wall_W"].get(t, float("nan"))
        row["flux_wall_to_fluid_W"] = fluxes["wall_to_fluid_W"].get(t, float("nan"))
        row["flux_ambient_W"] = fluxes["ambient_W"].get(t, float("nan"))
    total = np.array([r["energy_fluid_rhoh_J"] + r["energy_aluminium_J"] + r["energy_insulation_J"] for r in rows])
    if len(rows) > 1:
        external = np.array([r["flux_ambient_W"] for r in rows])
        dt = np.diff([r["time_s"] for r in rows])
        input_energy = float(np.sum(0.5 * (external[1:] + external[:-1]) * dt))
        closure = float((total[-1] - total[0]) - input_energy)
    else:
        input_energy = float("nan")
        closure = float("nan")
    result = {
        "schema": "openfoam-independent-balances.v1",
        "status": "EXPORTED_FROM_SOLVER_FIELDS",
        "case": str(case),
        "assumptions": {
            "fluid_energy": "integral(rhoh dV) from solver field",
            "solid_energy": "rho*Cv*T integrated with physicalProperties constants",
            "latent_heat": "integral(qEvap-qCond dV) instantaneous source; cumulative integration requires all output times",
            "pressure": "absolute p field, not p_rgh",
        },
        "rows": rows,
        "integrated": {"external_input_energy_J": input_energy, "total_energy_closure_J": closure},
        "flux_sources": fluxes,
    }
    def clean(value):
        if isinstance(value, float) and not math.isfinite(value):
            return None
        if isinstance(value, dict):
            return {k: clean(v) for k, v in value.items()}
        if isinstance(value, list):
            return [clean(v) for v in value]
        return value
    result = clean(result)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    with output.with_suffix(".csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--case", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = run(args.case, args.output)
    print(json.dumps({"status": result["status"], "rows": len(result["rows"]), "output": str(args.output)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
