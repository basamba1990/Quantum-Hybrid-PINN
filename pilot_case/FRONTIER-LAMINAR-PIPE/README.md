# Frontier-style AI evaluation task: laminar pipe CFD

This is an independent task-kit proposal based only on a participant's high-level description of the workflow. It is **not an official Frontier Evaluations template or rubric**. Confirm the accepted directory layout, verifier interface, runtime limits, scoring, and upload procedure with the project team before submitting.

## Contents

- `instruction.md`: self-contained solver-facing task statement and proposed weighted scoring rubric.
- `solution/GOLDEN_SOLUTION.md`: complete analytical derivation and required OpenFOAM interpretation.
- `solution/derive_reference.py`: reproducibly calculates physical reference values.
- `solution/analytical_reference.json`: generated analytical values (not solver output).
- `verifier/verify.py`: checks required JSON fields and numeric thresholds.
- `task/result.example.json`: schema example only; residuals and convergence flag are placeholders, not evidence.
- `Dockerfile`: OpenCFD OpenFOAM 2512 run image with Python 3.
- `tests/`: basic verifier unit tests.
- `MESSAGE_TO_KORAY_EN.md`: draft note to ask the candidate for officially shareable requirements.

## Status

The analytical solution is derived and the JSON verifier is locally testable. An OpenFOAM case, actual solver log, mesh-quality evidence, measured residuals, and real `result.json` from a container run have **not** been produced or validated here. Therefore this folder is a task design/prototype, not yet an execution-validated golden task. Do not submit example values as if they were computed by OpenFOAM.

## Local checks

```bash
python3 solution/derive_reference.py
python3 -m unittest discover -s tests -v
python3 verifier/verify.py task/result.example.json
```

The verifier only validates a JSON summary. It does not establish that the CFD run occurred or that the submitted case matches the JSON. The proposed rubric is not represented as official platform criteria.

## Docker

```bash
docker build -t frontier-laminar-pipe:of2512 .
docker run --rm -it -v "$PWD:/work" frontier-laminar-pipe:of2512
```

Docker was not available in the preparation environment, so the image build and OpenFOAM environment could not be tested here.
