"""SQLite-backed durable registry for QHP trace executions.

A registry instance represents one API process. On open, work left in RUNNING
is conservatively marked INTERRUPTED; it is never silently re-executed.
"""
from __future__ import annotations

import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from lame_trace_contract import sha256_hex, validate_v1_envelope


SCHEMA_VERSION = 1
MIGRATIONS_DIR = Path(__file__).resolve().parent / "migrations"


class ExecutionRecordIntegrityError(Exception):
    """Raised when a stored execution no longer matches its recorded digests."""


class RequestAlreadyRegistered(Exception):
    """Raised when another request claimed the idempotency key concurrently."""


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _json_dump(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True, allow_nan=False)


class SQLiteExecutionRegistry:
    """A small single-process SQLite execution ledger with persistent idempotency."""

    def __init__(self, database_path: str | os.PathLike[str]) -> None:
        if str(database_path) == ":memory:":
            raise ValueError("The execution registry requires a file-backed SQLite database")
        self.database_path = str(Path(database_path).expanduser().resolve())
        Path(self.database_path).parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.database_path, timeout=30)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA busy_timeout = 30000")
        conn.execute("PRAGMA synchronous = FULL")
        if os.name == "posix":
            # The registry contains requests, measurements and results. Keep
            # both the database and SQLite's transient WAL files owner-only.
            for path in (self.database_path, self.database_path + "-wal", self.database_path + "-shm"):
                if os.path.exists(path):
                    os.chmod(path, 0o600)
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            if os.name == "posix":
                for path in (self.database_path, self.database_path + "-wal", self.database_path + "-shm"):
                    if os.path.exists(path):
                        os.chmod(path, 0o600)
            conn.close()

    def _initialize(self) -> None:
        with self._connection() as conn:
            conn.execute("PRAGMA journal_mode = WAL")
            version = int(conn.execute("PRAGMA user_version").fetchone()[0])
            if version > SCHEMA_VERSION:
                raise RuntimeError(f"SQLite execution registry schema {version} is newer than supported {SCHEMA_VERSION}")
            if version == 0:
                migration = MIGRATIONS_DIR / "001_execution_registry.sql"
                conn.executescript(migration.read_text(encoding="utf-8"))
                version = int(conn.execute("PRAGMA user_version").fetchone()[0])
            if version != SCHEMA_VERSION:
                raise RuntimeError(f"No migration available for SQLite execution registry schema {version}")
            # A RUNNING record at process initialization cannot safely be assumed
            # complete. In particular, the model may have finished before the
            # process died but before its result was committed to SQLite.
            now = utc_now()
            conn.execute(
                "UPDATE trace_executions SET status = 'INTERRUPTED', updated_at = ? "
                "WHERE status = 'RUNNING'",
                (now,),
            )

    def get_by_request_id(self, request_id: str) -> dict[str, Any] | None:
        with self._connection() as conn:
            row = conn.execute("SELECT * FROM trace_executions WHERE request_id = ?", (request_id,)).fetchone()
        return self._decode_and_verify(row) if row is not None else None

    def get_by_execution_id(self, execution_id: str) -> dict[str, Any] | None:
        with self._connection() as conn:
            row = conn.execute("SELECT * FROM trace_executions WHERE execution_id = ?", (execution_id,)).fetchone()
        return self._decode_and_verify(row) if row is not None else None

    def get_by_trace_id(self, trace_id: str) -> dict[str, Any] | None:
        with self._connection() as conn:
            row = conn.execute(
                "SELECT * FROM trace_executions WHERE trace_id = ? ORDER BY created_at DESC LIMIT 1",
                (trace_id,),
            ).fetchone()
        return self._decode_and_verify(row) if row is not None else None

    def reserve(
        self,
        *,
        execution_id: str,
        request_id: str,
        request_sha256: str,
        request_envelope: dict[str, Any],
        trace_id: str,
        model_id: str,
        model_version: str | None,
        consumed_input: dict[str, Any],
        consumed_input_sha256: str,
    ) -> None:
        now = utc_now()
        try:
            with self._connection() as conn:
                conn.execute(
                    """INSERT INTO trace_executions (
                        execution_id, request_id, request_sha256, request_json, trace_id,
                        model_id, model_version, consumed_input_json, consumed_parameters_json,
                        consumed_input_sha256, status, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'RUNNING', ?, ?)""",
                    (
                        execution_id,
                        request_id,
                        request_sha256,
                        _json_dump(request_envelope),
                        trace_id,
                        model_id,
                        model_version,
                        _json_dump(consumed_input),
                        _json_dump(consumed_input.get("parameters")),
                        consumed_input_sha256,
                        now,
                        now,
                    ),
                )
        except sqlite3.IntegrityError as exc:
            raise RequestAlreadyRegistered(request_id) from exc

    def complete(self, execution_id: str, response: dict[str, Any]) -> None:
        run = response["model_execution"]
        with self._connection() as conn:
            cursor = conn.execute(
                """UPDATE trace_executions SET
                    model_version = ?, consumed_input_sha256 = ?, result_json = ?,
                    result_sha256 = ?, response_json = ?, status = 'COMPLETED',
                    updated_at = ?, completed_at = ?
                WHERE execution_id = ? AND status = 'RUNNING'""",
                (
                    run["model_version"],
                    run["consumed_input_sha256"],
                    _json_dump(run["result"]),
                    run["result_sha256"],
                    _json_dump(response),
                    utc_now(),
                    utc_now(),
                    execution_id,
                ),
            )
            if cursor.rowcount != 1:
                raise RuntimeError("Execution record is no longer RUNNING; result was not committed")

    def fail(self, execution_id: str) -> None:
        now = utc_now()
        with self._connection() as conn:
            conn.execute(
                "UPDATE trace_executions SET status = 'FAILED', updated_at = ? "
                "WHERE execution_id = ? AND status = 'RUNNING'",
                (now, execution_id),
            )

    @staticmethod
    def _decode_and_verify(row: sqlite3.Row) -> dict[str, Any]:
        try:
            record = dict(row)
            request_envelope = json.loads(record["request_json"])
            consumed_input = json.loads(record["consumed_input_json"])
            parameters = json.loads(record["consumed_parameters_json"])
            if sha256_hex(request_envelope) != record["request_sha256"]:
                raise ExecutionRecordIntegrityError("stored request digest mismatch")
            validate_v1_envelope(request_envelope)
            if sha256_hex(consumed_input) != record["consumed_input_sha256"]:
                raise ExecutionRecordIntegrityError("stored consumed-input digest mismatch")
            if consumed_input.get("parameters") != parameters:
                raise ExecutionRecordIntegrityError("stored consumed parameters mismatch")
            if record["status"] not in {"RUNNING", "COMPLETED", "FAILED", "INTERRUPTED"}:
                raise ExecutionRecordIntegrityError("stored execution status is invalid")

            response = json.loads(record["response_json"]) if record["response_json"] is not None else None
            result = json.loads(record["result_json"]) if record["result_json"] is not None else None
            if record["status"] == "COMPLETED":
                if response is None or result is None or record["result_sha256"] != sha256_hex(result):
                    raise ExecutionRecordIntegrityError("stored result digest or response is missing")
                validate_v1_envelope(response)
                run = response["model_execution"]
                if (
                    response["trace_id"] != record["trace_id"]
                    or response["transmission"]["exact_qhp_input"] != consumed_input
                    or run["execution_id"] != record["execution_id"]
                    or run["model_id"] != record["model_id"]
                    or run["model_version"] != record["model_version"]
                    or run["consumed_input_sha256"] != record["consumed_input_sha256"]
                    or run["result"] != result
                    or run["result_sha256"] != record["result_sha256"]
                ):
                    raise ExecutionRecordIntegrityError("stored execution and response do not agree")
            record["request_envelope"] = request_envelope
            record["consumed_input"] = consumed_input
            record["consumed_parameters"] = parameters
            record["response"] = response
            record["result"] = result
            return record
        except ExecutionRecordIntegrityError:
            raise
        except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
            raise ExecutionRecordIntegrityError("stored execution record is malformed") from exc
