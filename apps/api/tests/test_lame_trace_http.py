from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import sys
import tempfile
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
        self.tempdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tempdir.name, "qhp-executions.sqlite3")
        self.client = TestClient(create_app(db_path=self.db_path))
        self.headers = {"X-API-Key": "test-secret", "X-Idempotency-Key": "request-001"}
        self.envelope = self._envelope()

    def tearDown(self) -> None:
        self.client.close()
        self.tempdir.cleanup()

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

    def test_service_authentication_never_echoes_key_and_protects_reads(self) -> None:
        secret = "never-return-this-service-key"
        with patch.dict(os.environ, {"QHP_API_KEY": secret}):
            response = self.client.get("/v1/trace/executions/by-request", params={"request_id": "x"})
            self.assertEqual(response.status_code, 401)
            self.assertNotIn(secret, response.text)
            authorized = self.client.get(
                "/v1/trace/executions/by-request",
                params={"request_id": "missing"},
                headers={"Authorization": f"Bearer {secret}"},
            )
            self.assertEqual(authorized.status_code, 404)
            self.assertNotIn(secret, authorized.text)

    def test_lookup_identifier_is_bounded(self) -> None:
        with patch.dict(os.environ, {"QHP_API_KEY": "test-secret"}):
            response = self.client.get(
                "/v1/trace/executions/by-request",
                params={"request_id": "r" * 129},
                headers=self.headers,
            )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["error"]["code"], "INVALID_IDENTIFIER")

    def test_envelope_error_does_not_reflect_user_supplied_value(self) -> None:
        with patch.dict(os.environ, {"QHP_API_KEY": "test-secret"}):
            invalid = deepcopy(self.envelope)
            invalid["measurement"]["unit"] = "private-user-value"
            response = self.client.post("/v1/trace/execute", json=invalid, headers=self.headers)
        self.assertEqual(response.status_code, 422)
        self.assertNotIn("private-user-value", response.text)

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

    def test_execution_is_readable_after_database_reopen_and_post_is_idempotent(self) -> None:
        with patch.dict(os.environ, {"QHP_API_KEY": "test-secret"}):
            first = self.client.post("/v1/trace/execute", json=self.envelope, headers=self.headers)
            self.assertEqual(first.status_code, 201)
            body = first.json()
            execution_id = body["model_execution"]["execution_id"]

            status = self.client.get(f"/v1/trace/executions/{execution_id}", headers=self.headers)
            self.assertEqual(status.status_code, 200)
            state = status.json()
            self.assertEqual(state["status"], "COMPLETED")
            self.assertEqual(state["request_id"], "request-001")
            self.assertEqual(state["trace_id"], "trace-001")
            self.assertEqual(state["model_version"], "pvt-density-synthetic-v1")
            self.assertEqual(state["consumed_parameters"], {"fluid_type": "H2", "pressure_pa": 101325.0})
            self.assertEqual(state["consumed_input_sha256"], self.envelope["transmission"]["input_sha256"])
            self.assertEqual(state["result"], body["model_execution"]["result"])
            self.assertEqual(state["result_sha256"], sha256_hex(state["result"]))
            self.assertTrue(state["created_at"])
            self.assertTrue(state["completed_at"])

            by_request = self.client.get(
                "/v1/trace/executions/by-request",
                params={"request_id": "request-001"},
                headers=self.headers,
            )
            self.assertEqual(by_request.status_code, 200)
            self.assertEqual(by_request.json()["execution_id"], execution_id)

            self.client.close()
            self.client = TestClient(create_app(db_path=self.db_path))
            after_restart = self.client.get(f"/v1/trace/executions/{execution_id}", headers=self.headers)
            self.assertEqual(after_restart.status_code, 200)
            self.assertEqual(after_restart.json(), state)

            replay = self.client.post("/v1/trace/execute", json=self.envelope, headers=self.headers)
            self.assertEqual(replay.status_code, 200)
            self.assertEqual(replay.json(), body)
            self.assertEqual(replay.headers["X-Idempotent-Replay"], "true")

    def test_incomplete_execution_is_marked_interrupted_and_not_reexecuted(self) -> None:
        request_id = "ambiguous-request"
        execution_id = "qhp-exec-interrupted-fixture"
        fingerprint = sha256_hex(self.envelope)
        exact_input = self.envelope["transmission"]["exact_qhp_input"]
        self.client.app.state.execution_registry.reserve(
            execution_id=execution_id,
            request_id=request_id,
            request_sha256=fingerprint,
            request_envelope=self.envelope,
            trace_id=self.envelope["trace_id"],
            model_id="qhp.local.pvt-physics-engine",
            model_version="pvt-density-synthetic-v1",
            consumed_input=exact_input,
            consumed_input_sha256=sha256_hex(exact_input),
        )
        self.client.close()
        self.client = TestClient(create_app(db_path=self.db_path))
        headers = {"X-API-Key": "test-secret", "X-Idempotency-Key": request_id}

        with patch.dict(os.environ, {"QHP_API_KEY": "test-secret"}):
            status = self.client.get(
                "/v1/trace/executions/by-request", params={"request_id": request_id}, headers=headers
            )
            self.assertEqual(status.status_code, 200)
            self.assertEqual(status.json()["status"], "INTERRUPTED")
            self.assertIsNone(status.json()["result"])

            repeated = self.client.post("/v1/trace/execute", json=self.envelope, headers=headers)
            self.assertEqual(repeated.status_code, 409)
            self.assertEqual(repeated.json()["error"]["code"], "EXECUTION_AMBIGUOUS")
            self.assertEqual(repeated.json()["error"]["details"]["execution"]["execution_id"], execution_id)

    def test_corrupted_persisted_result_is_rejected_on_read(self) -> None:
        with patch.dict(os.environ, {"QHP_API_KEY": "test-secret"}):
            response = self.client.post("/v1/trace/execute", json=self.envelope, headers=self.headers)
            execution_id = response.json()["model_execution"]["execution_id"]
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    "UPDATE trace_executions SET result_json = ? WHERE execution_id = ?",
                    (json.dumps({"execution_id": execution_id, "tampered": True}), execution_id),
                )

            status = self.client.get(f"/v1/trace/executions/{execution_id}", headers=self.headers)
            self.assertEqual(status.status_code, 500)
            self.assertEqual(status.json()["error"]["code"], "EXECUTION_RECORD_CORRUPT")


if __name__ == "__main__":
    unittest.main()
