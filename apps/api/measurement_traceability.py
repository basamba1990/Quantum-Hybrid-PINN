"""Evidence-first measurement-to-model traceability primitives.

This module deliberately does not provide an industrial connector or a default
model runner. Production callers must inject both a durable append-only event
store and a model adapter that reports the digest of the exact bytes consumed.
"""
from __future__ import annotations

import hashlib
import json
import math
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable, Protocol


class TraceError(ValueError):
    code = "TRACE_INVALID"


class InvalidMeasurement(TraceError):
    code = "MEASUREMENT_INVALID"


class DuplicateMeasurement(TraceError):
    code = "MEASUREMENT_DUPLICATE"


class StaleMeasurement(TraceError):
    code = "MEASUREMENT_STALE"


class DelayedMeasurement(TraceError):
    code = "MEASUREMENT_DELAYED"


class MissingMeasurement(TraceError):
    code = "MEASUREMENT_MISSING"


class RunnerUnavailable(TraceError):
    code = "MODEL_RUNNER_UNAVAILABLE"


class ModelExecutionFailed(TraceError):
    code = "MODEL_EXECUTION_FAILED"


class ModelEvidenceMismatch(TraceError):
    code = "MODEL_EVIDENCE_MISMATCH"


@dataclass(frozen=True)
class ModelResult:
    output: dict[str, Any]
    model_version: str
    consumed_input_sha256: str


class ModelRunner(Protocol):
    model_version: str

    def run(self, canonical_input: bytes) -> ModelResult:
        """Run the model and report evidence for the exact bytes it consumed."""


class EventStore(Protocol):
    def append(self, trace_id: str, owner_id: str, event_type: str,
               payload: dict[str, Any], occurred_at: str) -> dict[str, Any]: ...

    def events(self, trace_id: str, owner_id: str) -> list[dict[str, Any]]: ...

    def find_measurement(self, source_id: str, measurement_id: str) -> str | None: ...


UNIT_NORMALIZERS: dict[tuple[str, str], tuple[str, Callable[[float], float], str]] = {
    ("pressure", "Pa"): ("Pa", lambda x: x, "identity"),
    ("pressure", "kPa"): ("Pa", lambda x: x * 1000.0, "kPa_to_Pa_v1"),
    ("pressure", "bar"): ("Pa", lambda x: x * 100000.0, "bar_to_Pa_v1"),
    ("temperature", "K"): ("K", lambda x: x, "identity"),
    ("temperature", "degC"): ("K", lambda x: x + 273.15, "degC_to_K_v1"),
    ("mass_flow", "kg/s"): ("kg/s", lambda x: x, "identity"),
    ("velocity", "m/s"): ("m/s", lambda x: x, "identity"),
}


