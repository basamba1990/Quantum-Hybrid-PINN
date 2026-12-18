from __future__ import annotations

import hashlib
import json
import math
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "apps" / "api"))

from industrial_measurement_traceability.core.contract_v1 import CANONICALIZATION, CONTRACT_VERSION, ContractValidationError, canonical_v1_bytes, sha256_v1_hex, validate_envelope
from industrial_measurement_traceability.core.service import InMemoryAppendOnlyEventStore, MeasurementTraceService
from industrial_measurement_traceability.models.contracts import ModelResult
from industrial_measurement_traceability.core.errors import ModelEvidenceMismatch
from lame_trace_contract import CANONICALIZATION as QHP_CANONICALIZATION, CONTRACT_VERSION as QHP_CONTRACT_VERSION, canonical_bytes as qhp_canonical_bytes, validate_v1_envelope


VECTOR_PATH = REPO / "contracts" / "lame-trace-envelope.v1.vectors.json"


def build_synthetic_envelope():
    measurement = {
        "measurement_id": "measurement-synthetic-0001",
        "source_id": "source-synthetic-0001",
        "quantity": "temperature",
        "value": 25.0,
        "unit": "degC",
        "observed_at": "2026-12-17T22:29:58Z",
        "received_at": "2026-12-17T22:30:00Z",
        "source_metadata": {"origin": "synthetic_unit_test_fixture"},
    }
    qhp_input = {
        "trace_id": "trace-synthetic-0001",
        "measurement_id": measurement["measurement_id"],
        "source_id": measurement["source_id"],
        "quantity": "temperature",
        "value": 298.15,
        "unit": "K",
    }
    result = {"execution_id": "exec-synthetic-test-0001", "fixture": "no_model_executed"}
    return {
        "contract_version": CONTRACT_VERSION,
        "canonicalization": CANONICALIZATION,
        "trace_id": "trace-synthetic-0001",
        "provenance": {
            "kind": "synthetic",
            "reference": "unit-test fixture only; no instrument or model execution",
            "instrumentation": {"status": "unavailable", "reason": "no instrument used"},
            "calibration": {"status": "unavailable", "reason": "not supplied"},
            "uncertainty": {"status": "unavailable", "reason": "not supplied"},
        },
        "measurement": {**measurement, "data_sha256": sha256_v1_hex(measurement)},
        "validation": {"status": "PASS", "checks": ["synthetic_fixture", "finite_value", "unit_contract"]},
        "transmission": {
            "transmission_id": "tx:trace-synthetic-0001",
            "target": "QHP",
            "exact_qhp_input": qhp_input,
            "input_sha256": sha256_v1_hex(qhp_input),
        },
        "model_execution": {
            "model_id": "QHP-test-fixture",
            "model_version": "no-model-executed",
            "execution_id": result["execution_id"],
            "consumed_input_sha256": sha256_v1_hex(qhp_input),
            "result": result,
            "result_sha256": sha256_v1_hex(result),
        },
        "integrity": {
            "hash_algorithm": "SHA-256",
            "hash_scope": "canonical UTF-8 JSON bytes of each named object before its digest field is added",
        },
    }


class ContractV1Tests(unittest.TestCase):
    def test_installed_imt_library_and_qhp_implement_the_same_contract_version(self):
        self.assertEqual(CONTRACT_VERSION, QHP_CONTRACT_VERSION)
        self.assertEqual(CANONICALIZATION, QHP_CANONICALIZATION)

    def test_python_canonicalization_matches_all_shared_vectors(self):
        data = json.loads(VECTOR_PATH.read_text(encoding="utf-8"))
        self.assertEqual(data["canonicalization"], CANONICALIZATION)
        for vector in data["cases"]:
            if "special_value" in vector:
                n = {"nan": math.nan, "inf": math.inf, "-inf": -math.inf}[vector["special_value"]]
                value = {"value": n}
            else:
                value = vector["value"]
            raw = canonical_v1_bytes(value)
            self.assertEqual(raw.decode("utf-8"), vector["expected_canonical_utf8"])
            self.assertEqual(hashlib.sha256(raw).hexdigest(), vector["expected_sha256"])
            self.assertEqual(raw, qhp_canonical_bytes(value))

    def test_canonicalization_rejects_unsafe_integer_values(self):
        with self.assertRaises(ValueError):
            canonical_v1_bytes({"value": 9007199254740992})
        with self.assertRaises(ValueError):
            qhp_canonical_bytes({"value": 9007199254740992})

    def test_synthetic_envelope_is_deterministic_and_valid_under_both_implementations(self):
        env = build_synthetic_envelope()
        self.assertEqual(env, build_synthetic_envelope())
        self.assertEqual(env["measurement"]["unit"], "degC")
        self.assertEqual(env["measurement"]["value"], 25.0)
        self.assertEqual(env["transmission"]["exact_qhp_input"]["unit"], "K")
        self.assertEqual(env["transmission"]["exact_qhp_input"]["value"], 298.15)
        self.assertEqual(env["model_execution"]["consumed_input_sha256"], env["transmission"]["input_sha256"])
        self.assertEqual(env["provenance"]["instrumentation"]["status"], "unavailable")
        self.assertEqual(env["provenance"]["calibration"]["status"], "unavailable")
        self.assertEqual(env["provenance"]["uncertainty"]["status"], "unavailable")
        validate_envelope(env)
        validate_v1_envelope(env)

    def test_contract_rejects_missing_fields_changed_data_bad_units_and_ids(self):
        env = build_synthetic_envelope()
        missing = json.loads(json.dumps(env))
        del missing["transmission"]["transmission_id"]
        with self.assertRaises(ContractValidationError):
            validate_envelope(missing)
        tampered = json.loads(json.dumps(env))
        tampered["measurement"]["value"] = 26
        with self.assertRaises(ContractValidationError):
            validate_envelope(tampered)
        invalid_unit = json.loads(json.dumps(env))
        invalid_unit["transmission"]["exact_qhp_input"]["unit"] = "degC"
        with self.assertRaises(ContractValidationError):
            validate_envelope(invalid_unit)
        invalid_id = json.loads(json.dumps(env))
        invalid_id["trace_id"] = ""
        with self.assertRaises(ContractValidationError):
            validate_envelope(invalid_id)

    def test_missing_instrument_calibration_and_uncertainty_are_explicit(self):
        env = build_synthetic_envelope()
        for field in ("instrumentation", "calibration", "uncertainty"):
            broken = json.loads(json.dumps(env))
            del broken["provenance"][field]
            with self.assertRaises(ContractValidationError):
                validate_envelope(broken)

    def test_invalid_qhp_consumed_input_digest_is_rejected(self):
        class BadRunner:
            model_version = "bad-v1"
            runner_id = "test.bad-runner"
            def run(self, run_id, canonical_input, parameters):
                return ModelResult(run_id, self.model_version, {"value": 1}, "0" * 64, parameters)

        now = datetime(2026, 12, 17, 22, 30, 0, tzinfo=timezone.utc)
        service = MeasurementTraceService(InMemoryAppendOnlyEventStore(), BadRunner(), clock=lambda: now)
        accepted = service.receive({
            "measurement_id": "invalid-response-test-1", "source_id": "invalid-response-source",
            "quantity": "temperature", "value": 20, "unit": "degC",
            "observed_at": now.isoformat(), "synthetic": True,
        }, "test-owner")
        with self.assertRaises(ModelEvidenceMismatch):
            service.execute(accepted["trace_id"], "test-owner", "bad-v1")


if __name__ == "__main__":
    unittest.main()
