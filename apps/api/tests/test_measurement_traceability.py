"""Synthetic-only contract tests for measurement traceability; no industrial data."""
import hashlib
import json
import os
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from uuid import UUID

from fastapi import HTTPException
from pydantic import ValidationError

from measurement_traceability import (
    DelayedMeasurement,
    DuplicateMeasurement,
    InMemoryAppendOnlyEventStore,
    InvalidMeasurement,
    MeasurementTraceService,
    MissingMeasurement,
    ModelEvidenceMismatch,
    ModelExecutionFailed,
    ModelResult,
    StaleMeasurement,
    _canonical,
    verify_event_chain,
)


class FixedClock:
    def __init__(self, dt=None):
        self.value = dt or datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc)

    def __call__(self):
        return self.value


class TestModelRunner:
    """Synthetic test double. Never represents an industrial model deployment."""
    model_version = "test-model-v1"

    def __init__(self, mutate=None, failure=None):
        self.mutate = mutate
        self.failure = failure
        self.seen_payload = None

    def run(self, canonical_input: bytes) -> ModelResult:
        self.seen_payload = bytes(canonical_input)
        if self.failure:
            raise self.failure
        decoded = json.loads(canonical_input)
        digest = hashlib.sha256(canonical_input).hexdigest()
        if self.mutate == "digest":
            digest = "0" * 64
        version = "wrong-model-v0" if self.mutate == "version" else self.model_version
        return ModelResult(
            output={"predicted_pressure_pa": decoded["value"] * 1.01,
                    "consumed_measurement_id": decoded["measurement_id"]},
            model_version=version,
            consumed_input_sha256=digest,
        )