def _canonical(value: Any) -> bytes:
    return json.dumps(_json_safe(value), sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def _json_safe(value: Any) -> Any:
    if isinstance(value, float) and not math.isfinite(value):
        return {"$non_finite_number": repr(value)}
    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    return value


def _parse_time(value: Any, field: str) -> datetime:
    if not isinstance(value, str) or not value:
        raise InvalidMeasurement(f"{field} must be an ISO-8601 timestamp.")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise InvalidMeasurement(f"{field} is not valid ISO-8601.") from exc
    if parsed.tzinfo is None:
        raise InvalidMeasurement(f"{field} must include a timezone.")
    return parsed.astimezone(timezone.utc)


class MeasurementTraceService:
    """Append-only trace orchestration; persistence and model execution are injected."""

    def __init__(self, store: EventStore, runner: ModelRunner | None,
                 clock: Callable[[], datetime] | None = None,
                 max_age_seconds: float = 300.0,
                 max_delivery_delay_seconds: float = 60.0):
        self.store = store
        self.runner = runner
        self.clock = clock or (lambda: datetime.now(timezone.utc))
        self.max_age_seconds = max_age_seconds
        self.max_delivery_delay_seconds = max_delivery_delay_seconds

    def _event(self, trace_id: str, owner_id: str, kind: str,
               payload: dict[str, Any]) -> dict[str, Any]:
        return self.store.append(trace_id, owner_id, kind, payload,
                                 self.clock().astimezone(timezone.utc).isoformat())

    def receive(self, measurement: dict[str, Any], owner_id: str) -> dict[str, Any]:
        trace_id = str(uuid.uuid4())
        received_at = self.clock().astimezone(timezone.utc)
        original = _json_safe(dict(measurement)) if isinstance(measurement, dict) else {"raw": _json_safe(measurement)}
        source_id = original.get("source_id")
        measurement_id = original.get("measurement_id")
        self._event(trace_id, owner_id, "measurement_received", {
            "measurement": original,
            "received_at": received_at.isoformat(),
            "synthetic": bool(original.get("synthetic", False)),
        })
        try:
            accepted = self._validate(original, received_at)
            existing = self.store.find_measurement(source_id, measurement_id)
            if existing:
                self._event(trace_id, owner_id, "measurement_rejected", {
                    "reason_code": DuplicateMeasurement.code,
                    "reason": "This source/measurement_id has already been received.",
                    "duplicate_of_trace_id": existing,
                })
                raise DuplicateMeasurement("Duplicate source_id and measurement_id.")
            self._event(trace_id, owner_id, "quality_checks_passed", accepted)
            return {"trace_id": trace_id, "status": "ACCEPTED", **accepted}
        except TraceError as exc:
            if not any(e["event_type"] == "measurement_rejected" for e in self.store.events(trace_id, owner_id)):
                self._event(trace_id, owner_id, "measurement_rejected", {
                    "reason_code": exc.code, "reason": str(exc),
                })
            raise

    def _validate(self, value: dict[str, Any], received_at: datetime) -> dict[str, Any]:
        required = ("source_id", "measurement_id", "quantity", "value", "unit", "observed_at")
        missing = [key for key in required if key not in value or value[key] in (None, "")]
        if missing:
            raise InvalidMeasurement("Missing required fields: " + ", ".join(missing))
        if not all(isinstance(value[key], str) and value[key].strip() for key in ("source_id", "measurement_id", "quantity", "unit")):
            raise InvalidMeasurement("Identifiers, quantity and unit must be non-empty strings.")
        if isinstance(value["value"], bool) or not isinstance(value["value"], (int, float)) or not math.isfinite(float(value["value"])):
            raise InvalidMeasurement("value must be a finite number.")
        if "source_metadata" in value and not isinstance(value["source_metadata"], dict):
            raise InvalidMeasurement("source_metadata must be a JSON object.")
        observed_at = _parse_time(value["observed_at"], "observed_at")
        if observed_at > received_at:
            raise InvalidMeasurement("observed_at cannot be in the future.")
        age_seconds = (received_at - observed_at).total_seconds()
        if age_seconds > self.max_age_seconds:
            raise StaleMeasurement(f"Measurement age {age_seconds:.3f}s exceeds {self.max_age_seconds:.3f}s.")
        if age_seconds > self.max_delivery_delay_seconds:
            raise DelayedMeasurement(f"Delivery delay {age_seconds:.3f}s exceeds {self.max_delivery_delay_seconds:.3f}s.")
        normalizer = UNIT_NORMALIZERS.get((value["quantity"], value["unit"]))
        if normalizer is None:
            raise InvalidMeasurement(f"Unsupported unit {value['unit']!r} for quantity {value['quantity']!r}.")
        normalized_unit, transform, transform_id = normalizer
        normalized_value = transform(float(value["value"]))
        if not math.isfinite(normalized_value):
            raise InvalidMeasurement("Normalized value is not finite.")
        return {
            "measurement_id": value["measurement_id"],
            "source_id": value["source_id"],
            "quantity": value["quantity"],
            "original_value": value["value"],
            "original_unit": value["unit"],
            "observed_at": observed_at.isoformat(),
            "received_at": received_at.isoformat(),
            "source_metadata": value.get("source_metadata", {}),
            "synthetic": bool(value.get("synthetic", False)),
            "quality": {"status": "PASS", "checks": ["required_fields", "finite_value", "timezone", "freshness", "unit_contract"]},
            "transformation": {"id": transform_id, "normalized_value": normalized_value,
                               "normalized_unit": normalized_unit},
        }

    def execute(self, trace_id: str, owner_id: str, expected_model_version: str,
                configuration: dict[str, Any] | None = None) -> dict[str, Any]:
        events = self.store.events(trace_id, owner_id)
        if not events:
            # Do not append to a trace when this owner cannot see it. In
            # particular, that would disclose or mutate another owner's trace.
            raise MissingMeasurement("No measurement trace exists for this owner.")
        accepted = next((e["payload"] for e in reversed(events)
                         if e["event_type"] == "quality_checks_passed"), None)
        if accepted is None:
            self._event(trace_id, owner_id, "execution_blocked", {
                "reason_code": MissingMeasurement.code,
                "reason": "No accepted measurement is linked to this trace.",
            })
            raise MissingMeasurement("No accepted measurement is linked to this trace.")
        if not self.runner:
            self._event(trace_id, owner_id, "execution_blocked", {
                "reason_code": RunnerUnavailable.code,
                "reason": "No production model adapter is registered.",
            })
            raise RunnerUnavailable("No production model adapter is registered.")
        actual_version = getattr(self.runner, "model_version", None)
        if actual_version != expected_model_version:
            self._event(trace_id, owner_id, "execution_blocked", {
                "reason_code": ModelEvidenceMismatch.code,
                "expected_model_version": expected_model_version,
                "actual_model_version": actual_version,
            })
            raise ModelEvidenceMismatch("Registered model version does not match requested version.")
        run_id = str(uuid.uuid4())
        model_input = {
            "trace_id": trace_id,
            "measurement_id": accepted["measurement_id"],
            "source_id": accepted["source_id"],
            "quantity": accepted["quantity"],
            "value": accepted["transformation"]["normalized_value"],
            "unit": accepted["transformation"]["normalized_unit"],
            "model_version": actual_version,
            "configuration": configuration or {},
        }
        input_bytes = _canonical(model_input)
        input_digest = hashlib.sha256(input_bytes).hexdigest()
        self._event(trace_id, owner_id, "model_input_transmitted", {
            "run_id": run_id, "model_version": actual_version,
            "input": model_input, "input_sha256": input_digest,
        })
        try:
            result = self.runner.run(input_bytes)
        except Exception as exc:
            self._event(trace_id, owner_id, "model_execution_failed", {
                "run_id": run_id, "model_version": actual_version,
                "input_sha256": input_digest, "error_type": type(exc).__name__,
                "error": str(exc),
            })
            raise ModelExecutionFailed("Model adapter execution failed.") from exc
        if result.model_version != actual_version or result.consumed_input_sha256 != input_digest:
            self._event(trace_id, owner_id, "model_evidence_mismatch", {
                "run_id": run_id, "expected_model_version": actual_version,
                "reported_model_version": result.model_version,
                "transmitted_input_sha256": input_digest,
                "consumed_input_sha256": result.consumed_input_sha256,
            })
            raise ModelEvidenceMismatch("Model version or consumed input digest does not match the transmitted input.")
        self._event(trace_id, owner_id, "model_input_consumed", {
            "run_id": run_id, "model_version": result.model_version,
            "consumed_input_sha256": result.consumed_input_sha256,
        })
        output = dict(result.output)
        output_digest = hashlib.sha256(_canonical(output)).hexdigest()
        self._event(trace_id, owner_id, "model_output_recorded", {
            "run_id": run_id, "model_version": result.model_version,
            "input_sha256": input_digest, "output": output,
            "output_sha256": output_digest,
        })
        return self.operator_record(trace_id, owner_id)

    def operator_record(self, trace_id: str, owner_id: str) -> dict[str, Any]:
        events = self.store.events(trace_id, owner_id)
        chain_valid = verify_event_chain(events)
        by_type: dict[str, list[dict[str, Any]]] = {}
        for event in events:
            by_type.setdefault(event["event_type"], []).append(event["payload"])
        received = by_type.get("measurement_received", [{}])[0]
        accepted = by_type.get("quality_checks_passed", [{}])[0]
        transmitted = by_type.get("model_input_transmitted", [{}])
        consumed = by_type.get("model_input_consumed", [{}])
        outputs = by_type.get("model_output_recorded", [{}])
        status = "INCONCLUSIVE"
        if by_type.get("measurement_rejected"):
            status = "REJECTED"
        elif any(by_type.get(kind) for kind in ("execution_blocked", "model_execution_failed", "model_evidence_mismatch")):
            status = "INCONCLUSIVE"
        elif accepted and transmitted and consumed and outputs and chain_valid:
            t, c, o = transmitted[-1], consumed[-1], outputs[-1]
            output_digest = hashlib.sha256(_canonical(o.get("output"))).hexdigest()
            same_run = t.get("run_id") == c.get("run_id") == o.get("run_id")
            same_version = t.get("model_version") == c.get("model_version") == o.get("model_version")
            if (same_run and same_version
                    and t.get("input_sha256") == c.get("consumed_input_sha256") == o.get("input_sha256")
                    and output_digest == o.get("output_sha256")):
                status = "VERIFIED_SOFTWARE_TRACE"
        return {
            "trace_id": trace_id,
            "status": status,
            "classification": "PARTIALLY_IMPLEMENTED" if status == "VERIFIED_SOFTWARE_TRACE" else "INCONCLUSIVE",
            "event_chain_valid": chain_valid,
            "synthetic": bool(received.get("synthetic", False)),
            "measurement": accepted or received.get("measurement"),
            "model_version": consumed[-1].get("model_version") if consumed else None,
            "run_id": outputs[-1].get("run_id") if outputs else None,
            "model_configuration": transmitted[-1].get("input", {}).get("configuration") if transmitted else None,
            "input_sha256": transmitted[-1].get("input_sha256") if transmitted else None,
            "consumed_input_sha256": consumed[-1].get("consumed_input_sha256") if consumed else None,
            "output": outputs[-1].get("output") if outputs else None,
            "output_sha256": outputs[-1].get("output_sha256") if outputs else None,
            "evidence_events": events,
            "missing_evidence": [] if status == "VERIFIED_SOFTWARE_TRACE" else self._missing_evidence(by_type, chain_valid),
        }

    @staticmethod
    def _missing_evidence(by_type: dict[str, list[dict[str, Any]]], chain_valid: bool = True) -> list[str]:
        expected = ("measurement_received", "quality_checks_passed", "model_input_transmitted",
                    "model_input_consumed", "model_output_recorded")
        missing = [kind for kind in expected if not by_type.get(kind)]
        if not chain_valid:
            missing.append("event_chain_integrity")
        return missing


class InMemoryAppendOnlyEventStore:
    """Test-only store. Never configure this as a production persistence layer."""

    def __init__(self):
        self._events: dict[str, list[dict[str, Any]]] = {}
        self._owners: dict[str, str] = {}

    def append(self, trace_id: str, owner_id: str, event_type: str,
               payload: dict[str, Any], occurred_at: str) -> dict[str, Any]:
        if trace_id in self._owners and self._owners[trace_id] != owner_id:
            raise PermissionError("Trace owner mismatch.")
        self._owners[trace_id] = owner_id
        previous = self._events.setdefault(trace_id, [])
        sequence = len(previous)
        body = {"trace_id": trace_id, "owner_id": owner_id, "sequence": sequence,
                "event_type": event_type, "payload": payload,
                "occurred_at": occurred_at,
                "previous_event_hash": previous[-1]["event_hash"] if previous else None}
        event_hash = hashlib.sha256(_canonical(body)).hexdigest()
        event = {**body, "event_hash": event_hash}
        previous.append(event)
        return event

    def events(self, trace_id: str, owner_id: str) -> list[dict[str, Any]]:
        if self._owners.get(trace_id) != owner_id:
            return []
        return list(self._events.get(trace_id, []))

    def find_measurement(self, source_id: str, measurement_id: str) -> str | None:
        for trace_id, events in self._events.items():
            for event in events:
                if (event["event_type"] == "quality_checks_passed"
                        and event["payload"].get("source_id") == source_id
                        and event["payload"].get("measurement_id") == measurement_id):
                    return trace_id
        return None


def verify_event_chain(events: list[dict[str, Any]]) -> bool:
    previous_hash = None
    for index, event in enumerate(events):
        body = {key: event[key] for key in ("trace_id", "owner_id", "sequence", "event_type",
                "payload", "occurred_at", "previous_event_hash")}
        if event["sequence"] != index or event["previous_event_hash"] != previous_hash:
            return False
        if hashlib.sha256(_canonical(body)).hexdigest() != event.get("event_hash"):
            return False
        previous_hash = event["event_hash"]
    return True
