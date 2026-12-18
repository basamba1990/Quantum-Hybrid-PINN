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
QHP_ROOT = REPO.parent / "qhp"
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(QHP_ROOT / "apps" / "api"))

from industrial_measurement_traceability.core.contract_v1 import ContractValidationError, canonical_v1_bytes, sha256_v1_hex, validate_envelope
from industrial_measurement_traceability.core.service import InMemoryAppendOnlyEventStore, MeasurementTraceService
from industrial_measurement_traceability.models.contracts import ModelResult
from industrial_measurement_traceability.core.errors import ModelEvidenceMismatch
from scripts.lame_trace_demo import build_demo
from lame_trace_contract import canonical_bytes as qhp_canonical_bytes, validate_v1_envelope


VECTOR_PATH = REPO / "contracts" / "lame-trace-envelope.v1.vectors.json"


class ContractV1Tests(unittest.TestCase):
    def test_shared_schema_and_vectors_are_identical_in_both_repositories(self):
        shared = REPO.parent.parent / "shared-contract"
        for name in ("lame-trace-envelope.v1.schema.json", "lame-trace-envelope.v1.vectors.json"):
            imt = (REPO / "contracts" / name).read_bytes()
            qhp = (QHP_ROOT / "contracts" / name).read_bytes()
            common = (shared / name).read_bytes()
            self.assertEqual(imt, qhp)
            self.assertEqual(imt, common)

    def test_python_canonicalization_matches_all_shared_vectors(self):
        data = json.loads(VECTOR_PATH.read_text(encoding="utf-8"))
        self.assertEqual(data["canonicalization"], "lame-json-utf8-sortkeys.v1")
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

    def test_demo_receipt_repeats_identically_and_tracks_unit_conversion(self):
        first, record = build_demo()
        second, _ = build_demo()
        self.assertEqual(first, second)
        self.assertEqual(first["receipt_sha256"], sha256_v1_hex({k: v for k, v in first.items() if k != "receipt_sha256"}))
        self.assertEqual(record["status"], "VERIFIED_SOFTWARE_TRACE")
        env = first["envelope"]
        self.assertEqual(env["measurement"]["unit"], "degC")
        self.assertEqual(env["measurement"]["value"], 25.0)
        self.assertEqual(env["transmission"]["exact_qhp_input"]["unit"], "K")
        self.assertEqual(env["transmission"]["exact_qhp_input"]["value"], 298.15)
        self.assertEqual(env["model_execution"]["execution_id"], first["software_trace"]["run_id"])
        self.assertEqual(env["model_execution"]["consumed_input_sha256"], env["transmission"]["input_sha256"])
        self.assertTrue(first["software_trace"]["event_chain_valid"])
        self.assertEqual(first["claims"]["pccv"], "not invoked")
        self.assertFalse(first["claims"]["independent_model_execution_proof"])
        self.assertEqual(env["provenance"]["instrumentation"]["status"], "unavailable")
        self.assertEqual(env["provenance"]["calibration"]["status"], "unavailable")
        self.assertEqual(env["provenance"]["uncertainty"]["status"], "unavailable")
        validate_envelope(env)
        validate_v1_envelope(env)

    def test_contract_rejects_missing_fields_changed_data_bad_units_and_ids(self):
        receipt, _ = build_demo()
        env = receipt["envelope"]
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
        receipt, _ = build_demo()
        env = receipt["envelope"]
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
