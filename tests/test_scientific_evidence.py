from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "apps" / "api"))

from scientific_evidence import (  # noqa: E402
    EvidencePackageValidationError,
    build_evidence_package,
    canonical_bytes,
    sha256_hex,
    validate_evidence_package,
)


class ScientificEvidencePackageTests(unittest.TestCase):
    def _package(self):
        return build_evidence_package(
            execution_id="exec-b5-0001",
            input_payload={"quantity": "temperature", "unit": "K", "value": 20.3},
            result_payload={"execution_id": "exec-b5-0001", "solver": "qhp-fixture", "value": 1.25},
            temperature_value=20.3,
            temperature_unit="K",
            provenance={
                "source_kind": "synthetic",
                "source_reference": "unit-test fixture; no LAME measurement",
                "instrumentation": {"status": "unavailable", "reason": "no instrument used"},
                "calibration": {"status": "unavailable", "reason": "not supplied"},
                "uncertainty": {"status": "unavailable", "reason": "not supplied"},
            },
            checks=["input_hash", "result_hash"],
        )

    def test_package_is_deterministic_and_hashes_are_reproducible(self):
        first = self._package()
        second = self._package()
        self.assertEqual(first, second)
        self.assertEqual(first["execution"]["input_sha256"], sha256_hex(first["execution"]["input"]))
        self.assertEqual(first["execution"]["result_sha256"], sha256_hex(first["execution"]["result"]))
        self.assertEqual(canonical_bytes({"b": 2, "a": "é"}), '{"a":"é","b":2}'.encode("utf-8"))
        validate_evidence_package(first)

    def test_software_pass_does_not_claim_metrological_or_scientific_validation(self):
        package = self._package()
        self.assertEqual(package["validation"], {
            "software": "PASS",
            "metrological": "INCONCLUSIVE",
            "scientific": "INCONCLUSIVE",
            "overall": "INCONCLUSIVE",
            "checks": ["input_hash", "result_hash"],
        })

    def test_tampering_with_input_result_or_temperature_is_rejected(self):
        for field, mutation in (
            ("input", lambda obj: obj["execution"]["input"].update(value=21.3)),
            ("result", lambda obj: obj["execution"]["result"].update(value=9)),
            ("temperature", lambda obj: obj["temperature"].update(normalized_kelvin=21.3)),
        ):
            package = copy.deepcopy(self._package())
            mutation(package)
            with self.subTest(field=field), self.assertRaises(EvidencePackageValidationError):
                validate_evidence_package(package)

    def test_status_derivation_supports_fail_and_full_pass(self):
        package = build_evidence_package(
            execution_id="exec-b5-0002",
            input_payload={"x": 1},
            result_payload={"y": 2},
            temperature_value=25,
            temperature_unit="degC",
            provenance={
                "source_kind": "experimental",
                "source_reference": "caller-provided reference; not generated here",
                "instrumentation": {"status": "available", "reason": "declared by caller"},
                "calibration": {"status": "available", "reason": "declared by caller"},
                "uncertainty": {"status": "available", "reason": "declared by caller"},
            },
            software_status="PASS",
            metrological_status="PASS",
            scientific_status="PASS",
        )
        self.assertEqual(package["validation"]["overall"], "PASS")
        package["validation"]["scientific"] = "FAIL"
        self.assertRaises(EvidencePackageValidationError, validate_evidence_package, package)

    def test_temperature_below_absolute_zero_is_rejected(self):
        with self.assertRaises(EvidencePackageValidationError):
            self._package()["temperature"]
            build_evidence_package(
                execution_id="exec-b5-invalid",
                input_payload={},
                result_payload={},
                temperature_value=-274,
                temperature_unit="degC",
                provenance={"source_kind": "synthetic", "source_reference": "test", "instrumentation": {"status": "unavailable", "reason": "none"}, "calibration": {"status": "unavailable", "reason": "none"}, "uncertainty": {"status": "unavailable", "reason": "none"}},
            )


if __name__ == "__main__":
    unittest.main()
