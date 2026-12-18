from __future__ import annotations

import json
import os
import shutil
import sqlite3
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from execution_backup import BackupValidationError, create_backup, restore_backup, verify_backup
from execution_registry import SQLiteExecutionRegistry
from lame_trace_contract import SyntheticPVTTemperatureRunner, sha256_hex
from lame_trace_http import _execution_envelope


class ExecutionBackupTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tempdir.name)
        self.db = self.root / "qhp-local.sqlite3"
        self.backups = self.root / "backups"
        self.registry = SQLiteExecutionRegistry(self.db)

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    @staticmethod
    def _envelope() -> dict:
        now = datetime(2026, 12, 18, 7, 0, tzinfo=timezone.utc).isoformat()
        measurement = {
            "measurement_id": "measurement-synth-001",
            "source_id": "sensor-synth-001",
            "quantity": "temperature",
            "value": 25.0,
            "unit": "degC",
            "observed_at": now,
            "received_at": now,
            "source_metadata": {"kind": "synthetic-test"},
        }
        measurement["data_sha256"] = sha256_hex(measurement)
        exact_input = {
            "trace_id": "trace-synth-001",
            "measurement_id": measurement["measurement_id"],
            "source_id": measurement["source_id"],
            "quantity": "temperature",
            "value": 298.15,
            "unit": "K",
            "parameters": {"fluid_type": "H2", "pressure_pa": 101325.0},
        }
        transmission = {"transmission_id": "tx-synth-001", "target": "QHP", "exact_qhp_input": exact_input}
        transmission["input_sha256"] = sha256_hex(exact_input)
        result = {"execution_id": "pending", "status": "PENDING"}
        return {
            "contract_version": "lame-trace-envelope.v1",
            "canonicalization": "lame-json-utf8-sortkeys.v1",
            "trace_id": "trace-synth-001",
            "provenance": {
                "kind": "synthetic",
                "reference": "temporary test fixture",
                "instrumentation": {"status": "unavailable", "reason": "synthetic test"},
                "calibration": {"status": "unavailable", "reason": "synthetic test"},
                "uncertainty": {"status": "unavailable", "reason": "synthetic test"},
            },
            "measurement": measurement,
            "validation": {"status": "PASS", "checks": ["synthetic-fixture"]},
            "transmission": transmission,
            "model_execution": {
                "model_id": "pending",
                "model_version": "pending",
                "execution_id": "pending",
                "consumed_input_sha256": transmission["input_sha256"],
                "result": result,
                "result_sha256": sha256_hex(result),
            },
            "integrity": {
                "hash_algorithm": "SHA-256",
                "hash_scope": "canonical UTF-8 JSON bytes of each named object before its digest field is added",
            },
        }

    def test_backup_restore_preserves_synthetic_execution_receipt_and_hashes(self) -> None:
        envelope = self._envelope()
        exact_input = envelope["transmission"]["exact_qhp_input"]
        request_id = "request-synth-001"
        execution_id = "qhp-exec-synth-001"
        fingerprint = sha256_hex(envelope)
        # Hold an old WAL read snapshot open so the completed registry writes
        # remain in WAL while sqlite3.Connection.backup() takes its snapshot.
        wal_reader = sqlite3.connect(self.db)
        wal_reader.execute("PRAGMA journal_mode = WAL")
        wal_reader.execute("BEGIN")
        wal_reader.execute("SELECT COUNT(*) FROM trace_executions").fetchone()
        try:
            self.registry.reserve(
                execution_id=execution_id,
                request_id=request_id,
                request_sha256=fingerprint,
                request_envelope=envelope,
                trace_id=envelope["trace_id"],
                model_id="qhp.local.pvt-physics-engine",
                model_version="pvt-density-synthetic-v1",
                consumed_input=exact_input,
                consumed_input_sha256=sha256_hex(exact_input),
            )
            receipt = _execution_envelope(envelope, execution_id, SyntheticPVTTemperatureRunner())
            self.registry.complete(execution_id, receipt)
            before = self.registry.get_by_execution_id(execution_id)
            self.assertEqual(before["status"], "COMPLETED")
            self.assertEqual(before["request_envelope"]["measurement"]["measurement_id"], "measurement-synth-001")
            manifest = create_backup(self.db, self.backups)
            wal_file = Path(str(self.db) + "-wal")
            self.assertTrue(wal_file.exists())
            self.assertGreater(wal_file.stat().st_size, 0)
        finally:
            wal_reader.rollback()
            wal_reader.close()
        backup_file = self.backups / manifest["database_file"]
        self.assertEqual(manifest["schema_version"], 1)
        self.assertEqual(manifest["integrity_check"], "ok")
        self.assertRegex(manifest["created_at_utc"], r"Z$")
        self.assertEqual(verify_backup(backup_file), manifest)

        # Replace the destination's local state, then restore from the verified snapshot.
        replacement = SQLiteExecutionRegistry(self.root / "replacement.sqlite3")
        replacement.reserve(
            execution_id="qhp-exec-local-only-replacement",
            request_id="replacement-request",
            request_sha256=fingerprint,
            request_envelope=envelope,
            trace_id=envelope["trace_id"],
            model_id="qhp.local.pvt-physics-engine",
            model_version="pvt-density-synthetic-v1",
            consumed_input=exact_input,
            consumed_input_sha256=sha256_hex(exact_input),
        )
        target = self.root / "restored.sqlite3"
        shutil.copyfile(self.db, target)
        rollback = restore_backup(backup_file, target)
        self.assertIsNotNone(rollback)
        with sqlite3.connect(target) as conn:
            self.assertEqual(conn.execute("PRAGMA integrity_check").fetchone()[0], "ok")
        restored = SQLiteExecutionRegistry(target)
        after = restored.get_by_execution_id(execution_id)
        self.assertEqual(after["status"], "COMPLETED")
        self.assertEqual(after["request_id"], request_id)
        self.assertEqual(after["trace_id"], "trace-synth-001")
        self.assertEqual(after["request_envelope"]["measurement"]["measurement_id"], "measurement-synth-001")
        self.assertEqual(after["response"], receipt)
        self.assertEqual(after["result_sha256"], sha256_hex(after["result"]))
        self.assertEqual(after["consumed_input_sha256"], sha256_hex(after["consumed_input"]))
        self.assertEqual(after["response"]["model_execution"]["result_sha256"], sha256_hex(after["result"]))
        self.assertEqual(rollback.read_bytes(), self.db.read_bytes())

    def test_rejects_missing_manifest_and_corrupted_backup(self) -> None:
        manifest = create_backup(self.db, self.backups)
        backup_file = self.backups / manifest["database_file"]
        incomplete = self.backups / "incomplete.sqlite3"
        shutil.copyfile(backup_file, incomplete)
        with self.assertRaises(BackupValidationError):
            verify_backup(incomplete)

        corrupted = self.backups / "corrupted.sqlite3"
        shutil.copyfile(backup_file, corrupted)
        with corrupted.open("r+b") as stream:
            stream.seek(128)
            stream.write(b"CORRUPTION")
        corrupted_manifest = dict(manifest, database_file=corrupted.name)
        (self.backups / f"{corrupted.name}.manifest.json").write_text(json.dumps(corrupted_manifest), encoding="utf-8")
        with self.assertRaises(BackupValidationError):
            verify_backup(corrupted)

    @unittest.skipUnless(os.name == "posix", "POSIX file mode checks only")
    def test_backup_directory_and_artifacts_are_private(self) -> None:
        manifest = create_backup(self.db, self.backups)
        backup_file = self.backups / manifest["database_file"]
        self.assertEqual(self.backups.stat().st_mode & 0o777, 0o700)
        self.assertEqual(backup_file.stat().st_mode & 0o777, 0o600)
        self.assertEqual(backup_file.with_name(backup_file.name + ".manifest.json").stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.db.stat().st_mode & 0o777, 0o600)


if __name__ == "__main__":
    unittest.main()
