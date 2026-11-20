#!/usr/bin/env python3
"""Compute the analytical pipe-flow reference; this is not an OpenFOAM run."""
import json
import math
from pathlib import Path

D = 0.010
L = 1.000
RHO = 1000.0
MU = 0.001
U_MEAN = 0.010
AREA = math.pi * D**2 / 4.0
reference = {
    "case_id": "laminar_pipe_v1",
    "reference_type": "analytical_hagen_poiseuille_not_cfd_run",
    "inputs": {
        "diameter_m": D,
        "length_m": L,
        "density_kg_m3": RHO,
        "dynamic_viscosity_Pa_s": MU,
        "mean_velocity_m_s": U_MEAN,
    },
    "expected": {
        "reynolds_number": RHO * U_MEAN * D / MU,
        "area_m2": AREA,
        "volumetric_flow_m3_s": AREA * U_MEAN,
        "mass_flow_kg_s": RHO * AREA * U_MEAN,
        "pressure_drop_Pa": 32.0 * MU * U_MEAN * L / D**2,
        "pressure_gradient_Pa_m": 32.0 * MU * U_MEAN / D**2,
        "centerline_velocity_m_s": 2.0 * U_MEAN,
        "wall_shear_stress_Pa": 8.0 * MU * U_MEAN / D,
    },
}
out = Path(__file__).with_name("analytical_reference.json")
out.write_text(json.dumps(reference, indent=2) + "\n", encoding="utf-8")
print(out)
