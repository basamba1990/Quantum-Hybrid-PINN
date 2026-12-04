# Quantum-Hybrid-PINN

**Scientific-computing portfolio: PINNs, CFD workflows, and reproducibility checks**

This repository is an evolving independent portfolio project. It contains prototype code and evaluation materials related to physics-informed neural networks (PINNs), computational fluid dynamics (CFD), and cryogenic hydrogen (LH2) modeling. The repository is not a certified engineering product. Claims below are deliberately separated by evidence status.

## At a glance

| Workstream | What is in the repository | Evidence status |
|---|---|---|
| Laminar pipe benchmark | OpenFOAM v2512 case, archived run logs, measured result JSON, analytical Hagen–Poiseuille reference, and verifier | A documented CFD run and archived evidence are included; the short Python checker verifies repository artifacts and stated tolerances, but does not rerun CFD |
| LH2 / PINN-T pilot | Cryogenic modeling code, reports, test fixtures, and validation gates | **INCONCLUSIVE** for the multiphase production case; phase-change runs still show unresolved non-finite values and the gates are not passed |
| Hybrid / quantum-named components | Experimental modules and research notes | Exploratory; no claim of quantum advantage or independently validated quantum-hybrid performance is made here |

> **Important:** A successful check of a JSON summary is not proof that a simulation is correct or that its provenance is authentic. Review the case files and original logs. No result in this repository should be interpreted as design certification, operational safety approval, or validation against experimental LH2 data unless a specific report supplies that evidence.

## Reproduce the smallest evidence check

The laminar pipe benchmark is the recommended starting point for a reviewer. It checks the committed CFD summary against independently computed analytical quantities and confirms that the expected archived logs are present.

Requirements: Python 3.10 or later; standard library only. No package installation, API key, network access, GPU, or OpenFOAM installation is required for this **artifact check**.

From the repository root:

```bash
python3 tools/reproduce_laminar_pipe_evidence.py
```

Expected result: `PASS` followed by the analytical and archived CFD values. The script exits non-zero if required files, log markers, or configured numerical checks fail.

This command does **not** launch OpenFOAM. The analytical reference can also be generated separately:

```bash
python3 pilot_case/FRONTIER-LAMINAR-PIPE/solution/derive_reference.py
```

The existing JSON verifier can be run directly against the archived result:

```bash
python3 pilot_case/FRONTIER-LAMINAR-PIPE/verifier/verify.py \
  pilot_case/FRONTIER-LAMINAR-PIPE/submission/result.json
python3 -m unittest discover \
  -s pilot_case/FRONTIER-LAMINAR-PIPE/tests -v
```

### Re-run the CFD calculation

The archived OpenFOAM v2512 run and its configuration are documented under [`pilot_case/FRONTIER-LAMINAR-PIPE/`](pilot_case/FRONTIER-LAMINAR-PIPE/README.md). Re-running the solver requires a compatible OpenCFD OpenFOAM v2512 environment. Follow the case-specific README and inspect the exact container tag and platform. Do not treat the lightweight Python artifact checker as a replacement for that CFD run.

## Laminar pipe benchmark: reported scope

The case is a steady, fully developed laminar Newtonian flow in a 5-degree axisymmetric wedge representing a circular pipe. The evaluation section is 1.0 m long. The documented inputs are diameter 0.010 m, density 1000 kg/m³, dynamic viscosity 0.001 Pa·s, and nominal mean velocity 0.010 m/s.

For these inputs, the analytical reference is Reynolds number 100 and pressure drop 3.2 Pa over the evaluation length. The archived report records an OpenFOAM v2512 run with a 9,600-cell mesh and the following measured values:

- pressure drop: 3.2050991603 Pa (reported difference from analytical reference: +0.159%);
- Reynolds number: 99.8731243866;
- inlet and outlet mass flow: approximately 7.8440 × 10⁻⁴ kg/s;
- final reported residuals: p = 7.8761 × 10⁻¹¹ and U = 4.4187 × 10⁻⁷.

The run ended at the configured `endTime` of 5000; the solver's internal residual-control trigger did not terminate the run. The case report explains the convergence interpretation and notes that only one mesh was used. This is a numerical benchmark with analytical comparison, not an experimental validation or grid-independence study.

