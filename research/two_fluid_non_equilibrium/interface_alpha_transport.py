"""Coupled Schrage flux, interfacial jump, sources and periodic alpha transport.

Conventions
-----------
* ``normal`` points from liquid to vapor. Positive surface flux ``j`` means
  evaporation (liquid -> vapor).
* Schrage supplies ``j`` in kg m^-2 s^-1. The volumetric rate is formed here as
  ``Gamma_lv = a_i*j`` in kg m^-3 s^-1, where ``a_i ~= |grad(alpha_l)|`` [1/m].
* The normal interface speed must satisfy both jumps:
  ``j = rho_l (u_l.n - u_I.n) = rho_v (u_v.n - u_I.n)``. Incompatible data
  raise ``InterfaceCompatibilityError``; they are not averaged or projected.
* ``alpha_l`` obeys the material-interface equation
  ``d(alpha_l)/dt + u_I.grad(alpha_l) = 0``. Its periodic FV update uses an
  upwind flux plus the matching ``alpha_l div(u_I)`` correction. Do NOT add an
  independent ``-Gamma_lv/rho_l`` term to this geometric alpha equation.
* Phase mass sources are ``(-Gamma_lv,+Gamma_lv)`` and momentum sources are
  ``(-Gamma_lv*u_I,+Gamma_lv*u_I)``. If thermal data are supplied, energy
  sources use interfacial saturated enthalpies and the same interface kinetic
  energy. They conserve combined phase energy when
  ``Q_l-Q_v = Gamma_lv*(h_v_i-h_l_i)``. This convention assumes transferred
  mass carries interfacial enthalpy; pressure-work and any additional interfacial
  force work must be handled consistently by the parent solver.

The alpha flux is periodic, first-order upwind and not clipped. It is a coupling
baseline, not a validated geometric VOF method. Production sharp-interface VOF
should replace it with a bounded PLIC/FCT flux while retaining these source and
jump conventions.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Sequence

import numpy as np

try:
    from .interface_velocity import InterfaceCompatibilityError, InterfaceVelocityClosure
except ImportError:  # direct execution from this directory
    from interface_velocity import InterfaceCompatibilityError, InterfaceVelocityClosure


@dataclass(frozen=True)
class AlphaInterfaceState:
    """Cell-centred interfacial state and source terms for both phases."""

    alpha_l: np.ndarray
    area_density: np.ndarray
    interface_normal: np.ndarray
    interface_velocity: np.ndarray
    interface_normal_speed: np.ndarray
    surface_mass_flux: np.ndarray
    gamma_lv: np.ndarray
    active_interface: np.ndarray
    mass_source_liquid: np.ndarray
    mass_source_vapor: np.ndarray
    momentum_source_liquid: np.ndarray
    momentum_source_vapor: np.ndarray
    energy_source_liquid: np.ndarray | None
    energy_source_vapor: np.ndarray | None
    thermal_balance_residual: np.ndarray | None
    max_jump_residual: float
    alpha_next: np.ndarray | None = None
    alpha_face_fluxes: tuple[np.ndarray, ...] = ()
    max_cfl: float = 0.0


@dataclass(frozen=True)
class InterfacialAlphaTransport:
    """Close ``u_I`` from Schrage's surface flux and advance ``alpha_l``.

    ``tangential_weights`` defines the explicit tangential law
    ``u_I,t=w_l P_t u_l+w_v P_t u_v``. The same barycentric weights extend the
    velocity away from resolved interface cells unless an extension field is
    supplied. Neither choice follows from the mass jump; it is a declared model
    input that requires sensitivity testing.
    """

    closure: InterfaceVelocityClosure = field(default_factory=InterfaceVelocityClosure)
    tangential_weights: tuple[float, float] = (0.5, 0.5)
    area_tolerance: float = 1.0e-12
    surface_flux_tolerance: float = 1.0e-14
    max_cfl: float = 0.5
    bounds_tolerance: float = 1.0e-12
    thermal_balance_tolerance: float = 1.0e-3

    def __post_init__(self) -> None:
        wl, wv = map(float, self.tangential_weights)
        if not (np.isfinite(wl) and np.isfinite(wv) and wl >= 0.0 and wv >= 0.0):
            raise ValueError("tangential_weights must be finite and nonnegative")
        if not np.isclose(wl + wv, 1.0, rtol=0.0, atol=1.0e-12):
            raise ValueError("tangential_weights must sum to one")
        object.__setattr__(self, "tangential_weights", (wl, wv))
        for name in ("area_tolerance", "surface_flux_tolerance", "bounds_tolerance", "thermal_balance_tolerance"):
            value = float(getattr(self, name))
            if not np.isfinite(value) or value < 0.0:
                raise ValueError(f"{name} must be finite and nonnegative")
        if not np.isfinite(self.max_cfl) or self.max_cfl <= 0.0:
            raise ValueError("max_cfl must be finite and positive")

    @staticmethod
    def _field(value: np.ndarray, name: str, shape: tuple[int, ...] | None = None) -> np.ndarray:
        arr = np.asarray(value, dtype=float)
        if shape is not None and arr.shape != shape:
            raise ValueError(f"{name} must have shape {shape}, got {arr.shape}")
        if not np.all(np.isfinite(arr)):
            raise ValueError(f"{name} must contain only finite values")
        return arr

    @staticmethod
    def _spacing(spacing: float | Sequence[float], ndim: int) -> tuple[float, ...]:
        if np.isscalar(spacing):
            dx = (float(spacing),) * ndim
        else:
            dx = tuple(float(x) for x in spacing)
        if len(dx) != ndim or any(not np.isfinite(x) or x <= 0.0 for x in dx):
            raise ValueError(f"spacing must contain {ndim} finite positive value(s)")
        return dx

    def _inputs(
        self,
        alpha_l: np.ndarray,
        rho_liquid: np.ndarray,
        rho_vapor: np.ndarray,
        velocity_liquid: np.ndarray,
        velocity_vapor: np.ndarray,
        surface_mass_flux: np.ndarray,
        velocity_extension: np.ndarray | None,
    ) -> tuple[np.ndarray, ...]:
        alpha = self._field(alpha_l, "alpha_l")
        if alpha.ndim not in (2, 3):
            raise ValueError("alpha_l must be a 2-D or 3-D cell-centred array")
        if any(n < 3 for n in alpha.shape):
            raise ValueError("each periodic grid dimension must contain at least 3 cells")
        if np.any(alpha < 0.0) or np.any(alpha > 1.0):
            raise ValueError("alpha_l must lie in [0,1]; no clipping is performed")
        shape, ndim = alpha.shape, alpha.ndim
        rhol = self._field(rho_liquid, "rho_liquid", shape)
        rhov = self._field(rho_vapor, "rho_vapor", shape)
        if np.any(rhol <= 0.0) or np.any(rhov <= 0.0):
            raise ValueError("phase densities must be strictly positive")
        ul = self._field(velocity_liquid, "velocity_liquid", (ndim,) + shape)
        uv = self._field(velocity_vapor, "velocity_vapor", (ndim,) + shape)
        j = self._field(surface_mass_flux, "surface_mass_flux", shape)
        if velocity_extension is None:
            wl, wv = self.tangential_weights
            extension = wl * ul + wv * uv
        else:
            extension = self._field(velocity_extension, "velocity_extension", (ndim,) + shape)
        return alpha.copy(), rhol, rhov, ul, uv, j, extension

    @staticmethod
    def _periodic_gradient(alpha: np.ndarray, spacing: tuple[float, ...]) -> np.ndarray:
        return np.stack(
            [(np.roll(alpha, -1, axis=d) - np.roll(alpha, 1, axis=d)) / (2.0 * spacing[d])
             for d in range(alpha.ndim)], axis=0,
        )

    def evaluate(
        self,
        alpha_l: np.ndarray,
        rho_liquid: np.ndarray,
        rho_vapor: np.ndarray,
        velocity_liquid: np.ndarray,
        velocity_vapor: np.ndarray,
        surface_mass_flux: np.ndarray,
        spacing: float | Sequence[float],
        *,
        velocity_extension: np.ndarray | None = None,
        heat_liquid: np.ndarray | None = None,
        heat_vapor: np.ndarray | None = None,
        enthalpy_liquid_interface: np.ndarray | None = None,
        enthalpy_vapor_interface: np.ndarray | None = None,
    ) -> AlphaInterfaceState:
        """Build geometry, ``Gamma_lv=a_i*j``, ``u_I`` and conservative sources.

        ``surface_mass_flux`` is Schrage's signed ``j`` in kg m^-2 s^-1. The
        four thermal arrays are optional as a group: ``Q_l`` and ``Q_v`` are
        volumetric [W/m^3], and interface enthalpies are [J/kg]. If supplied,
        the local thermal residual is checked against
        ``thermal_balance_tolerance`` and equal-and-opposite total-energy
        sources are returned.
        """
        alpha, rhol, rhov, ul, uv, j_input, extension = self._inputs(
            alpha_l, rho_liquid, rho_vapor, velocity_liquid, velocity_vapor,
            surface_mass_flux, velocity_extension,
        )
        ndim = alpha.ndim
        dx = self._spacing(spacing, ndim)
        grad = self._periodic_gradient(alpha, dx)
        area = np.linalg.norm(grad, axis=0)
        active = area > self.area_tolerance
        if np.any(np.abs(j_input[~active]) > self.surface_flux_tolerance):
            raise ValueError("nonzero Schrage surface flux was supplied where interface area is unresolved")
        j = np.where(active, j_input, 0.0)
        gamma = area * j
        normals = np.zeros_like(ul)
        normals[:, active] = -grad[:, active] / area[active]
        ui = extension.copy()
        uin = np.zeros(alpha.shape, dtype=float)
        max_jump_residual = 0.0
        for idx in zip(*np.where(active)):
            result = self.closure.evaluate(
                float(rhol[idx]), float(rhov[idx]),
                ul[(slice(None),) + idx], uv[(slice(None),) + idx],
                normals[(slice(None),) + idx],
                tangential_weights=self.tangential_weights,
                mass_flux=float(j[idx]),
            )
            ui[(slice(None),) + idx] = result.velocity
            uin[idx] = result.normal_speed
            max_jump_residual = max(max_jump_residual, abs(result.compatibility_residual))

        # Conservative phase mass and momentum transfer. alpha is moved by u_I;
        # do not add a duplicate Gamma/rho source to its geometric transport.
        sm_l, sm_v = -gamma, +gamma
        mom_l = -gamma[None, ...] * ui
        mom_v = +gamma[None, ...] * ui

        thermal_values = (heat_liquid, heat_vapor,
                          enthalpy_liquid_interface, enthalpy_vapor_interface)
        if all(value is None for value in thermal_values):
            se_l = se_v = thermal_residual = None
        elif any(value is None for value in thermal_values):
            raise ValueError("all four thermal arrays must be provided together")
        else:
            ql = self._field(heat_liquid, "heat_liquid", alpha.shape)
            qv = self._field(heat_vapor, "heat_vapor", alpha.shape)
            hl = self._field(enthalpy_liquid_interface, "enthalpy_liquid_interface", alpha.shape)
            hv = self._field(enthalpy_vapor_interface, "enthalpy_vapor_interface", alpha.shape)
            thermal_residual = ql - qv - gamma * (hv - hl)
            scale = np.maximum.reduce((np.abs(ql), np.abs(qv), np.abs(gamma * (hv - hl)), np.ones_like(alpha)))
            allowed = self.thermal_balance_tolerance + 1.0e-10 * scale
            if np.any(np.abs(thermal_residual) > allowed):
                raise ValueError("local energy transfer violates Q_l-Q_v=Gamma_lv*(h_v_i-h_l_i)")
            kinetic_i = 0.5 * np.sum(ui * ui, axis=0)
            se_l = -ql - gamma * (hl + kinetic_i)
            se_v = +qv + gamma * (hv + kinetic_i)

        return AlphaInterfaceState(
            alpha_l=alpha, area_density=area, interface_normal=normals,
            interface_velocity=ui, interface_normal_speed=uin,
            surface_mass_flux=j, gamma_lv=gamma, active_interface=active,
            mass_source_liquid=sm_l, mass_source_vapor=sm_v,
            momentum_source_liquid=mom_l, momentum_source_vapor=mom_v,
            energy_source_liquid=se_l, energy_source_vapor=se_v,
            thermal_balance_residual=thermal_residual,
            max_jump_residual=max_jump_residual,
        )

    def advance(
        self,
        alpha_l: np.ndarray,
        rho_liquid: np.ndarray,
        rho_vapor: np.ndarray,
        velocity_liquid: np.ndarray,
        velocity_vapor: np.ndarray,
        surface_mass_flux: np.ndarray,
        dt: float,
        spacing: float | Sequence[float],
        *,
        velocity_extension: np.ndarray | None = None,
        heat_liquid: np.ndarray | None = None,
        heat_vapor: np.ndarray | None = None,
        enthalpy_liquid_interface: np.ndarray | None = None,
        enthalpy_vapor_interface: np.ndarray | None = None,
    ) -> AlphaInterfaceState:
        """Advance one periodic first-order-upwind FV step without alpha clipping.

        ``alpha_new = alpha - dt div(alpha*u_I) + dt*alpha*div(u_I)``. A CFL
        violation or an update outside [0,1] raises rather than being hidden by
        clipping or renormalization.
        """
        if not np.isfinite(dt) or dt <= 0.0:
            raise ValueError("dt must be finite and positive")
        state = self.evaluate(
            alpha_l, rho_liquid, rho_vapor, velocity_liquid, velocity_vapor,
            surface_mass_flux, spacing, velocity_extension=velocity_extension,
            heat_liquid=heat_liquid, heat_vapor=heat_vapor,
            enthalpy_liquid_interface=enthalpy_liquid_interface,
            enthalpy_vapor_interface=enthalpy_vapor_interface,
        )
        alpha = state.alpha_l
        dx = self._spacing(spacing, alpha.ndim)
        fluxes: list[np.ndarray] = []
        div_alpha_ui = np.zeros_like(alpha)
        div_ui = np.zeros_like(alpha)
        cfl = np.zeros_like(alpha)
        for d in range(alpha.ndim):
            uf = 0.5 * (state.interface_velocity[d] + np.roll(state.interface_velocity[d], -1, axis=d))
            alpha_r = np.roll(alpha, -1, axis=d)
            flux = uf * np.where(uf >= 0.0, alpha, alpha_r)
            fluxes.append(flux)
            ul = np.roll(uf, 1, axis=d)
            div_alpha_ui += (flux - np.roll(flux, 1, axis=d)) / dx[d]
            div_ui += (uf - ul) / dx[d]
            cfl += dt * np.maximum(np.abs(uf), np.abs(ul)) / dx[d]
        max_cfl = float(np.max(cfl))
        if max_cfl > self.max_cfl:
            raise ValueError(f"explicit interface-advection CFL {max_cfl:.6g} exceeds {self.max_cfl:.6g}")
        alpha_next = alpha - dt * div_alpha_ui + dt * alpha * div_ui
        if (not np.all(np.isfinite(alpha_next))
                or float(np.min(alpha_next)) < -self.bounds_tolerance
                or float(np.max(alpha_next)) > 1.0 + self.bounds_tolerance):
            raise RuntimeError("alpha_l update violates [0,1]; reduce dt or use a bounded geometric/FCT face flux")
        return replace(state, alpha_next=alpha_next, alpha_face_fluxes=tuple(fluxes), max_cfl=max_cfl)
