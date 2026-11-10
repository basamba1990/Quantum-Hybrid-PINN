# Scientific audit — 2D VOF PLIC stage

## What the files directly demonstrate

The script builds a circular droplet with radius `R=0.22 m` in a `1 m × 1 m` square domain on a `128 × 128` grid. The liquid volume fraction is computed by cell quadrature. In mixed cells, a Youngs normal is computed and a PLIC plane is reconstructed by binary inversion of the cell fraction.

Surface tension is explicitly set to `sigma=0.002 N/m`. The outer pressure is `100000 Pa`; the inner pressure is constructed from the circular Laplace relation:

```text
Delta p = sigma / R = 0.009090909 Pa
```

Three identical static frames are written in VTK format together with a PVD collection. The sidecar records fields, units, grid and errors.

## Checks actually performed

```text
204 mixed cells
maximum PLIC fraction error: 9.765625e-04
maximum normal error in the interface band: 1.676099e-04
mean curvature error in the band: 1.180068e-01 1/m
Laplace pressure: PASS
frames/PVD/PNG: PASS
```

## Interpretation

This case verifies PLIC geometry, liquid-fraction representation, normal estimation, a curvature estimate and the analytic Laplace pressure consistency for a static droplet. It is a geometric and analytic verification, not a time-dependent Navier–Stokes calculation.

## What is not demonstrated

The case does not demonstrate multidimensional VOF advection, PLIC reconstruction after motion, deformation conservation, CSF surface-tension forcing in a momentum solver, or pressure-curvature stability in a compressible solver.

No Hertz–Knudsen or Schrage law is used. There is no mass transfer, connected liquid/vapor EOS, two-fluid solver, turbulence or AMR.

## Required next steps

The next independent tests are moving-droplet PLIC advection, CSF forcing with a dynamic static-droplet test, and only then a documented phase-change law. AMR should be enabled only after liquid fraction and conservative variables are conserved on a fixed grid.
