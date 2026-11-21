# Golden solution — laminar circular-pipe flow

## Reference status

**Analytical reference: complete. OpenFOAM execution evidence: complete for one mesh.** The case in `submission/case` was run with OpenCFD OpenFOAM v2512 (image `opencfd/openfoam-run:2512`, build `_87ed40d2-20251219`) on 21 November 2026. The unedited logs are in `submission/logs`, the measured summary is `submission/result.json`, and the interpretation is `submission/report.md`. This is an execution-validated reference for a single 9,600-cell mesh; no mesh-independence study was performed.

## Physical model

Steady, incompressible, Newtonian, fully developed laminar flow in a straight circular pipe, with constant density and viscosity, no-slip wall, and no body force. The inputs are:

- Diameter `D = 0.010 m`; radius `R = D/2 = 0.005 m`.
- Evaluation length `L = 1.000 m`.
- Density `rho = 1000 kg/m^3`.
- Dynamic viscosity `mu = 0.001 Pa s`.
- Cross-sectional mean velocity `U_mean = 0.010 m/s`.

## Derivation

### Reynolds number

`Re = rho * U_mean * D / mu`

`Re = 1000 * 0.010 * 0.010 / 0.001 = 100`.

This is laminar and the specified continuum assumptions are internally consistent.

### Velocity profile

For fully developed laminar flow in a circular pipe, the axial velocity is parabolic:

`u(r) = 2 * U_mean * (1 - (r/R)^2)`.

Thus the centerline velocity is `0.020 m/s`; the wall velocity is zero. The integral of this profile over the pipe cross-section gives the specified mean velocity.

### Volumetric and mass flow

`A = pi * D^2 / 4 = 7.8539816e-5 m^2`.

`Q = U_mean * A = 7.8539816e-7 m^3/s`.

`mdot = rho * Q = 7.8539816e-4 kg/s`.

### Pressure drop

Hagen–Poiseuille relation, expressed using mean velocity:

`delta_p = 32 * mu * U_mean * L / D^2`.

`delta_p = 32 * 0.001 * 0.010 * 1.000 / (0.010^2) = 3.2 Pa`.

The fully developed axial pressure gradient is `dp/dx = -3.2 Pa/m`. The wall shear stress magnitude is `tau_w = 8 * mu * U_mean / D = 0.008 Pa`.

If the case uses OpenFOAM kinematic pressure `p` in `m^2/s^2`, convert the pressure difference with `delta_p_physical = rho * delta_p_kinematic`. Do not confuse pressure in Pa with kinematic pressure.

## Analytical reference values

| Quantity | Analytical reference |
|---|---:|
| Reynolds number | `100` |
| Centerline velocity | `0.020 m/s` |
| Volumetric flow | `7.8539816e-7 m^3/s` |
| Mass flow | `7.8539816e-4 kg/s` |
| Pressure drop over 1 m | `3.2 Pa` |
| Pressure gradient magnitude | `3.2 Pa/m` |
| Wall shear magnitude | `0.008 Pa` |

## Executed OpenFOAM solution

The case is a 5-degree axisymmetric wedge (axis along x), 240 axial by 40 radial cells, 9,600 cells total. The first 0.2 m of the 1.2 m domain is an inlet development region, and the pressure is sampled on the axis at `x = 0.2 m` and `x = 1.2 m`, giving exactly the 1.000 m evaluation length. `checkMesh` returns `Mesh OK` with a maximum aspect ratio of 80.08 and a maximum non-orthogonality of 3.19e-6.

`simpleFoam` reached `Time = 5000` in 217 s. It stopped on `endTime`, not on the internal `residualControl` at 1e-6, because the initial residual of `Uz` stayed slightly above that threshold; convergence is claimed on the basis of final residuals below 1e-5, stationary fields, and a mass imbalance of 9e-11. Final residuals: `p = 7.876e-11`, `Ux = 2.665e-14`, `Uy = 7.858e-14`, `Uz = 4.419e-7`.

| Quantity | Analytical | Measured | Difference |
|---|---:|---:|---:|
| Pressure drop over 1 m | 3.2 Pa | 3.2050991603 Pa | +0.159 % |
| Mass flow | 7.8539816e-4 kg/s | 7.84401684624e-4 kg/s | −0.127 % |
| Reynolds number | 100 | 99.8731243866 | −0.127 % |
| Centerline velocity at x = 0.7 m | 0.020 m/s | 0.01998198344 m/s | −0.09 % |

The mass-flow deficit is a geometric discretisation effect: the wedge face is bounded by a straight chord, so its area is 1.089446784e-6 m² instead of the exact sector area of 1.09083e-6 m² (−0.127 %).

## Reproduction

```bash
docker pull opencfd/openfoam-run:2512
docker run --rm -it -v "$PWD/submission/case:/work/case" opencfd/openfoam-run:2512 bash
# inside the container
cd /work/case && blockMesh && checkMesh && simpleFoam && simpleFoam -postProcess -latestTime
```

## What is not evidence

`task/result.example.json` is a schema illustration, not a solver-produced answer. Its convergence flag and residuals must not be copied into an actual submission. Passing `verifier/verify.py` only confirms JSON consistency against the configured arithmetic checks; it cannot prove that OpenFOAM ran. The measured values above come from `submission/logs` and the post-processing output, and a reviewer should compare them against those logs rather than trusting this file alone.
