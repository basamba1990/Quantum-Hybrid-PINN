import pytest

from lh2_thermo_contract import LH2ThermoContract
from state_action_validation import (
    StateAction,
    calibrate_absolute_pressure,
    coverage,
    validate_state_action_evidence,
)


def test_para_hydrogen_contract_is_explicitly_subcritical():
    thermo = LH2ThermoContract()
    assert thermo.fluid == "ParaHydrogen"
    assert thermo.composition == "ParaHydrogen"
    assert thermo.validity == "SUBCRITICAL_ONLY"
    assert thermo.domain.temperature_max_k < thermo.critical_temperature_k
    assert thermo.domain.pressure_max_pa < thermo.critical_pressure_pa


def test_state_action_rejects_critical_temperature():
    thermo = LH2ThermoContract()
    sample = StateAction(
        case_id="case-001",
        time_s=0.0,
        delta_t_s=1.0,
        state={"pressure_abs_pa": 100_000.0, "temperature_k": 33.0},
        action={"heat_flux_w_m2": 100.0},
    )
    with pytest.raises(ValueError, match="temperature"):
        sample.validate(thermo)


def test_conformal_calibration_reports_coverage():
    calibration = calibrate_absolute_pressure([100, 110, 90, 105], [102, 108, 91, 100], alpha=0.1)
    assert calibration.absolute_residual_quantile_pa >= 0
    assert calibration.calibration_count == 4
    assert 0 <= coverage([100, 110], [102, 108], calibration) <= 1


def test_missing_evidence_is_undetermined_and_unvalidated():
    result = validate_state_action_evidence({})
    assert result["status"] == "UNVALIDATED"
    assert result["decision"] == "UNDETERMINED"
    assert result["blocking_reasons"]


def test_complete_evidence_is_action_eligible():
    evidence = {
        "oracle_run_id": "oracle-001",
        "state_action_contract": {"version": "v1"},
        "calibration": {"alpha": 0.1, "radius_pa": 500.0, "calibration_count": 20, "method": "split_conformal_absolute_residual"},
        "residuals": {"mass": 1e-5, "momentum": 2e-5, "energy": 3e-5, "phase_change": 4e-5},
        "comparison": {"cfd_mae_pa": 100.0, "cfd_rmse_pa": 150.0, "cfd_bias_pa": 2.0},
        "policy": {"rule_id": "LH2-WARN-TRIP-001", "version": "1.0", "approved_by": "process-safety-review"},
        "domain_status": "SUBCRITICAL_VALIDATED_DOMAIN",
        "oracle_independent": True,
        "split_protocol": "train_calibration_test_trajectory_disjoint",
    }
    result = validate_state_action_evidence(evidence)
    assert result["status"] == "VALIDATED"
    assert result["decision"] == "ACTION_ELIGIBLE"
