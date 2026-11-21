# Task: Verify a Laminar Pipe-Flow CFD Case in OpenFOAM

## Objective

Create and run a reproducible steady, incompressible CFD case for fully developed laminar flow through a straight circular pipe. Submit the complete OpenFOAM case, a concise run report, and a machine-readable `result.json` summary. The result must agree with the analytical Hagen–Poiseuille pressure-drop reference within the tolerance below and satisfy the mass-conservation checks.

This is a verification exercise, not a design certification. Do not claim that a run is valid merely because the solver exits normally.

## Physical model and fixed inputs

Use a Newtonian, incompressible, constant-property fluid in a straight circular pipe. Assume steady, isothermal, no-slip flow with no body force and no entrance effects in the evaluation section. Use SI units throughout.

| Parameter | Required value |
|---|---:|
| Pipe internal diameter, `D` | `0.010 m` |
| Evaluation length, `L` | `1.000 m` |
| Density, `rho` | `1000 kg/m^3` |
| Dynamic viscosity, `mu` | `0.001 Pa s` |
| Mean axial velocity, `U_mean` | `0.010 m/s` |
| Flow regime | Laminar, incompressible |
| Required solver | OpenFOAM `simpleFoam`, laminar model |

The expected Reynolds number is `Re = rho * U_mean * D / mu = 100`.

For fully developed circular-pipe laminar flow, use the analytical pressure-drop reference:

`delta_p_ref = 32 * mu * U_mean * L / D^2 = 3.2 Pa`.

The expected mass flow rate is `mdot_ref = rho * U_mean * pi * D^2 / 4`, approximately `7.8539816e-4 kg/s`.

## Required work

1. Provide a runnable OpenFOAM case with a documented mesh, fluid properties, laminar transport/turbulence selection, boundary conditions, and solver controls. Use a geometry and boundary treatment that represent a circular pipe. Explain the selected mesh approach and any axisymmetric or wedge assumptions.
2. Run the case with `simpleFoam`. Include the exact commands and OpenFOAM version in the report.
3. Extract the pressure drop between documented inlet and outlet sampling locations. State whether OpenFOAM pressure was treated as kinematic pressure or physical pressure; if it was kinematic, document the conversion to Pa using density.
4. Report inlet and outlet mass flow rates, Reynolds number, final pressure and velocity residuals, and whether your solver criteria indicate convergence.
5. Save all required values in `submission/result.json` following the schema and example in `task/result.example.json`.

## Submission structure

Submit at least:

```text
submission/
├── case/                 # complete runnable OpenFOAM case and mesh-generation inputs
├── result.json           # machine-readable results
├── report.md             # method, version, commands, assumptions, and interpretation
└── logs/
    └── simpleFoam.log    # unedited solver log
```

Do not submit only screenshots or manually typed values without the corresponding case and solver log. Do not modify the verifier or its reference constants.

## Acceptance criteria

The task passes only when all of the following are true:

- `result.json` parses and contains all required fields with the exact field names and SI units shown in the example.
- Geometry, fluid properties, and mean velocity match the fixed inputs in this instruction.
- `solver.name` is `simpleFoam`, `solver.version` is non-empty, and `solver.converged` is `true`.
- Both final residuals (`p` and `U`) are finite, non-negative, and at most `1e-5`.
- Reported Reynolds number is within 1% of 100.
- Reported pressure drop is within 5% of the 3.2 Pa analytical reference.
- Both reported mass flow rates are within 2% of the specified-flow reference.
- Relative difference between inlet and outlet mass flow is no more than 0.5%.
- The case files and unedited log are present, and the report explains the pressure units, sampling locations, convergence interpretation, and mesh/boundary assumptions.

Run the provided verifier with:

```bash
python3 verifier/verify.py submission/result.json
```

A passing JSON check is necessary but not sufficient. A reviewer may compare the JSON against the case, report, and solver log. Do not hard-code the expected reference values into the claimed CFD measurements; compute measurements from the run and use the analytical result only as an independent check.

## Fairness and scope

All physical inputs, units, expected output fields, equations, and tolerances are provided here. You may choose reasonable mesh and discretization details, but must disclose them. If the chosen mesh or solver setup cannot meet the criteria, explain the failure and provide diagnostic evidence rather than fabricating a passing result. Any ambiguity discovered in these instructions should be reported instead of silently guessed.
