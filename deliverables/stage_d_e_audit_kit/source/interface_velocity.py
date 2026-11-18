"""Interfacial velocity closure for a two-fluid sharp/VOF interface.

Convention: the unit normal points from liquid to vapor and positive mass
flux denotes evaporation (liquid -> vapor). This module computes a closure;
it does not by itself couple alpha, momentum, energy, or phase-mass updates.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

import numpy as np


class InterfaceCompatibilityError(ValueError):
    """Raised when the phase states cannot satisfy the requested jump law."""


@dataclass(frozen=True)
class InterfaceVelocity:
    normal: np.ndarray
    velocity: np.ndarray
    normal_speed: float
    tangential_velocity: np.ndarray
    mass_flux_liquid: float
    mass_flux_vapor: float
    mass_flux: float
    compatibility_residual: float


@dataclass(frozen=True)
class InterfaceVelocityClosure:
    """Compute interface velocity from mass jump and an explicit tangential law.

    Tangential closure is the weighted barycentric law
        u_I,t = w_l P_t u_l + w_v P_t u_v,
    where the caller supplies nonnegative weights summing to one. These weights
    encode the chosen interface-transport convention; they are not inferred
    from mass conservation. ``compatibility_rtol`` and ``compatibility_atol``
    are used to check a caller-prescribed mass flux against both phase states.
    """

    compatibility_rtol: float = 1e-10
    compatibility_atol: float = 1e-12
    density_rtol: float = 1e-10
    normal_tolerance: float = 1e-12

    def __post_init__(self) -> None:
        for name in ("compatibility_rtol", "compatibility_atol", "density_rtol", "normal_tolerance"):
            value = getattr(self, name)
            if not np.isfinite(value) or value < 0:
                raise ValueError(f"{name} must be finite and nonnegative")

    @staticmethod
    def _vector(value: Sequence[float], name: str, dimension: int | None = None) -> np.ndarray:
        arr = np.asarray(value, dtype=float)
        if arr.ndim != 1 or arr.size < 2 or (dimension is not None and arr.size != dimension):
            raise ValueError(f"{name} must be a 1-D vector of dimension {dimension or '>=2'}")
        if not np.all(np.isfinite(arr)):
            raise ValueError(f"{name} must contain only finite values")
        return arr

    def evaluate(
        self,
        rho_liquid: float,
        rho_vapor: float,
        velocity_liquid: Sequence[float],
        velocity_vapor: Sequence[float],
        normal: Sequence[float],
        *,
        tangential_weights: tuple[float, float],
        mass_flux: float | None = None,
    ) -> InterfaceVelocity:
        """Return ``u_I`` and both mass-jump fluxes.

        With no prescribed ``mass_flux``, solve
        ``rho_l (u_l.n-u_I.n) = rho_v (u_v.n-u_I.n)``.
        With a prescribed flux (kg m^-2 s^-1, positive for evaporation),
        independently infer ``u_I.n`` from each phase and reject incompatible
        states rather than averaging or projecting them.
        """
        if not (np.isfinite(rho_liquid) and np.isfinite(rho_vapor)
                and rho_liquid > 0 and rho_vapor > 0):
            raise ValueError("phase densities must be finite and strictly positive")
        ul = self._vector(velocity_liquid, "velocity_liquid")
        uv = self._vector(velocity_vapor, "velocity_vapor", ul.size)
        n = self._vector(normal, "normal", ul.size)
        n_norm = float(np.linalg.norm(n))
        if n_norm <= self.normal_tolerance:
            raise ValueError("interface normal is degenerate")
        n = n / n_norm
        wl, wv = map(float, tangential_weights)
        if not (np.isfinite(wl) and np.isfinite(wv) and wl >= 0 and wv >= 0):
            raise ValueError("tangential weights must be finite and nonnegative")
        if not np.isclose(wl + wv, 1.0, rtol=0.0, atol=1e-12):
            raise ValueError("tangential weights must sum to one")

        unl, unv = float(np.dot(ul, n)), float(np.dot(uv, n))
        density_scale = max(rho_liquid, rho_vapor, 1.0)
        density_gap = rho_liquid - rho_vapor
        if mass_flux is None:
            if abs(density_gap) <= self.density_rtol * density_scale:
                raise InterfaceCompatibilityError(
                    "normal-speed jump closure is singular for nearly equal phase densities; "
                    "supply an independently justified interface-speed law"
                )
            uin = (rho_liquid * unl - rho_vapor * unv) / density_gap
        else:
            if not np.isfinite(mass_flux):
                raise ValueError("mass_flux must be finite")
            # j = rho_k (u_k.n - u_I.n), with the stated evaporation sign.
            uin_l = unl - float(mass_flux) / rho_liquid
            uin_v = unv - float(mass_flux) / rho_vapor
            mismatch = uin_l - uin_v
            scale = max(abs(uin_l), abs(uin_v), abs(unl), abs(unv), 1.0)
            if abs(mismatch) > self.compatibility_atol + self.compatibility_rtol * scale:
                raise InterfaceCompatibilityError(
                    f"prescribed mass flux is incompatible with phase normal velocities: "
                    f"uI_n(liquid)={uin_l:.16g}, uI_n(vapor)={uin_v:.16g}, "
                    f"difference={mismatch:.6g} m/s"
                )
            uin = 0.5 * (uin_l + uin_v)

        # Project both phase velocities onto the tangent plane, then apply the
        # caller-selected tangential transport convention.
        projector_l = ul - unl * n
        projector_v = uv - unv * n
        uit = wl * projector_l + wv * projector_v
        velocity = uin * n + uit
        jl = float(rho_liquid * (unl - uin))
        jv = float(rho_vapor * (unv - uin))
        residual = jl - jv

        # For a prescribed j, enforce both the specified flux and inter-phase
        # compatibility. For inferred j, the compatibility is the solved jump.
        target_scale = max(abs(jl), abs(jv), abs(float(mass_flux or 0.0)), 1.0)
        allowed = self.compatibility_atol + self.compatibility_rtol * target_scale
        if abs(residual) > allowed:
            raise InterfaceCompatibilityError(
                f"phase mass-jump residual {residual:.6g} kg m^-2 s^-1 exceeds {allowed:.6g}"
            )
        if mass_flux is not None and max(abs(jl - mass_flux), abs(jv - mass_flux)) > allowed:
            raise InterfaceCompatibilityError("computed phase fluxes do not reproduce prescribed mass_flux")
        return InterfaceVelocity(
            normal=n.copy(), velocity=velocity, normal_speed=float(uin),
            tangential_velocity=uit, mass_flux_liquid=jl,
            mass_flux_vapor=jv, mass_flux=0.5 * (jl + jv),
            compatibility_residual=residual,
        )

    @staticmethod
    def face_normal_speed(interface_velocity: Sequence[float], face_normal: Sequence[float]) -> float:
        """Project the closed interface velocity onto a unit finite-volume face."""
        ui = InterfaceVelocityClosure._vector(interface_velocity, "interface_velocity")
        nf = InterfaceVelocityClosure._vector(face_normal, "face_normal", ui.size)
        norm = float(np.linalg.norm(nf))
        if norm <= 1e-12:
            raise ValueError("face_normal is degenerate")
        return float(np.dot(ui, nf / norm))
