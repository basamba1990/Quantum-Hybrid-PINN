# Golden solution — laminar circular-pipe flow

## Reference status

**Analytical reference: complete. OpenFOAM execution evidence: pending.** The values below are derived independently from the task inputs. No OpenFOAM run, residual history, mesh-quality report, or solver log is represented as having been executed for this package. Before calling this an execution-validated golden solution, build the container, create/run the case, and record actual outputs.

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

## Expected result values

| Quantity | Analytical reference |
|---|---:|
| Reynolds number | `100` |
| Centerline velocity | `0.020 m/s` |
| Volumetric flow | `7.8539816e-7 m^3/s` |
| Mass flow | `7.8539816e-4 kg/s` |
| Pressure drop over 1 m | `3.2 Pa` |
| Pressure gradient magnitude | `3.2 Pa/m` |
| Wall shear magnitude | `0.008 Pa` |

## OpenFOAM-specific solution requirements

The solver case must represent a circular cross-section and the fully developed inlet profile, or it must include and disclose a sufficiently long entrance section and sample pressure only in the fully developed region. The pressure measurement planes and conversion to physical pressure must be explicit. Mesh, boundary conditions, and numerical scheme need to be recorded. Do not claim an OpenFOAM solution matches this reference until a real run has been performed and the measurements, residuals, and mass-flow balance have been extracted from its artifacts.

## What is not evidence

`task/result.example.json` is a schema illustration, not a solver-produced answer. Its sample convergence flag and residual values must not be copied into an actual submission unless they are measured in a real run. Passing `verifier/verify.py` only confirms JSON consistency against the configured arithmetic checks; it cannot prove that OpenFOAM ran.
