from uuid import uuid4

import pytest
from pydantic import ValidationError

from analysis_submission_contract import AnalysisSubmissionRequest


def make_request(scenario_inputs):
    return {
        "project_id": str(uuid4()),
        "analysisId": "analysis-test",
        "name": "LH2 contract test",
        "userId": "user-test",
        "scenario_type": "LH2_INTERNAL_TRANSIENT",
        "scenario_inputs": scenario_inputs,
    }


@pytest.mark.parametrize(
    "inputs",
    [
        {"fluid": "PARAHYDROGEN_PENDING_APPROVAL"},
        {"fluid_type": "PARAHYDROGEN_PENDING_APPROVAL"},
        {"fluid": "PARAHYDROGEN", "fluid_type": "NORMAL_HYDROGEN_PENDING_APPROVAL"},
        {"fluid": 1, "fluid_type": "ORTHOHYDROGEN_PENDING_APPROVAL"},
    ],
)
def test_pending_hydrogen_composition_is_rejected_server_side(inputs):
    with pytest.raises(ValidationError, match="pending approval"):
        AnalysisSubmissionRequest.model_validate(make_request(inputs))


@pytest.mark.parametrize(
    "inputs,missing_field",
    [
        ({"initial_temperature_K": 20.3, "initial_pressure_bar_abs": 1.2}, "composition"),
        ({"fluid": "PARAHYDROGEN", "initial_pressure_bar_abs": 1.2}, "initial_temperature_K"),
        ({"fluid": "PARAHYDROGEN", "initial_temperature_K": 20.3}, "initial_pressure_bar_abs"),
    ],
)
def test_lh2_submission_requires_composition_and_reference_state(inputs, missing_field):
    with pytest.raises(ValidationError, match=missing_field):
        AnalysisSubmissionRequest.model_validate(make_request(inputs))


@pytest.mark.parametrize(
    "key,value",
    [
        ("initial_temperature_K", 0),
        ("initial_temperature_K", -1),
        ("initial_temperature_K", float("nan")),
        ("initial_temperature_K", float("inf")),
        ("initial_temperature_K", float("-inf")),
        ("initial_temperature_K", "nan"),
        ("initial_temperature_K", True),
        ("initial_pressure_bar_abs", 0),
        ("initial_pressure_bar_abs", -1),
        ("initial_pressure_bar_abs", float("nan")),
        ("initial_pressure_bar_abs", float("inf")),
        ("initial_pressure_bar_abs", float("-inf")),
        ("initial_pressure_bar_abs", "inf"),
        ("initial_pressure_bar_abs", False),
    ],
)
def test_nonpositive_or_nonfinite_reference_state_is_rejected(key, value):
    inputs = {
        "fluid": "PARAHYDROGEN",
        "initial_temperature_K": 20.3,
        "initial_pressure_bar_abs": 1.2,
    }
    inputs[key] = value

    with pytest.raises(ValidationError, match="finite positive number"):
        AnalysisSubmissionRequest.model_validate(make_request(inputs))


def test_finite_positive_reference_state_is_accepted():
    request = AnalysisSubmissionRequest.model_validate(
        make_request(
            {
                "fluid": "PARAHYDROGEN",
                "initial_temperature_K": 20.3,
                "initial_pressure_bar_abs": 1.2,
            }
        )
    )

    assert request.scenario_inputs["initial_temperature_K"] == 20.3
    assert request.scenario_inputs["initial_pressure_bar_abs"] == 1.2


def test_generic_scenario_can_omit_lh2_specific_inputs():
    payload = make_request({})
    payload["scenario_type"] = "H2_PIPELINE"

    request = AnalysisSubmissionRequest.model_validate(payload)
    assert request.scenario_inputs == {}
