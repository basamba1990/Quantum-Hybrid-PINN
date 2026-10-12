from lh2_supercritical_eos import ParaHydrogenHEOS


def test_para_hydrogen_eos_evaluates_subcritical_state():
    eos = ParaHydrogenHEOS()
    state = eos.state_from_pt(1_000_000.0, 30.0)
    assert state.regime == "subcritical"
    assert state.density_kg_m3 > 0
    assert state.cp_j_kg_k > 0
    assert state.speed_of_sound_m_s > 0


def test_para_hydrogen_eos_evaluates_supercritical_state_without_quality_query():
    eos = ParaHydrogenHEOS()
    state = eos.state_from_pt(1_400_000.0, 35.0)
    assert state.regime == "supercritical"
    assert state.density_kg_m3 > 0
    assert state.enthalpy_j_kg > 0
    assert state.phase


def test_enthalpy_round_trip_is_finite():
    eos = ParaHydrogenHEOS()
    original = eos.state_from_pt(2_000_000.0, 40.0)
    recovered = eos.state_from_ph(original.pressure_pa, original.enthalpy_j_kg)
    assert abs(recovered.temperature_k - original.temperature_k) < 1e-6