Key files:

- [`submission/result.json`](pilot_case/FRONTIER-LAMINAR-PIPE/submission/result.json) — archived measured summary;
- [`submission/report.md`](pilot_case/FRONTIER-LAMINAR-PIPE/submission/report.md) — environment, mesh, solver, post-processing and limitations;
- [`submission/logs/`](pilot_case/FRONTIER-LAMINAR-PIPE/submission/logs/) — archived solver and utility logs;
- [`solution/derive_reference.py`](pilot_case/FRONTIER-LAMINAR-PIPE/solution/derive_reference.py) — analytical reference calculator;
- [`verifier/verify.py`](pilot_case/FRONTIER-LAMINAR-PIPE/verifier/verify.py) — JSON summary verifier;
- [`tools/reproduce_laminar_pipe_evidence.py`](tools/reproduce_laminar_pipe_evidence.py) — repository-root, standard-library evidence check.

## LH2 / PINN-T pilot: current status and limitations

**Status: INCONCLUSIVE for the multiphase LH2 production case.** The pilot documents intended gates for sources and units, geometry and mesh, a converged CFD baseline, an independent held-out case, PINN training, evaluation, and clean reproduction. Those gates must not be described as passed unless their evidence is present and reviewed.

The current pilot README reports unresolved non-finite values in phase-change runs and does not claim that its multiphase boil-off calculation is converged. A separate independent run report describes a 1D, single-phase thermal-conduction calculation and states explicitly that it is not a VOF, Stefan, boil-off, or complete industrial LH2 validation. Treat these as different scopes; do not merge their results into a stronger claim.

Relevant documents:

- [`pilot_case/PILOT-LH2-001/README.md`](pilot_case/PILOT-LH2-001/README.md) — pilot status, gates, intended scope and known issues;
- [`LH2_INDEPENDENT_RUN_REPORT_FR.md`](LH2_INDEPENDENT_RUN_REPORT_FR.md) — independent run scope, acceptance status and required review;
- [`AUDIT_PREVOL_LH2.md`](AUDIT_PREVOL_LH2.md) — pre-flight audit and unresolved physics / provenance issues;
- [`LH2_VALIDATION_REPORT_2026-09-02_FR.md`](pilot_case/PILOT-LH2-001/LH2_VALIDATION_REPORT_2026-09-02_FR.md) — archived comparison report, including inconclusive status for the reported runs.

## Repository map

- `apps/api/` — Python API and scientific-computing modules;
- `pilot_case/` — benchmark and task-specific pilot cases;
- `artifacts/` — generated or archived experiment materials; inspect each artifact's own README and provenance before reuse;
- `research/`, `docs/`, and `deliverables/` — research notes, design documentation and reports;
- `tools/` — small repository-level utilities, including the evidence checker above.

The directory names and presence of code indicate project contents, not production readiness. Individual components may have different dependencies, maturity, tests, or rights.

## Suggested evaluation path

1. Run the standard-library evidence check above.
2. Inspect the laminar case report, archived result JSON, and raw OpenFOAM logs.
3. Confirm the distinction between analytical reference values and CFD-measured values.
4. Review the LH2 pilot's documented `INCONCLUSIVE` status and unresolved gates.
5. Ask for a narrowly scoped technical task that matches the reviewer's expertise; do not infer that this repository alone establishes expertise in every listed scientific domain.

## Dependencies, security, and licensing

The minimal evidence checker uses only Python's standard library. Other applications and cases can have separate dependency, hardware, data, and container requirements; consult their local setup instructions. Do not place API keys, credentials, private datasets, or patient/candidate data in this public repository.

**No repository-wide license is declared in the GitHub metadata at the time this README was prepared.** Do not assume that public availability grants permission to reuse, modify, or redistribute the repository. Add a top-level license only after deciding what rights you intend to grant and checking the rights to incorporated code, data, models, and other third-party materials. Local licenses in subprojects, if any, apply only within their stated scope.

## Contact

For technical questions, open a GitHub issue with a reproducible case, environment details, and expected versus observed behavior. Do not include confidential or personal data in public issues.
