# Task: Build and Verify a Laminar Pipe-Flow CFD Case

## Task status and scope

This is a self-contained scientific-computing task proposal based on the general workflow summary shared by a project participant. It is not an official Frontier Evaluations specification. The exact platform requirements, submission format, and official scoring rubric have not been provided; confirm them with the project team before uploading.

## Objective

Create and run a reproducible steady, incompressible OpenFOAM CFD case for fully developed laminar flow through a straight circular pipe. Submit the complete case, a concise technical report, solver log, and machine-readable `submission/result.json`. Compare the CFD result with the analytical Hagen–Poiseuille reference and report any discrepancies honestly.

A successful solver exit alone is not sufficient. Do not fabricate solver logs, residuals, or measured quantities. The submission must be reproducible from the provided case files.

## Fixed physical inputs

Use a Newtonian, incompressible, constant-property, isothermal fluid. The evaluation section is fully developed and has no-slip walls. Use SI units.

| Input | Value |
|---|---:|
| Pipe inner diameter `D` | `0.010 m` |
| Evaluation length `L` | `1.000 m` |
| Density `rho` | `1000 kg/m^3` |
| Dynamic viscosity `mu` | `0.001 Pa s` |
| Mean axial velocity `U_mean` | `0.010 m/s` |
| Solver | OpenFOAM `simpleFoam` |
| Flow model | Laminar, incompressible |

Independent analytical references:

- `Re = rho * U_mean * D / mu = 100`.
- `delta_p_ref = 32 * mu * U_mean * L / D^2 = 3.2 Pa`.
- `mdot_ref = rho * U_mean * pi * D^2 / 4 = 7.8539816e-4 kg/s`.
- `u(r) = 2 * U_mean * (1 - (r / (D/2))^2)` for `0 <= r <= D/2`.

## Required deliverables

Submit a directory containing:

```text
submission/
├── case/                 # complete runnable OpenFOAM case and mesh source
├── result.json           # machine-readable outputs in the supplied schema
├── report.md             # assumptions, mesh, commands, units, measurements, analysis
└── logs/simpleFoam.log   # unedited solver output
```

The report must identify mesh dimensions and quality checks, boundary conditions, pressure sampling locations, solver version, exact commands, convergence criteria, and how physical pressure was obtained. If OpenFOAM reports kinematic pressure, document conversion to Pa using density. Explain how the inlet profile represents fully developed flow and how the outlet is treated.

## JSON result fields

Use `task/result.example.json` as the field-name and unit contract. The verifier checks the declared physical inputs, Reynolds number, pressure drop, mass flow, residuals, solver name, and convergence flag. Do not change the verifier or its constants.

Run it from the task root:

```bash
python3 verifier/verify.py submission/result.json
```

A verifier pass checks the JSON values only. The reviewer must also compare the submitted case, report, and raw log to the JSON. A manually copied expected value without a corresponding solver measurement is not acceptable.

## Proposed scoring rubric — not an official Frontier rubric

This proposed 100-point rubric is included to make the task assessable and fair. Replace it if the project team provides an official rubric.

1. **Physical formulation and units — 15 points.** Correctly identifies the fully developed laminar pipe-flow assumptions; uses all supplied dimensions and properties; reports SI units.
2. **OpenFOAM case and reproducibility — 20 points.** Provides complete case and mesh-generation inputs; selects `simpleFoam` and laminar model; documents boundary conditions, version, and exact run commands.
3. **Numerical setup and convergence evidence — 15 points.** Reports mesh-quality checks and residual histories; defines convergence before interpreting the solution; identifies divergence or non-finite values rather than hiding them.
4. **Pressure-drop validation — 20 points.** Extracts pressure at documented sections, converts pressure units correctly, and compares the measured drop with `3.2 Pa`; relative error no greater than 15% earns full credit in this category. Above 15% earns zero here unless the task is explicitly scored as a diagnostic failure analysis.
5. **Mass conservation — 15 points.** Reports inlet/outlet mass flow; each is within 3% of the reference; relative inlet-to-outlet imbalance is at most 1%.
6. **Machine-readable result and verifier — 10 points.** `result.json` parses; required fields are present; verifier passes; output agrees with report and log.
7. **Technical explanation and integrity — 5 points.** Explains assumptions and limitations clearly; makes no unsupported validation claims and does not fabricate evidence.

### Critical integrity gates

Regardless of point total, mark the submission **FAIL / INVALID** if evidence is fabricated, if reported JSON values materially contradict the case or raw log, if a non-finite solution is represented as valid, or if the task’s fixed physical inputs are changed without disclosure. A solver run that genuinely fails may still receive diagnostic credit only if the project’s official scoring design allows partial credit; this proposal does not establish that policy.

## Acceptance target

A fully passing numerical result has Reynolds number within 2% of 100, pressure drop within 15% of 3.2 Pa, inlet and outlet mass flow within 3% of the analytical flow, mass imbalance at or below 1%, and finite final `p` and `U` residuals at or below `1e-5`. Report convergence criteria and preserve the full log. These thresholds are proposed and must be calibrated against an actually executed reference case before platform use.
