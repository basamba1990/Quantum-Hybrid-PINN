from __future__ import annotations

import hashlib
import os
import sys
import unittest
from copy import deepcopy
from datetime import datetime, timezone
from unittest.mock import patch

from fastapi.testclient import TestClient

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from lame_trace_contract import canonical_bytes, sha256_hex
from lame_trace_http import create_app


class QHPHttpTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(create_app())
        self.headers = {"X-API-Key": "test-secret", "X-Idempotency-Key": "request-001"}
        self.envelope = self._envelope()

    @staticmethod
    def _envelope() -> dict:
        now = datetime(2026, 12, 18, 7, 0, tzinfo=timezone.utc).isoformat()
        measurement = {
            "measurement_id": "measurement-001",
            "source_id": "synthetic-sensor-001",
            "quantity": "temperature",
            "value": 25.0,
            "unit": "degC",
            "observed_at": now,
            "received_at": now,
            "source_metadata": {"kind": "synthetic"},
        }
        measurement["data_sha256"] = sha256_hex(measurement)
        exact_input = {
            "trace_id": "trace-001",
            "measurement_id": "measurement-001",
            "source_id": "synthetic-sensor-001",
            "quantity": "temperature",
            "value": 298.15,
            "unit": "K",
            "parameters": {"fluid_type": "H2", "pressure_pa": 101325.0},
        }
        transmission = {
            "transmission_id": "transmission-001",
            "target": "QHP",
            "exact_qhp_input": exact_input,
        }
        transmission["input_sha256"] = sha256_hex(exact_input)
        result = {
            "execution_id": "placeholder-execution",
            "status": "PENDING",
        }
        return {
            "contract_version": "lame-trace-envelope.v1",
            "canonicalization": "lame-json-utf8-sortkeys.v1",
            "trace_id": "trace-001",
            "provenance": {
                "kind": "synthetic",
                "reference": "test",
                "instrumentation": {"status": "unavailable", "reason": "synthetic input"},
                "calibration": {"status": "unavailable", "reason": "synthetic input"},
                "uncertainty": {"status": "unavailable", "reason": "synthetic input"},
            },
            "measurement": measurement,
            "validation": {"status": "PASS", "checks": ["contract", "temperature"]},
            "transmission": transmission,
            "model_execution": {
                "model_id": "pending",
                "model_version": "pending",
                "execution_id": "placeholder-execution",
                "consumed_input_sha256": transmission["input_sha256"],
                "result": result,
                "result_sha256": sha256_hex(result),
            },
            "integrity": {
                "hash_algorithm": "SHA-256",
                "hash_scope": "canonical UTF-8 JSON bytes of each named object before its digest field is added",
            },
        }

    def test_health_is_lightweight_and_public(self) -> None:
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")

    def test_missing_or_wrong_key_is_rejected(self) -> None:
        with patch.dict(os.environ, {"QHP_API_KEY": "test-secret"}):
            self.assertEqual(self.client.post("/v1/trace/execute", json=self.envelope).status_code, 401)
            response = self.client.post(
                "/v1/trace/execute", json=self.envelope, headers={"X-API-Key": "wrong"}
            )
            self.assertEqual(response.status_code, 401)
            self.assertEqual(response.json()["error"]["code"], "UNAUTHENTICATED")

    def test_executes_pvt_and_replays_identically(self) -> None:
        with patch.dict(os.environ, {"QHP_API_KEY": "test-secret"}):
            first = self.client.post("/v1/trace/execute", json=self.envelope, headers=self.headers)
            self.assertEqual(first.status_code, 201)
            body = first.json()
            self.assertEqual(body["model_execution"]["model_id"], "qhp.local.pvt-physics-engine")
            self.assertEqual(body["model_execution"]["model_version"], "pvt-density-synthetic-v1")
            self.assertEqual(body["model_execution"]["result"]["temperature_k"], 298.15)
            self.assertEqual(body["model_execution"]["consumed_input_sha256"], body["transmission"]["input_sha256"])

            replay = self.client.post("/v1/trace/execute", json=self.envelope, headers=self.headers)
            self.assertEqual(replay.status_code, 200)
            self.assertEqual(replay.json(), body)
            self.assertEqual(replay.headers["X-Idempotent-Replay"], "true")

    def test_same_key_with_changed_content_is_conflict(self) -> None:
        with patch.dict(os.environ, {"QHP_API_KEY": "test-secret"}):
            self.assertEqual(self.client.post("/v1/trace/execute", json=self.envelope, headers=self.headers).status_code, 201)
            changed = deepcopy(self.envelope)
            changed["measurement"]["value"] = 26.0
            response = self.client.post("/v1/trace/execute", json=changed, headers=self.headers)
            self.assertEqual(response.status_code, 409)
            self.assertEqual(response.json()["error"]["code"], "IDEMPOTENCY_CONFLICT")

    def test_invalid_envelope_is_structured(self) -> None:
        with patch.dict(os.environ, {"QHP_API_KEY": "test-secret"}):
            invalid = deepcopy(self.envelope)
            invalid["measurement"]["unit"] = "C"
            response = self.client.post("/v1/trace/execute", json=invalid, headers=self.headers)
            self.assertEqual(response.status_code, 422)
            self.assertEqual(response.json()["error"]["code"], "INVALID_ENVELOPE")

    def test_request_size_limit(self) -> None:
        with patch.dict(os.environ, {"QHP_API_KEY": "test-secret"}):
            response = self.client.post(
                "/v1/trace/execute", content=b"x" * (256 * 1024 + 1), headers=self.headers
            )
            self.assertEqual(response.status_code, 413)


if __name__ == "__main__":
    unittest.main()