class MeasurementTraceabilityTests(unittest.TestCase):
    def setUp(self):
        self.clock = FixedClock()
        self.store = InMemoryAppendOnlyEventStore()
        self.runner = TestModelRunner()
        self.service = MeasurementTraceService(self.store, self.runner, clock=self.clock)
        self.owner = "synthetic-test-owner"

    def measurement(self, **overrides):
        base = {
            "source_id": "synthetic-source-01",
            "measurement_id": "synthetic-reading-001",
            "quantity": "pressure",
            "value": 2.0,
            "unit": "bar",
            "observed_at": self.clock().isoformat(),
            "source_metadata": {"test_fixture": True, "fixture_id": "synthetic-pressure-v1"},
            "synthetic": True,
        }
        return {**base, **overrides}

    def ingest_and_execute(self, measurement=None):
        accepted = self.service.receive(measurement or self.measurement(), self.owner)
        return self.service.execute(accepted["trace_id"], self.owner, "test-model-v1",
                                    {"test_case": "synthetic-only"})

    def test_valid_measurement_reaches_exact_model_input(self):
        record = self.ingest_and_execute()
        self.assertEqual(record["status"], "VERIFIED_SOFTWARE_TRACE")
        self.assertEqual(record["measurement"]["original_value"], 2.0)
        self.assertEqual(record["measurement"]["original_unit"], "bar")
        self.assertEqual(record["measurement"]["transformation"]["normalized_value"], 200000.0)
        self.assertEqual(record["input_sha256"], record["consumed_input_sha256"])
        self.assertTrue(verify_event_chain(record["evidence_events"]))
        self.assertEqual(json.loads(self.runner.seen_payload)["measurement_id"], "synthetic-reading-001")

    def test_invalid_nonfinite_measurement_is_rejected(self):
        with self.assertRaises(InvalidMeasurement):
            self.service.receive(self.measurement(value=float("nan")), self.owner)

    def test_stale_measurement_is_rejected(self):
        observed = (self.clock() - timedelta(seconds=301)).isoformat()
        with self.assertRaises(StaleMeasurement):
            self.service.receive(self.measurement(observed_at=observed), self.owner)

    def test_delayed_measurement_is_rejected(self):
        observed = (self.clock() - timedelta(seconds=90)).isoformat()
        with self.assertRaises(DelayedMeasurement):
            self.service.receive(self.measurement(observed_at=observed), self.owner)

    def test_duplicate_measurement_is_rejected(self):
        self.service.receive(self.measurement(), self.owner)
        with self.assertRaises(DuplicateMeasurement):
            self.service.receive(self.measurement(), self.owner)

    def test_missing_measurement_fields_are_rejected(self):
        measurement = self.measurement()
        del measurement["measurement_id"]
        with self.assertRaises(InvalidMeasurement):
            self.service.receive(measurement, self.owner)

    def test_inconsistent_unit_is_rejected(self):
        with self.assertRaises(InvalidMeasurement):
            self.service.receive(self.measurement(unit="psi"), self.owner)

    def test_non_object_source_metadata_is_rejected(self):
        with self.assertRaises(InvalidMeasurement):
            self.service.receive(self.measurement(source_metadata="not-an-object"), self.owner)

    def test_missing_accepted_measurement_cannot_execute(self):
        with self.assertRaises(MissingMeasurement):
            self.service.execute("not-a-trace", self.owner, "test-model-v1")

    def test_interrupted_model_communication_is_inconclusive(self):
        accepted = self.service.receive(self.measurement(), self.owner)
        self.runner.failure = ConnectionError("synthetic transport interruption")
        with self.assertRaises(ModelExecutionFailed):
            self.service.execute(accepted["trace_id"], self.owner, "test-model-v1")
        record = self.service.operator_record(accepted["trace_id"], self.owner)
        self.assertEqual(record["status"], "INCONCLUSIVE")
        self.assertTrue(any(e["event_type"] == "model_execution_failed" for e in record["evidence_events"]))

    def test_model_execution_failure_is_recorded(self):
        accepted = self.service.receive(self.measurement(), self.owner)
        self.runner.failure = RuntimeError("synthetic model failure")
        with self.assertRaises(ModelExecutionFailed):
            self.service.execute(accepted["trace_id"], self.owner, "test-model-v1")
        record = self.service.operator_record(accepted["trace_id"], self.owner)
        self.assertEqual(record["status"], "INCONCLUSIVE")

    def test_incorrect_registered_model_version_is_blocked(self):
        accepted = self.service.receive(self.measurement(), self.owner)
        with self.assertRaises(ModelEvidenceMismatch):
            self.service.execute(accepted["trace_id"], self.owner, "unexpected-model-v9")
        record = self.service.operator_record(accepted["trace_id"], self.owner)
        self.assertEqual(record["status"], "INCONCLUSIVE")
        self.assertIsNone(record["run_id"])

    def test_runner_reported_wrong_model_version_is_rejected(self):
        accepted = self.service.receive(self.measurement(), self.owner)
        self.runner.mutate = "version"
        with self.assertRaises(ModelEvidenceMismatch):
            self.service.execute(accepted["trace_id"], self.owner, "test-model-v1")

    def test_transmitted_and_consumed_input_mismatch_is_rejected(self):
        accepted = self.service.receive(self.measurement(), self.owner)
        self.runner.mutate = "digest"
        with self.assertRaises(ModelEvidenceMismatch):
            self.service.execute(accepted["trace_id"], self.owner, "test-model-v1")
        record = self.service.operator_record(accepted["trace_id"], self.owner)
        self.assertEqual(record["status"], "INCONCLUSIVE")

    def test_operator_record_matches_linked_output_and_input(self):
        record = self.ingest_and_execute()
        output_event = next(e for e in record["evidence_events"] if e["event_type"] == "model_output_recorded")
        self.assertEqual(record["run_id"], output_event["payload"]["run_id"])
        self.assertEqual(record["output"], output_event["payload"]["output"])
        self.assertEqual(record["output_sha256"], output_event["payload"]["output_sha256"])
        self.assertEqual(record["input_sha256"], output_event["payload"]["input_sha256"])
        self.assertEqual(record["model_configuration"], {"test_case": "synthetic-only"})

    def test_api_is_blocked_without_durable_storage_configuration(self):
        import measurement_traceability_router as api
        with patch.dict(os.environ, {"SUPABASE_URL": "", "SUPABASE_SERVICE_ROLE_KEY": ""}):
            with self.assertRaises(HTTPException) as raised:
                api._build_service()
        self.assertEqual(raised.exception.status_code, 503)

    def test_api_owner_id_accepts_valid_uuid(self):
        import measurement_traceability_router as api
        owner_id = UUID("00000000-0000-4000-8000-000000000001")
        receive = api.ReceiveRequest(owner_id=str(owner_id), measurement=self.measurement())
        execute = api.ExecuteRequest(owner_id=owner_id, expected_model_version="test-model-v1")
        self.assertEqual(receive.owner_id, owner_id)
        self.assertEqual(execute.owner_id, owner_id)

    def test_api_owner_id_rejects_invalid_uuid(self):
        import measurement_traceability_router as api
        with self.assertRaises(ValidationError):
            api.ReceiveRequest(owner_id="not-a-uuid", measurement=self.measurement())
        with self.assertRaises(ValidationError):
            api.ExecuteRequest(owner_id="not-a-uuid", expected_model_version="test-model-v1")

    def test_cross_owner_read_and_execute_do_not_disclose_or_mutate_trace(self):
        import measurement_traceability_router as api
        owner_a = UUID("00000000-0000-4000-8000-000000000001")
        owner_b = UUID("00000000-0000-4000-8000-000000000002")
        accepted = self.service.receive(self.measurement(), str(owner_a))
        original_events = self.store.events(accepted["trace_id"], str(owner_a))

        with patch.object(api, "_build_service", return_value=self.service):
            with self.assertRaises(HTTPException) as read_error:
                api.get_operator_measurement_trace(accepted["trace_id"], owner_b)
            with self.assertRaises(HTTPException) as execute_error:
                api.execute_measurement_trace(
                    accepted["trace_id"],
                    api.ExecuteRequest(owner_id=owner_b, expected_model_version="test-model-v1"),
                )

        self.assertEqual(read_error.exception.status_code, 404)
        self.assertEqual(execute_error.exception.status_code, 404)
        self.assertEqual(self.store.events(accepted["trace_id"], str(owner_b)), [])
        self.assertEqual(self.store.events(accepted["trace_id"], str(owner_a)), original_events)

    def test_tampered_event_chain_is_inconclusive_for_operator(self):
        record = self.ingest_and_execute()
        trace_id = record["trace_id"]
        self.store._events[trace_id][0]["payload"]["measurement"]["value"] = 999
        tampered = self.service.operator_record(trace_id, self.owner)
        self.assertFalse(tampered["event_chain_valid"])
        self.assertEqual(tampered["status"], "INCONCLUSIVE")
        self.assertIn("event_chain_integrity", tampered["missing_evidence"])

    def test_different_run_ids_cannot_verify_even_with_rehashed_events(self):
        record = self.ingest_and_execute()
        events = self.store._events[record["trace_id"]]
        output_event = next(e for e in events if e["event_type"] == "model_output_recorded")
        output_event["payload"]["run_id"] = "synthetic-other-run"
        previous_hash = None
        for index, event in enumerate(events):
            event["sequence"] = index
            event["previous_event_hash"] = previous_hash
            body = {key: event[key] for key in (
                "trace_id", "owner_id", "sequence", "event_type", "payload",
                "occurred_at", "previous_event_hash")}
            event["event_hash"] = hashlib.sha256(_canonical(body)).hexdigest()
            previous_hash = event["event_hash"]
        tampered = self.service.operator_record(record["trace_id"], self.owner)
        self.assertTrue(tampered["event_chain_valid"])
        self.assertEqual(tampered["status"], "INCONCLUSIVE")


if __name__ == "__main__":
    unittest.main(verbosity=2)
