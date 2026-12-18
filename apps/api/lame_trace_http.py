"""HTTP boundary for the QHP side of lame-trace-envelope.v1.

Run with::

    QHP_API_KEY='<secret-from-environment>' uvicorn lame_trace_http:app

Execution receipts and idempotency keys are stored in a local SQLite database.
The endpoint is intentionally independent from ``main.py``.
"""
from __future__ import annotations

import asyncio
import copy
import hmac
import json
import os
import uuid
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from execution_registry import (
    ExecutionRecordIntegrityError,
    RequestAlreadyRegistered,
    SQLiteExecutionRegistry,
)
from lame_trace_contract import (
    CONTRACT_VERSION,
    SyntheticPVTTemperatureRunner,
    canonical_bytes,
    sha256_hex,
    validate_v1_envelope,
)

MAX_REQUEST_BYTES = 256 * 1024
MAX_JSON_DEPTH = 32
MAX_JSON_NODES = 10_000
MAX_JSON_STRING_LENGTH = 16_384
MAX_LOOKUP_ID_LENGTH = 128


def _error(status: int, code: str, message: str, **details: Any) -> JSONResponse:
    payload: dict[str, Any] = {"error": {"code": code, "message": message}}
    if details:
        payload["error"]["details"] = details
    return JSONResponse(status_code=status, content=payload)


def _api_key_is_valid(request: Request) -> bool:
    expected = os.getenv("QHP_API_KEY")
    supplied = request.headers.get("x-api-key")
    if supplied is None:
        authorization = request.headers.get("authorization", "")
        if authorization.lower().startswith("bearer "):
            supplied = authorization[7:].strip()
    if not expected or not supplied:
        return False
    return hmac.compare_digest(supplied.encode("utf-8"), expected.encode("utf-8"))


def _validate_json_bounds(value: Any) -> bool:
    """Bound parser output complexity independently of the raw-body limit."""
    stack: list[tuple[Any, int]] = [(value, 0)]
    nodes = 0
    while stack:
        item, depth = stack.pop()
        nodes += 1
        if nodes > MAX_JSON_NODES or depth > MAX_JSON_DEPTH:
            return False
        if isinstance(item, str):
            if len(item) > MAX_JSON_STRING_LENGTH:
                return False
        elif isinstance(item, dict):
            for key, child in item.items():
                if not isinstance(key, str) or len(key) > MAX_JSON_STRING_LENGTH:
                    return False
                stack.append((child, depth + 1))
        elif isinstance(item, list):
            stack.extend((child, depth + 1) for child in item)
    return True


def _valid_lookup_id(value: str) -> bool:
    return bool(value.strip()) and len(value) <= MAX_LOOKUP_ID_LENGTH


def _execution_envelope(envelope: dict[str, Any], execution_id: str, runner: Any) -> dict[str, Any]:
    tx = envelope["transmission"]
    exact_input = tx["exact_qhp_input"]
    input_bytes = canonical_bytes(exact_input)
    result = runner.run(input_bytes, execution_id)
    run = {
        "model_id": runner.runner_id,
        "model_version": result.model_version,
        "execution_id": result.execution_id,
        "consumed_input_sha256": result.consumed_input_sha256,
        "result": result.output,
        "result_sha256": sha256_hex(result.output),
    }
    completed = copy.deepcopy(envelope)
    completed["model_execution"] = run
    validate_v1_envelope(completed)
    return completed


def _public_execution(record: dict[str, Any]) -> dict[str, Any]:
    execution_id = record["execution_id"]
    return {
        "execution_id": execution_id,
        "request_id": record["request_id"],
        "trace_id": record["trace_id"],
        "status": record["status"],
        "model_id": record["model_id"],
        "model_version": record["model_version"],
        "consumed_input_sha256": record["consumed_input_sha256"],
        "consumed_parameters": record["consumed_parameters"],
        "result": record["result"],
        "result_sha256": record["result_sha256"],
        "created_at": record["created_at"],
        "updated_at": record["updated_at"],
        "completed_at": record["completed_at"],
        "status_url": f"/v1/trace/executions/{execution_id}",
    }


