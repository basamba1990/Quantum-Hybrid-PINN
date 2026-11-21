# Run report — laminar pipe, OpenFOAM v2512 (wedge axisymmetric case)

## 1. Environment and commands

The case was run with the official OpenCFD runtime image `opencfd/openfoam-run:2512` (image build `_87ed40d2-20251219`, `OPENFOAM=2512`, `scalar=64`), pulled for linux/arm64, inside a Docker container started by:

```bash
sudo docker run --rm --network=none \
  -v /home/ubuntu/share/openfoam_laminar_task/solution:/work \
  opencfd/openfoam-run:2512 bash -lc '
    cd /work &&
    blockMesh -case case > case/log.blockMesh 2>&1 &&
    checkMesh -case case > case/log.checkMesh 2>&1 &&
    cd case && simpleFoam > log.simpleFoam 2>&1'
```

The mesh and solver logs were copied unedited into `logs/`. Post-processing used the same binary and the final time directory only:

```bash
cd /work/case && simpleFoam -postProcess -latestTime > log.postProcess 2>&1
```

`blockMesh` returned 0, `checkMesh` returned 0 with `Mesh OK`, `simpleFoam` returned 0 after `Time = 5000`, and the post-processing run returned 0.

## 2. Geometry, mesh and boundary treatment

The pipe is represented as a 5° axisymmetric wedge of a circular duct, axis along x, `D = 0.010 m`, total length 1.2 m. The first 0.2 m is an inlet development region; the measured section is the final 1.0 m between `x = 0.2 m` and `x = 1.2 m`, which satisfies the "no entrance effects in the evaluation section" assumption of the instruction.

The wedge is built with collapsed vertices on the axis: the block is `hex (0 1 2 3 4 5 2 3)`, where vertices 2/3 and 6/7 coincide on the axis, so the mesh has 9 600 cells (240 axial × 40 radial × 1). The radial direction is uniform, which is adequate for a Poiseuille profile resolved by 40 cells across the radius; a wall-refined grading is possible but was not required to meet the acceptance criteria.

`checkMesh` reports:

| Metric | Value |
|---|---:|
| cells | 9 600 |
| max aspect ratio | 80.08 (OK) |
| max non-orthogonality | 3.19e-6 |
| verdict | `Mesh OK` |

Boundary conditions: `inlet` is a `patch` with `fixedValue` uniform `(0.01 0 0)`; `outlet` is a `patch` with `zeroGradient` velocity and `fixedValue` kinematic pressure 0; `wall` is `noSlip`; `axis` is an `empty` patch of zero faces; `wedgeFront`/`wedgeBack` are `wedge` patches. The laminar model is selected in `constant/turbulenceProperties` (`simulationType laminar`), and the Newtonian viscosity is set in `constant/transportProperties` (`nu = 1e-06 m²/s`, i.e. `mu = 0.001 Pa·s` at `rho = 1000 kg/m³`).

## 3. Pressure treatment and sampling locations

`simpleFoam` solves for **kinematic** pressure `p` in m²/s². The pressure drop in Pa is therefore `Δp = rho * (p_in − p_out)` with `rho = 1000 kg/m³`. This conversion is applied in `result.json`.

Samples are taken on the axis at `x = 0.2 m` and `x = 1.2 m` with a `probes` function object, i.e. over the 1.000 m evaluation length exactly as defined in the instruction:

| Quantity | Value at final time 5000 |
|---|---:|
| `p` at x = 0.2 m (kinematic) | 3.213111908e-3 m²/s² |
| `p` at x = 1.2 m (kinematic) | 8.012747705e-6 m²/s² |
| `Δp` (physical) | **3.2050991603 Pa** |

Patch-averaged values are consistent with the axial samples: `areaAverage(p)` is 3.9135929159e-3 m²/s² on the inlet plane and 0 on the outlet plane.

## 4. Mass flow, Reynolds number and mass balance

The `phi` sums reported by `surfaceFieldValue` are per radian of the wedge sector, so the physical mass flow is obtained by multiplying by `rho` and by the sector factor `360/5 = 72`:

| Quantity | Measured |
|---|---:|
| `sum(phi)` at inlet | −1.0894467842e-8 m³/s (inflow, negative by face orientation) |
| `sum(phi)` at outlet | +1.0894467843e-8 m³/s |
| inlet mass flow | 7.84401684624e-4 kg/s |
| outlet mass flow | 7.84401684696e-4 kg/s |
| relative mass imbalance | 9.2e-11 |
| mean velocity from mass flow | 9.98731243866e-3 m/s |
| Reynolds number | 99.8731243866 |

The −0.13 % deviation of the mass flow from the nominal `7.8539816e-4 kg/s` is explained by the mesh: the wedge face is bounded by a straight chord instead of a true arc, giving a patch area of 1.089446784e-6 m² against the exact sector area of 1.09083e-6 m² (−0.127 %). The imposed inlet velocity is exactly 0.01 m/s; the deficit is a geometric discretisation of the 5° sector, not a solver error.

## 5. Convergence interpretation

The run was configured with `residualControl` at 1e-6 for `p` and `U` and `endTime 5000`. The solver reached `Time = 5000` and stopped on `endTime`; the residual-control criterion did **not** trigger, because the initial residual of the `Uz` component stayed slightly above 1e-6.

Final residuals at time 5000:

| Field | Initial residual | Final residual |
|---|---:|---:|
| `Ux` | 2.66511073e-14 | 2.66511073e-14 |
| `Uy` | 7.858221121e-14 | 7.858221121e-14 |
| `Uz` | 5.581326317e-6 | 4.418670899e-7 |
| `p` | 7.876124382e-11 | 7.876124382e-11 |

Continuity error at the final step: `sum local = 7.03e-12`, `global = −7.59e-14`, cumulative `9.57e-8`. All final residuals are below the task threshold of 1e-5, the fields are stationary (the `Ux`/`Uy`/`p` corrections are at machine level and the `Uz` correction is ~4e-7 against a 5.6e-6 initial residual), and mass is conserved to 1e-10. `solver.converged` is therefore reported as `true` on that basis, with the explicit caveat that termination was by `endTime`, not by the internal residual trigger.

## 6. Physical validation against the analytical reference

| Quantity | Analytical (Hagen–Poiseuille) | Measured (CFD) | Relative difference |
|---|---:|---:|---:|
| pressure drop over 1 m | 3.2 Pa | 3.2050991603 Pa | +0.159 % |
| mass flow | 7.8539816e-4 kg/s | 7.84402e-4 kg/s | −0.127 % |
| Reynolds number | 100 | 99.873 | −0.127 % |

An independent profile check supports the solution: on the axis at `x = 0.7 m` the axial velocity is 0.01998198344 m/s, i.e. 1.998 times the computed mean velocity, as expected for fully developed Poiseuille flow (`U_max = 2 U_mean`). The near-wall probe at `r = 0.0045 m` gives 0.003346680495 m/s, a value consistent with a parabolic profile decreasing towards the wall (probe values are cell-centre values, so they do not lie exactly on the requested radius).

## 7. What this evidence does and does not show

The case, mesh, boundary conditions, solver log, post-processing log and derived values above were produced by an actual execution of OpenFOAM v2512 in this environment, and the logs are archived unedited. This report does not claim design certification, grid-independence beyond the single 9 600-cell mesh used, or validation against experimental data. The `result.json` values were computed from the solver output and post-processing files, not copied from the analytical reference; the analytical values are used only as an independent check.
