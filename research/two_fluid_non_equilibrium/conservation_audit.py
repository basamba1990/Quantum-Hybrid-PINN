"""Integral per-step audits for periodic conservative two-phase updates.

The caller supplies conservative states before/after one step and the local
interfacial sources actually applied by that step. The audit assumes periodic
finite-volume face fluxes, whose domain-integrated divergence is zero. For
non-periodic domains, boundary flux integrals must be included separately.
"""
from __future__ import annotations

from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class StepConservationAudit:
    liquid_mass_residual: float
    vapor_mass_residual: float
    total_mass_residual: float
    total_momentum_residual: tuple[float, ...]
    total_energy_residual: float
    mass_source_net: float
    momentum_source_net: tuple[float, ...]
    energy_source_net: float
    alpha_min: float
    alpha_max: float
    alpha_in_bounds: bool
    max_jump_residual: float


def audit_periodic_step(
    q_liquid_before: np.ndarray,
    q_vapor_before: np.ndarray,
    q_liquid_after: np.ndarray,
    q_vapor_after: np.ndarray,
    mass_source_liquid: np.ndarray,
    mass_source_vapor: np.ndarray,
    momentum_source_liquid: np.ndarray,
    momentum_source_vapor: np.ndarray,
    energy_source_liquid: np.ndarray,
    energy_source_vapor: np.ndarray,
    alpha_after: np.ndarray,
    *,
    dt: float,
    cell_volume: float,
    max_jump_residual: float,
    alpha_tolerance: float = 1.0e-12,
) -> StepConservationAudit:
    """Reconstruct global conservation residuals for one periodic FV step.

    Conservative arrays are ordered ``[mass, momentum components..., total
    energy]``; source arrays contain the corresponding volumetric rates. All
    mass, momentum and energy source contributions are subtracted from the
    integrated state change, so nonzero physical transfer is not mistaken for
    a conservation defect.
    """
    qb_l = np.asarray(q_liquid_before, dtype=float)
    qb_v = np.asarray(q_vapor_before, dtype=float)
    qa_l = np.asarray(q_liquid_after, dtype=float)
    qa_v = np.asarray(q_vapor_after, dtype=float)
    if qb_l.ndim < 2 or qb_l.shape != qb_v.shape or qa_l.shape != qb_l.shape or qa_v.shape != qb_l.shape:
        raise ValueError("phase conservative arrays must share shape (nvar, grid...) with at least one grid dimension")
    ndim = qb_l.ndim - 1
    if qb_l.shape[0] != ndim + 2:
        raise ValueError("conservative order must be [mass, ndim momentum components, total energy]")
    grid_shape = qb_l.shape[1:]
    a = np.asarray(alpha_after, dtype=float)
    if a.shape != grid_shape:
        raise ValueError("alpha_after shape must match the conservative grid")
    if any(not np.all(np.isfinite(x)) for x in (qb_l, qb_v, qa_l, qa_v, a)):
        raise ValueError("conservative states and alpha must be finite")
    if not np.isfinite(dt) or dt <= 0.0 or not np.isfinite(cell_volume) or cell_volume <= 0.0:
        raise ValueError("dt and cell_volume must be finite and positive")
    if not np.isfinite(max_jump_residual) or max_jump_residual < 0.0:
        raise ValueError("max_jump_residual must be finite and nonnegative")
    if not np.isfinite(alpha_tolerance) or alpha_tolerance < 0.0:
        raise ValueError("alpha_tolerance must be finite and nonnegative")

    def field(x: np.ndarray, name: str, shape: tuple[int, ...]) -> np.ndarray:
        result = np.asarray(x, dtype=float)
        if result.shape != shape or not np.all(np.isfinite(result)):
            raise ValueError(f"{name} must be finite and have shape {shape}")
        return result

    sm_l = field(mass_source_liquid, "mass_source_liquid", grid_shape)
    sm_v = field(mass_source_vapor, "mass_source_vapor", grid_shape)
    sP_l = field(momentum_source_liquid, "momentum_source_liquid", (ndim,) + grid_shape)
    sP_v = field(momentum_source_vapor, "momentum_source_vapor", (ndim,) + grid_shape)
    sE_l = field(energy_source_liquid, "energy_source_liquid", grid_shape)
    sE_v = field(energy_source_vapor, "energy_source_vapor", grid_shape)

    sum_grid = lambda x: float(np.sum(x, dtype=np.float64) * cell_volume)
    dm_l = sum_grid(qa_l[0] - qb_l[0])
    dm_v = sum_grid(qa_v[0] - qb_v[0])
    source_ml = dt * sum_grid(sm_l)
    source_mv = dt * sum_grid(sm_v)
    dP = tuple(sum_grid(qa_l[k] + qa_v[k] - qb_l[k] - qb_v[k]) for k in range(1, ndim + 1))
    source_P = tuple(dt * sum_grid(sP_l[k - 1] + sP_v[k - 1]) for k in range(1, ndim + 1))
    dE = sum_grid(qa_l[-1] + qa_v[-1] - qb_l[-1] - qb_v[-1])
    source_E = dt * sum_grid(sE_l + sE_v)
    amin, amax = float(np.min(a)), float(np.max(a))
    return StepConservationAudit(
        liquid_mass_residual=dm_l - source_ml,
        vapor_mass_residual=dm_v - source_mv,
        total_mass_residual=dm_l + dm_v - source_ml - source_mv,
        total_momentum_residual=tuple(dP[k] - source_P[k] for k in range(ndim)),
        total_energy_residual=dE - source_E,
        mass_source_net=source_ml + source_mv,
        momentum_source_net=tuple(source_P),
        energy_source_net=source_E,
        alpha_min=amin,
        alpha_max=amax,
        alpha_in_bounds=amin >= -alpha_tolerance and amax <= 1.0 + alpha_tolerance,
        max_jump_residual=float(max_jump_residual),
    )
