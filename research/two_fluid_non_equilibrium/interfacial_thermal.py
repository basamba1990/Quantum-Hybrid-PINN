"""Local two-fluid interfacial thermal balance using CoolProp.

The module computes a bounded interface temperature, conductive heat rates,
and a Schrage mass flux. It reports volumetric source terms in W/m3. It does
not update phase masses or volume fraction; those require a coupled volume
fraction closure in the finite-volume solver.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

from CoolProp.CoolProp import PropsSI


@dataclass(frozen=True)
class ThermalBalance:
    interface_temperature: float
    area_density: float                 # interfacial area / cell volume [1/m]
    heat_liquid: float                  # Q_l, positive liquid -> interface [W/m3]
    heat_vapor: float                   # Q_v, positive interface -> vapor [W/m3]
    surface_mass_flux: float            # j, positive evaporation [kg/m2/s]
    mass_transfer: float                # Gamma, positive evaporation [kg/m3/s]
    interface_enthalpy_liquid: float    # saturated liquid h(T_i) [J/kg]
    interface_enthalpy_vapor: float     # saturated vapor h(T_i) [J/kg]
    latent_heat: float                  # h_fg [J/kg]
    residual: float                     # Q_l - Q_v - Gamma*h_fg [W/m3]
    conductivity_liquid: float          # [W/m/K]
    conductivity_vapor: float           # [W/m/K]


@dataclass(frozen=True)
class InterfacialThermalBalance:
    fluid: str = "ParaHydrogen"
    accommodation: float = 0.05
    specific_gas_constant: float = 8.314462618 / 2.01588e-3
    root_tolerance: float = 1e-14
    max_iterations: int = 100
    area_tolerance: float = 1e-6

    def __post_init__(self) -> None:
        if not (0.0 < self.accommodation <= 1.0):
            raise ValueError("accommodation must be in (0, 1]")
        if not (self.specific_gas_constant > 0 and self.root_tolerance > 0
                and self.max_iterations > 0 and self.area_tolerance >= 0):
            raise ValueError("invalid thermal-balance numerical parameters")

    def evaluate(
        self,
        *,
        temperature_liquid: float,
        temperature_vapor: float,
        pressure_vapor: float,
        distance_liquid: float,
        distance_vapor: float,
        area_density: float,
    ) -> ThermalBalance:
        """Solve local balance; distances [m], pressure [Pa], area density [1/m]."""
        values = (temperature_liquid, temperature_vapor, pressure_vapor,
                  distance_liquid, distance_vapor, area_density)
        if not all(math.isfinite(float(x)) for x in values):
            raise ValueError("thermal state and geometry must be finite")
        if temperature_liquid <= 0 or temperature_vapor <= 0 or pressure_vapor < 0:
            raise ValueError("temperatures must be positive and vapor pressure nonnegative")
        if distance_liquid <= 0 or distance_vapor <= 0 or area_density < 0:
            raise ValueError("distances must be positive and area_density nonnegative")
        Ttriple = float(PropsSI("Ttriple", self.fluid))
        Tcrit = float(PropsSI("Tcrit", self.fluid))
        if area_density <= self.area_tolerance:
            Ti = 0.5 * (temperature_liquid + temperature_vapor)
            return ThermalBalance(Ti, area_density, 0.0, 0.0, 0.0, 0.0,
                                  0.0, 0.0, 0.0, 0.0, 0.0, 0.0)

        kl = float(PropsSI("L", "T", temperature_liquid, "Q", 0, self.fluid))
        kv = float(PropsSI("L", "T", temperature_vapor, "Q", 1, self.fluid))
        if not (math.isfinite(kl) and math.isfinite(kv) and kl > 0 and kv > 0):
            raise ValueError("CoolProp returned non-positive or non-finite conductivity")
        lower = max(Ttriple + 1e-5, min(temperature_liquid, temperature_vapor) - 1.0)
        upper = min(Tcrit - 1e-5, max(temperature_liquid, temperature_vapor) + 1.0)
        if not lower < upper:
            raise ValueError("no interface-temperature bracket inside the CoolProp EOS domain")

        def terms(Ti: float) -> tuple[float, float, float, float, float, float, float, float]:
            ql_surface = kl * (temperature_liquid - Ti) / distance_liquid
            qv_surface = kv * (Ti - temperature_vapor) / distance_vapor
            psat = float(PropsSI("P", "T", Ti, "Q", 0, self.fluid))
            coefficient = self.accommodation / (2.0 - self.accommodation)
            gamma_surface = coefficient * (
                psat / math.sqrt(2.0 * math.pi * self.specific_gas_constant * Ti)
                - pressure_vapor / math.sqrt(2.0 * math.pi * self.specific_gas_constant * temperature_vapor)
            )
            h_liquid_i = float(PropsSI("H", "T", Ti, "Q", 0, self.fluid))
            h_vapor_i = float(PropsSI("H", "T", Ti, "Q", 1, self.fluid))
            hfg = h_vapor_i - h_liquid_i
            gamma = area_density * gamma_surface
            residual = area_density * (ql_surface - qv_surface - gamma_surface * hfg)
            return (ql_surface, qv_surface, gamma_surface, gamma,
                    h_liquid_i, h_vapor_i, hfg, residual)

        flo, fhi = terms(lower)[-1], terms(upper)[-1]
        if not (math.isfinite(flo) and math.isfinite(fhi)) or flo * fhi > 0:
            raise ValueError(
                f"thermal balance is not bracketed in CoolProp domain: residuals {flo:.6g}, {fhi:.6g} W/m3"
            )
        for _ in range(self.max_iterations):
            mid = 0.5 * (lower + upper)
            fm = terms(mid)[-1]
            if abs(fm) <= self.root_tolerance * max(abs(flo), abs(fhi), 1.0):
                lower = upper = mid
                break
            if flo * fm <= 0:
                upper, fhi = mid, fm
            else:
                lower, flo = mid, fm
            if upper - lower <= self.root_tolerance * max(abs(mid), 1.0):
                break
        Ti = 0.5 * (lower + upper)
        ql_surface, qv_surface, j_surface, gamma, h_liquid_i, h_vapor_i, hfg, _ = terms(Ti)
        Ql, Qv = area_density * ql_surface, area_density * qv_surface
        residual = Ql - Qv - gamma * hfg
        return ThermalBalance(
            interface_temperature=Ti, area_density=area_density,
            heat_liquid=Ql, heat_vapor=Qv, surface_mass_flux=j_surface,
            mass_transfer=gamma, interface_enthalpy_liquid=h_liquid_i,
            interface_enthalpy_vapor=h_vapor_i, latent_heat=hfg,
            residual=residual, conductivity_liquid=kl,
            conductivity_vapor=kv,
        )
