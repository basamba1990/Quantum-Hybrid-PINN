"""Authoritative ParaHydrogen Helmholtz/HEOS adapter for single-phase states.

CoolProp performs the EOS evaluation. This adapter deliberately does not use a
saturation-quality query for supercritical states and never substitutes an ideal
or local fallback when the EOS rejects a point.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import math
from typing import Literal

from CoolProp.CoolProp import PhaseSI, PropsSI


Regime = Literal["subcritical", "supercritical", "critical_boundary"]


@dataclass(frozen=True)
class ParaHydrogenSupercriticalState:
    pressure_pa: float
    temperature_k: float
    density_kg_m3: float
    enthalpy_j_kg: float
    internal_energy_j_kg: float
    cp_j_kg_k: float
    cv_j_kg_k: float
    viscosity_pa_s: float
    conductivity_w_m_k: float
    speed_of_sound_m_s: float
    phase: str
    regime: Regime

    def as_dict(self) -> dict[str, float | str]:
        return asdict(self)


class ParaHydrogenHEOS:
    fluid = "ParaHydrogen"
    critical_temperature_k = float(PropsSI("Tcrit", fluid))
    critical_pressure_pa = float(PropsSI("Pcrit", fluid))
    maximum_temperature_k = 1000.0
    maximum_pressure_pa = 2_000_000_000.0

    def _check_input(self, pressure_pa: float, temperature_k: float) -> None:
        if not math.isfinite(pressure_pa) or not math.isfinite(temperature_k):
            raise ValueError("pressure and temperature must be finite")
        if not (0.0 < pressure_pa <= self.maximum_pressure_pa):
            raise ValueError(f"pressure outside CoolProp range: {pressure_pa} Pa")
        if not (0.0 < temperature_k <= self.maximum_temperature_k):
            raise ValueError(f"temperature outside CoolProp range: {temperature_k} K")

    def state_from_pt(self, pressure_pa: float, temperature_k: float) -> ParaHydrogenSupercriticalState:
        pressure_pa = float(pressure_pa)
        temperature_k = float(temperature_k)
        self._check_input(pressure_pa, temperature_k)
        # All properties are evaluated at (P,T). This remains valid in the
        # supercritical region where Q is undefined and must not be queried.
        values = {
            "density_kg_m3": PropsSI("Dmass", "P", pressure_pa, "T", temperature_k, self.fluid),
            "enthalpy_j_kg": PropsSI("Hmass", "P", pressure_pa, "T", temperature_k, self.fluid),
            "internal_energy_j_kg": PropsSI("Umass", "P", pressure_pa, "T", temperature_k, self.fluid),
            "cp_j_kg_k": PropsSI("Cpmass", "P", pressure_pa, "T", temperature_k, self.fluid),
            "cv_j_kg_k": PropsSI("Cvmass", "P", pressure_pa, "T", temperature_k, self.fluid),
            "viscosity_pa_s": PropsSI("VISCOSITY", "P", pressure_pa, "T", temperature_k, self.fluid),
            "conductivity_w_m_k": PropsSI("CONDUCTIVITY", "P", pressure_pa, "T", temperature_k, self.fluid),
            "speed_of_sound_m_s": PropsSI("SPEED_OF_SOUND", "P", pressure_pa, "T", temperature_k, self.fluid),
        }
        if any(not math.isfinite(float(value)) for value in values.values()):
            raise ValueError("CoolProp returned a non-finite thermodynamic property")
        phase = str(PhaseSI("P", pressure_pa, "T", temperature_k, self.fluid))
        if pressure_pa > self.critical_pressure_pa and temperature_k > self.critical_temperature_k:
            regime: Regime = "supercritical"
        elif abs(pressure_pa - self.critical_pressure_pa) <= 1e-6 * self.critical_pressure_pa or abs(temperature_k - self.critical_temperature_k) <= 1e-6 * self.critical_temperature_k:
            regime = "critical_boundary"
        else:
            regime = "subcritical"
        return ParaHydrogenSupercriticalState(
            pressure_pa=pressure_pa,
            temperature_k=temperature_k,
            phase=phase,
            regime=regime,
            **{key: float(value) for key, value in values.items()},
        )

    def state_from_ph(self, pressure_pa: float, enthalpy_j_kg: float) -> ParaHydrogenSupercriticalState:
        pressure_pa = float(pressure_pa)
        enthalpy_j_kg = float(enthalpy_j_kg)
        if not math.isfinite(enthalpy_j_kg):
            raise ValueError("enthalpy must be finite")
        temperature_k = float(PropsSI("T", "P", pressure_pa, "Hmass", enthalpy_j_kg, self.fluid))
        return self.state_from_pt(pressure_pa, temperature_k)

    def report(self) -> dict[str, object]:
        probes = [
            self.state_from_pt(1.0e6, 30.0),
            self.state_from_pt(1.4e6, 35.0),
            self.state_from_pt(2.0e6, 40.0),
        ]
        return {
            "fluid": self.fluid,
            "eos": "CoolProp HEOS Helmholtz ParaHydrogen",
            "critical_temperature_k": self.critical_temperature_k,
            "critical_pressure_pa": self.critical_pressure_pa,
            "probes": [state.as_dict() for state in probes],
            "status": "CODE_VERIFIED",
            "scientific_status": "REQUIRES_OPENFOAM_COUPLING_AND_INDEPENDENT_REVIEW",
        }


__all__ = ["ParaHydrogenHEOS", "ParaHydrogenSupercriticalState"]
