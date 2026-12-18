"""Lightweight HTTP boundary for the QHP side of lame-trace-envelope.v1.

Run with::

    QHP_API_KEY='<secret-from-environment>' uvicorn lame_trace_http:app

This module is intentionally independent from ``main.py``.  The in-memory
idempotency store is bounded and is suitable only for a single-process
prototype; production deployments must provide a shared durable store.
"""
from __future__ import annotations

import asyncio
import copy
import hmac
import json
import os
import threading
import uuid
from collections import OrderedDict
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from lame_trace_contract import (
    CONTRACT_VERSION,
    SyntheticPVTTemperatureRunner,
    canonical_bytes,
    sha256_hex,
    validate_v1_envelope,
)

MAX_REQUEST_BYTES = 256 * 1024
MAX_IDEMPOTENCY_ENTRIES = 1024


class _IdempotencyStore:
    def __init__(self, max_entries: int = MAX_IDEMPOTENCY_ENTRIES) -> None:
        self._items: OrderedDict[str, tuple[str, dict[str, Any]]] = OrderedDict()
        self._lock = threading.Lock()
        self._max_entries = max_entries

    def get(self, key: str) -> tuple[str, dict[str, Any]] | None:
        with self._lock:
            item = self._items.get(key)
            if item is not None:
                self._items.move_to_end(key)
            return copy.deepcopy(item) if item else None

    def put(self, key: str, fingerprint: str, response: dict[str, Any]) -> None:
        with self._lock:
            self._items[key] = (fingerprint, copy.deepcopy(response))
            self._items.move_to_end(key)
            while len(self._items) > self._max_entries:
                self._items.popitem(last=False)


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


def create_app(runner: Any | None = None) -> FastAPI:
    execution_runner = runner or SyntheticPVTTemperatureRunner()
    store = _IdempotencyStore()
    app = FastAPI(
        title="QHP LAME Trace HTTP API",
        version="1.0.0",
        description="Independent lightweight execution endpoint for lame-trace-envelope.v1.",
    )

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
        raw = await request.body()
        if len(raw) > MAX_REQUEST_BYTES:
            return _error(413, "REQUEST_TOO_LARGE", "Request body exceeds the configured limit.")
        try:
            envelope = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return _error(400, "INVALID_JSON", "Request body must be valid UTF-8 JSON.")
        if not isinstance(envelope, dict):
            return _error(422, "INVALID_ENVELOPE", "The trace envelope must be a JSON object.")

        idempotency_key = request.headers.get("x-idempotency-key") or envelope.get("trace_id")
        if not isinstance(idempotency_key, str) or not idempotency_key.strip() or len(idempotency_key) > 128:
            return _error(422, "INVALID_IDEMPOTENCY_KEY", "X-Idempotency-Key or a valid trace_id is required.")
        try:
            fingerprint = sha256_hex(envelope)
        except (TypeError, ValueError) as exc:
            return _error(422, "INVALID_ENVELOPE", str(exc))
        previous = store.get(idempotency_key)
        if previous is not None:
            previous_fingerprint, previous_response = previous
            if not hmac.compare_digest(previous_fingerprint, fingerprint):
                return _error(409, "IDEMPOTENCY_CONFLICT", "The idempotency key was already used with different content.")
            return JSONResponse(status_code=200, content=previous_response, headers={"X-Idempotent-Replay": "true"})

        try:
            validate_v1_envelope(envelope)
        except (KeyError, TypeError, ValueError) as exc:
            return _error(422, "INVALID_ENVELOPE", str(exc))

        execution_id = f"qhp-exec-{uuid.uuid4().hex}"
        try:
            response = await asyncio.to_thread(_execution_envelope, envelope, execution_id, execution_runner)
        except (KeyError, TypeError, ValueError) as exc:
            return _error(422, "EXECUTION_REJECTED", str(exc))
        except Exception:
            return _error(503, "EXECUTION_FAILED", "The QHP model execution failed.")

        store.put(idempotency_key, fingerprint, response)
        return JSONResponse(status_code=201, content=response)

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("lame_trace_http:app", host="0.0.0.0", port=int(os.getenv("PORT", "8001")))