def _existing_request_response(record: dict[str, Any], fingerprint: str) -> JSONResponse:
    if not hmac.compare_digest(record["request_sha256"], fingerprint):
        return _error(409, "IDEMPOTENCY_CONFLICT", "The idempotency key was already used with different content.")
    state = _public_execution(record)
    if record["status"] == "COMPLETED":
        return JSONResponse(status_code=200, content=record["response"], headers={"X-Idempotent-Replay": "true"})
    if record["status"] == "RUNNING":
        return _error(409, "EXECUTION_IN_PROGRESS", "The matching execution is still running.", execution=state)
    if record["status"] == "INTERRUPTED":
        return _error(409, "EXECUTION_AMBIGUOUS", "The execution was interrupted; inspect its status before deciding whether to submit a new request.", execution=state)
    return _error(409, "EXECUTION_FAILED", "The matching execution failed and was not automatically retried.", execution=state)


def create_app(
    runner: Any | None = None,
    db_path: str | os.PathLike[str] | None = None,
) -> FastAPI:
    execution_runner = runner or SyntheticPVTTemperatureRunner()
    configured_path = db_path or os.getenv("QHP_EXECUTION_DB_PATH")
    if configured_path is None:
        configured_path = Path(__file__).resolve().parent / "data" / "qhp-executions.sqlite3"
    registry = SQLiteExecutionRegistry(configured_path)
    app = FastAPI(
        title="QHP LAME Trace HTTP API",
        version="1.0.0",
        description="Independent lightweight execution endpoint for lame-trace-envelope.v1.",
    )
    app.state.execution_registry = registry

    @app.get("/health")
    async def health() -> dict[str, Any]:
        return {"status": "ok", "service": "qhp", "contract_version": CONTRACT_VERSION}

    @app.post("/v1/trace/execute")
    async def execute_trace(request: Request) -> JSONResponse:
        if not _api_key_is_valid(request):
            return _error(401, "UNAUTHENTICATED", "A valid QHP API key is required.")

        content_length = request.headers.get("content-length")
        if content_length:
            try:
                if int(content_length) > MAX_REQUEST_BYTES:
                    return _error(413, "REQUEST_TOO_LARGE", "Request body exceeds the configured limit.")
            except ValueError:
                return _error(400, "INVALID_CONTENT_LENGTH", "Content-Length must be an integer.")
        raw_buffer = bytearray()
        async for chunk in request.stream():
            if len(raw_buffer) + len(chunk) > MAX_REQUEST_BYTES:
                return _error(413, "REQUEST_TOO_LARGE", "Request body exceeds the configured limit.")
            raw_buffer.extend(chunk)
        raw = bytes(raw_buffer)
        try:
            envelope = json.loads(
                raw.decode("utf-8"),
                parse_constant=lambda _value: (_ for _ in ()).throw(ValueError("invalid JSON number")),
            )
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError, RecursionError):
            return _error(400, "INVALID_JSON", "Request body must be valid UTF-8 JSON.")
        if not _validate_json_bounds(envelope):
            return _error(422, "INVALID_ENVELOPE", "The trace envelope exceeds an input complexity limit.")
        if not isinstance(envelope, dict):
            return _error(422, "INVALID_ENVELOPE", "The trace envelope must be a JSON object.")
        trace_id = envelope.get("trace_id")
        if not isinstance(trace_id, str) or not _valid_lookup_id(trace_id):
            return _error(422, "INVALID_ENVELOPE", "The trace envelope identifier is invalid or exceeds its size limit.")

        request_id = request.headers.get("x-idempotency-key") or envelope.get("trace_id")
        if not isinstance(request_id, str) or not request_id.strip() or len(request_id) > 128:
            return _error(422, "INVALID_IDEMPOTENCY_KEY", "X-Idempotency-Key or a valid trace_id is required.")
        try:
            fingerprint = sha256_hex(envelope)
        except (TypeError, ValueError):
            return _error(422, "INVALID_ENVELOPE", "The trace envelope is invalid.")

        try:
            previous = registry.get_by_request_id(request_id)
        except ExecutionRecordIntegrityError:
            return _error(500, "EXECUTION_RECORD_CORRUPT", "The stored execution failed integrity checks.")
        if previous is not None:
            return _existing_request_response(previous, fingerprint)

        try:
            validate_v1_envelope(envelope)
        except (KeyError, TypeError, ValueError, RecursionError):
            return _error(422, "INVALID_ENVELOPE", "The trace envelope is invalid.")

        execution_id = f"qhp-exec-{uuid.uuid4().hex}"
        exact_input = envelope["transmission"]["exact_qhp_input"]
        try:
            registry.reserve(
                execution_id=execution_id,
                request_id=request_id,
                request_sha256=fingerprint,
                request_envelope=envelope,
                trace_id=envelope["trace_id"],
                model_id=execution_runner.runner_id,
                model_version=getattr(execution_runner, "model_version", None),
                consumed_input=exact_input,
                consumed_input_sha256=sha256_hex(exact_input),
            )
        except RequestAlreadyRegistered:
            # A simultaneous request may have won the unique-key reservation.
            try:
                previous = registry.get_by_request_id(request_id)
            except ExecutionRecordIntegrityError:
                return _error(500, "EXECUTION_RECORD_CORRUPT", "The stored execution failed integrity checks.")
            if previous is not None:
                return _existing_request_response(previous, fingerprint)
            return _error(503, "EXECUTION_STATE_UNAVAILABLE", "The execution reservation could not be read back.")
        except Exception:
            return _error(503, "EXECUTION_STATE_UNAVAILABLE", "The execution could not be durably reserved.")

        try:
            response = await asyncio.to_thread(_execution_envelope, envelope, execution_id, execution_runner)
        except (KeyError, TypeError, ValueError, RecursionError):
            registry.fail(execution_id)
            return _error(422, "EXECUTION_REJECTED", "The QHP execution input was rejected.")
        except Exception:
            registry.fail(execution_id)
            return _error(503, "EXECUTION_FAILED", "The QHP model execution failed.")

        try:
            registry.complete(execution_id, response)
        except Exception:
            # The model may have returned successfully, but without a committed
            # result the caller must resolve this execution via the status route.
            return _error(
                503,
                "EXECUTION_STATE_UNAVAILABLE",
                "The model result could not be durably confirmed; inspect execution status before retrying.",
                execution_id=execution_id,
                status_url=f"/v1/trace/executions/{execution_id}",
            )
        return JSONResponse(status_code=201, content=response)

    @app.get("/v1/trace/executions/by-request")
    async def execution_by_request(request: Request, request_id: str) -> JSONResponse:
        if not _api_key_is_valid(request):
            return _error(401, "UNAUTHENTICATED", "A valid QHP API key is required.")
        if not _valid_lookup_id(request_id):
            return _error(422, "INVALID_IDENTIFIER", "The request_id is invalid or exceeds its size limit.")
        try:
            record = registry.get_by_request_id(request_id)
        except ExecutionRecordIntegrityError:
            return _error(500, "EXECUTION_RECORD_CORRUPT", "The stored execution failed integrity checks.")
        if record is None:
            return _error(404, "EXECUTION_NOT_FOUND", "No execution is registered for this request_id.")
        return JSONResponse(status_code=200, content=_public_execution(record))

    @app.get("/v1/trace/traces/{trace_id}/execution")
    async def execution_by_trace(request: Request, trace_id: str) -> JSONResponse:
        if not _api_key_is_valid(request):
            return _error(401, "UNAUTHENTICATED", "A valid QHP API key is required.")
        if not _valid_lookup_id(trace_id):
            return _error(422, "INVALID_IDENTIFIER", "The trace_id is invalid or exceeds its size limit.")
        try:
            record = registry.get_by_trace_id(trace_id)
        except ExecutionRecordIntegrityError:
            return _error(500, "EXECUTION_RECORD_CORRUPT", "The stored execution failed integrity checks.")
        if record is None:
            return _error(404, "EXECUTION_NOT_FOUND", "No execution is registered for this trace_id.")
        return JSONResponse(status_code=200, content=_public_execution(record))

    @app.get("/v1/trace/executions/{execution_id}")
    async def execution_by_id(request: Request, execution_id: str) -> JSONResponse:
        if not _api_key_is_valid(request):
            return _error(401, "UNAUTHENTICATED", "A valid QHP API key is required.")
        if not _valid_lookup_id(execution_id):
            return _error(422, "INVALID_IDENTIFIER", "The execution_id is invalid or exceeds its size limit.")
        try:
            record = registry.get_by_execution_id(execution_id)
        except ExecutionRecordIntegrityError:
            return _error(500, "EXECUTION_RECORD_CORRUPT", "The stored execution failed integrity checks.")
        if record is None:
            return _error(404, "EXECUTION_NOT_FOUND", "No execution exists with this execution_id.")
        return JSONResponse(status_code=200, content=_public_execution(record))

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("lame_trace_http:app", host="0.0.0.0", port=int(os.getenv("PORT", "8001")))
