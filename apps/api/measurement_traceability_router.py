"""Authenticated internal API for measurement-to-model trace records."""
from __future__ import annotations

import hashlib
import hmac
import os
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field

from measurement_traceability import (
    DelayedMeasurement,
    DuplicateMeasurement,
    InvalidMeasurement,
    MeasurementTraceService,
    MissingMeasurement,
    ModelEvidenceMismatch,
    ModelExecutionFailed,
    RunnerUnavailable,
    StaleMeasurement,
    _canonical,
)

router = APIRouter(prefix="/v2", tags=["measurement-traceability"])
_model_runner = None


def register_measurement_model_runner(runner: Any) -> None:
    """Register the real production adapter during application startup.

    No default/demo adapter exists. The runner must attest the version and hash
    of the exact canonical input bytes it passed to its model.
    """
    global _model_runner
    _model_runner = runner


def _require_internal_token(x_measurement_trace_token: str | None = Header(default=None)) -> None:
    expected = os.getenv("MEASUREMENT_TRACE_API_TOKEN", "").strip()
    if not expected:
        raise HTTPException(status_code=503, detail="Measurement trace API is disabled: token is not configured.")
    if not x_measurement_trace_token or not hmac.compare_digest(x_measurement_trace_token, expected):
        raise HTTPException(status_code=401, detail="Invalid measurement trace service token.")


class ReceiveRequest(BaseModel):
    owner_id: UUID
    measurement: dict[str, Any]


class ExecuteRequest(BaseModel):
    owner_id: UUID
    expected_model_version: str = Field(min_length=1, max_length=240)
    configuration: dict[str, Any] = Field(default_factory=dict)


class SupabaseAppendOnlyEventStore:
    """Postgres/Supabase adapter; the database enforces immutability and uniqueness."""

    def __init__(self, client: Any):
        self.client = client

    def events(self, trace_id: str, owner_id: str) -> list[dict[str, Any]]:
        response = (self.client.table("measurement_trace_events")
                    .select("trace_id,owner_id,sequence,event_type,payload,occurred_at,previous_event_hash,event_hash")
                    .eq("trace_id", trace_id).eq("owner_id", owner_id)
                    .order("sequence").execute())
        return [{
            "trace_id": row["trace_id"], "owner_id": row["owner_id"],
            "sequence": row["sequence"], "event_type": row["event_type"],
            "payload": row["payload"], "occurred_at": row["occurred_at"],
            "previous_event_hash": row.get("previous_event_hash"),
            "event_hash": row["event_hash"],
        } for row in (response.data or [])]

    def append(self, trace_id: str, owner_id: str, event_type: str,
               payload: dict[str, Any], occurred_at: str) -> dict[str, Any]:
        for attempt in range(5):
            existing = self.events(trace_id, owner_id)
            body = {
                "trace_id": trace_id, "owner_id": owner_id, "sequence": len(existing),
                "event_type": event_type, "payload": payload, "occurred_at": occurred_at,
                "previous_event_hash": existing[-1]["event_hash"] if existing else None,
            }
            event_hash = hashlib.sha256(_canonical(body)).hexdigest()
            row = {**body, "event_hash": event_hash}
            if event_type == "quality_checks_passed":
                row["source_id"] = payload["source_id"]
                row["measurement_id"] = payload["measurement_id"]
            try:
                response = self.client.table("measurement_trace_events").insert(row).execute()
            except Exception as exc:
                if str(getattr(exc, "code", "")) != "23505":
                    raise
                if event_type == "quality_checks_passed":
                    existing_trace = self.find_measurement(payload["source_id"], payload["measurement_id"])
                    if existing_trace and existing_trace != trace_id:
                        raise DuplicateMeasurement(
                            "Duplicate source_id and measurement_id (database uniqueness constraint)."
                        ) from exc
                # A concurrent append won this sequence; reload the chain and
                # recompute the next sequence, predecessor and digest.
                if attempt < 4:
                    continue
                raise RuntimeError("Concurrent event appends did not converge after five attempts.") from exc
            if not response.data:
                raise RuntimeError("Supabase did not confirm measurement trace event insertion.")
            return {key: row.get(key) for key in (
                "trace_id", "owner_id", "sequence", "event_type", "payload",
                "occurred_at", "previous_event_hash", "event_hash")}
        raise RuntimeError("Measurement trace event append retry limit reached.")

    def find_measurement(self, source_id: str, measurement_id: str) -> str | None:
        response = (self.client.table("measurement_trace_events")
                    .select("trace_id").eq("event_type", "quality_checks_passed")
                    .eq("source_id", source_id).eq("measurement_id", measurement_id)
                    .limit(1).execute())
        return response.data[0]["trace_id"] if response.data else None


def _build_service() -> MeasurementTraceService:
    url = os.getenv("SUPABASE_URL", "").strip()
    key = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()
    if not url or not key:
        raise HTTPException(status_code=503, detail="Durable measurement trace storage is not configured.")
    try:
        from supabase import create_client
        client = create_client(url, key)
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Durable measurement trace storage is unavailable.") from exc
    try:
        max_age = float(os.getenv("MEASUREMENT_MAX_AGE_SECONDS", "300"))
        max_delay = float(os.getenv("MEASUREMENT_MAX_DELIVERY_DELAY_SECONDS", "60"))
    except ValueError as exc:
        raise HTTPException(status_code=503, detail="Measurement age configuration is invalid.") from exc
    return MeasurementTraceService(SupabaseAppendOnlyEventStore(client), _model_runner,
                                   max_age_seconds=max_age,
                                   max_delivery_delay_seconds=max_delay)


def _http_error(exc: Exception) -> HTTPException:
    if isinstance(exc, (StaleMeasurement, DelayedMeasurement)):
        status = 422
    elif isinstance(exc, (InvalidMeasurement, DuplicateMeasurement)):
        status = 409 if isinstance(exc, DuplicateMeasurement) else 422
    elif isinstance(exc, MissingMeasurement):
        status = 404
    elif isinstance(exc, RunnerUnavailable):
        status = 503
    elif isinstance(exc, ModelEvidenceMismatch):
        status = 409
    elif isinstance(exc, ModelExecutionFailed):
        status = 502
    else:
        status = 500
    return HTTPException(status_code=status, detail={"code": getattr(exc, "code", "TRACE_ERROR"), "message": str(exc)})


@router.post("/measurements", status_code=201, dependencies=[Depends(_require_internal_token)])
def receive_measurement(body: ReceiveRequest) -> dict[str, Any]:
    try:
        return _build_service().receive(body.measurement, str(body.owner_id))
    except (InvalidMeasurement, DuplicateMeasurement, StaleMeasurement, DelayedMeasurement) as exc:
        raise _http_error(exc) from exc


@router.post("/measurement-traces/{trace_id}/execute", dependencies=[Depends(_require_internal_token)])
def execute_measurement_trace(trace_id: str, body: ExecuteRequest) -> dict[str, Any]:
    try:
        return _build_service().execute(trace_id, str(body.owner_id),
                                        body.expected_model_version, body.configuration)
    except (MissingMeasurement, RunnerUnavailable, ModelExecutionFailed, ModelEvidenceMismatch) as exc:
        raise _http_error(exc) from exc


@router.get("/measurement-traces/{trace_id}/operator", dependencies=[Depends(_require_internal_token)])
def get_operator_measurement_trace(trace_id: str, owner_id: UUID) -> dict[str, Any]:
    record = _build_service().operator_record(trace_id, str(owner_id))
    if not record["evidence_events"]:
        raise HTTPException(status_code=404, detail="Measurement trace not found for this operator.")
    return record
