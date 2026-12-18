"""Local, verified backup and restore helpers for the QHP SQLite execution registry.

Backups are immutable SQLite snapshots plus a versioned JSON manifest. Restore
must only be performed while the API is stopped; see LAME_TRACE_EXECUTIONS.md.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sqlite3
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

MANIFEST_VERSION = 1
BACKUP_PREFIX = "qhp-executions-"


class BackupError(RuntimeError):
    """Base exception for backup/restore operations."""


class BackupValidationError(BackupError):
    """Raised when a backup is incomplete, inconsistent, or corrupt."""


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def _timestamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")


def _restrict_file(path: Path) -> None:
    if os.name == "posix":
        os.chmod(path, 0o600)


def _restrict_directory(path: Path) -> None:
    if os.name == "posix":
        os.chmod(path, 0o700)


def _fsync_directory(path: Path) -> None:
    if os.name != "posix":
        return
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _sqlite_metadata(path: Path) -> tuple[int, str]:
    try:
        connection = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=10)
        try:
            check = connection.execute("PRAGMA integrity_check").fetchone()
            version = int(connection.execute("PRAGMA user_version").fetchone()[0])
            table = connection.execute(
                "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'trace_executions' LIMIT 1"
            ).fetchone()
        finally:
            connection.close()
    except (sqlite3.Error, OSError, ValueError) as exc:
        raise BackupValidationError("SQLite backup cannot be opened or inspected") from exc
    integrity = str(check[0]) if check else ""
    if integrity != "ok":
        raise BackupValidationError("SQLite integrity_check failed")
    if version < 1 or table is None:
        raise BackupValidationError("File is not an initialized QHP execution registry")
    return version, integrity


def create_backup(database_path: str | os.PathLike[str], backup_directory: str | os.PathLike[str]) -> dict[str, Any]:
    """Create a transactionally consistent snapshot and return its manifest.

    sqlite3.Connection.backup() includes committed WAL content; the active DB
    is never copied as a raw file. The manifest is atomically published last.
    """
    source = Path(database_path).expanduser().resolve()
    if not source.is_file():
        raise BackupError("Execution registry database does not exist")
    # The registry contains operational trace data; restrict the live file before
    # snapshotting it, not only the generated backup artifacts.
    _restrict_file(source)
    destination = Path(backup_directory).expanduser().resolve()
    destination.mkdir(parents=True, exist_ok=True, mode=0o700)
    _restrict_directory(destination)

    stamp = _timestamp()
    backup_name = f"{BACKUP_PREFIX}{stamp}.sqlite3"
    backup_path = destination / backup_name
    manifest_path = destination / f"{backup_name}.manifest.json"
    if backup_path.exists() or manifest_path.exists():
        raise BackupError("A backup with this UTC timestamp already exists")

    fd, tmp_name = tempfile.mkstemp(prefix=".qhp-backup-", suffix=".sqlite3.tmp", dir=destination)
    os.close(fd)
    tmp_path = Path(tmp_name)
    try:
        source_conn = sqlite3.connect(source.as_uri() + "?mode=ro", uri=True, timeout=30)
        target_conn = sqlite3.connect(str(tmp_path), timeout=30)
        try:
            source_conn.backup(target_conn, pages=256, sleep=0.01)
            target_conn.commit()
        finally:
            target_conn.close()
            source_conn.close()
        _restrict_file(tmp_path)
        with tmp_path.open("rb") as snapshot:
            os.fsync(snapshot.fileno())
        schema_version, integrity = _sqlite_metadata(tmp_path)
        manifest: dict[str, Any] = {
            "manifest_version": MANIFEST_VERSION,
            "created_at_utc": _utc_now(),
            "database_file": backup_name,
            "schema_version": schema_version,
            "sha256": _sha256_file(tmp_path),
            "integrity_check": integrity,
        }
        os.replace(tmp_path, backup_path)
        _restrict_file(backup_path)
        manifest_tmp = destination / f".{backup_name}.manifest.tmp"
        with manifest_tmp.open("x", encoding="utf-8") as stream:
            json.dump(manifest, stream, sort_keys=True, separators=(",", ":"))
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        _restrict_file(manifest_tmp)
        os.replace(manifest_tmp, manifest_path)
        _restrict_file(manifest_path)
        _fsync_directory(destination)
        return manifest
    except Exception:
        tmp_path.unlink(missing_ok=True)
        # A snapshot without its manifest is incomplete and not considered a backup.
        if backup_path.exists() and not manifest_path.exists():
            backup_path.unlink(missing_ok=True)
        raise


def verify_backup(backup_path: str | os.PathLike[str]) -> dict[str, Any]:
    """Validate the adjacent manifest, digest, schema version and SQLite integrity."""
    path = Path(backup_path).expanduser().resolve()
    if not path.is_file() or path.is_symlink():
        raise BackupValidationError("Backup file is missing or is not a regular file")
    manifest_path = path.with_name(path.name + ".manifest.json")
    if not manifest_path.is_file() or manifest_path.is_symlink():
        raise BackupValidationError("Backup manifest is missing")
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise BackupValidationError("Backup manifest is unreadable") from exc
    required = {"manifest_version", "created_at_utc", "database_file", "schema_version", "sha256", "integrity_check"}
    if not isinstance(manifest, dict) or set(manifest) != required:
        raise BackupValidationError("Backup manifest is incomplete or has unsupported fields")
    if manifest["manifest_version"] != MANIFEST_VERSION:
        raise BackupValidationError("Unsupported backup manifest version")
    if manifest["database_file"] != path.name:
        raise BackupValidationError("Backup manifest does not identify this file")
    digest = manifest["sha256"]
    if not isinstance(digest, str) or len(digest) != 64 or _sha256_file(path) != digest:
        raise BackupValidationError("Backup SHA-256 does not match its manifest")
    version, integrity = _sqlite_metadata(path)
    if manifest["schema_version"] != version or manifest["integrity_check"] != integrity:
        raise BackupValidationError("Backup schema or integrity metadata does not match")
    return manifest


def restore_backup(
    backup_path: str | os.PathLike[str],
    database_path: str | os.PathLike[str],
) -> Path | None:
    """Verify first, then replace the local DB atomically with rollback protection.

    Returns the retained pre-restore database path, or None if no target existed.
    Refuses to replace a database with SQLite WAL/SHM sidecars, which typically
    indicates that the service is still running or has not been cleanly stopped.
    """
    source = Path(backup_path).expanduser().resolve()
    manifest = verify_backup(source)
    target = Path(database_path).expanduser().resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    if target == source or target == source.with_name(source.name + ".manifest.json"):
        raise BackupError("Backup and restore target must be different files")
    if Path(str(target) + "-wal").exists() or Path(str(target) + "-shm").exists():
        raise BackupError("Target has SQLite sidecars; stop the API and clear stale sidecars before restore")

    fd, staged_name = tempfile.mkstemp(prefix=f".{target.name}.restore-", suffix=".sqlite3", dir=target.parent)
    os.close(fd)
    staged = Path(staged_name)
    rollback: Path | None = None
    try:
        shutil.copyfile(source, staged)
        _restrict_file(staged)
        with staged.open("rb") as stream:
            os.fsync(stream.fileno())
        staged_manifest_version, _ = _sqlite_metadata(staged)
        if staged_manifest_version != manifest["schema_version"] or _sha256_file(staged) != manifest["sha256"]:
            raise BackupValidationError("Staged restore changed during verification")

        try:
            if target.exists():
                rollback = target.with_name(f"{target.name}.pre-restore-{_timestamp()}.sqlite3")
                os.replace(target, rollback)
                _restrict_file(rollback)
            os.replace(staged, target)
            _restrict_file(target)
            _fsync_directory(target.parent)
        except Exception:
            if rollback is not None and rollback.exists():
                os.replace(rollback, target)
                _restrict_file(target)
                rollback = None
            raise
        return rollback
    finally:
        staged.unlink(missing_ok=True)


def _main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Local QHP SQLite registry backup/restore")
    commands = parser.add_subparsers(dest="command", required=True)
    backup_cmd = commands.add_parser("backup", help="create a verified UTC snapshot")
    backup_cmd.add_argument("database")
    backup_cmd.add_argument("backup_directory")
    verify_cmd = commands.add_parser("verify", help="verify backup and manifest")
    verify_cmd.add_argument("backup_file")
    restore_cmd = commands.add_parser("restore", help="restore to a local database path")
    restore_cmd.add_argument("backup_file")
    restore_cmd.add_argument("database")
    restore_cmd.add_argument("--confirm-local-target", action="store_true", help="confirm target is a local, non-production database")
    args = parser.parse_args(argv)
    try:
        if args.command == "backup":
            result = create_backup(args.database, args.backup_directory)
        elif args.command == "verify":
            result = verify_backup(args.backup_file)
        else:
            if not args.confirm_local_target:
                parser.error("restore requires --confirm-local-target; production targets are not supported")
            rollback = restore_backup(args.backup_file, args.database)
            result = {"restored": True, "rollback_database": str(rollback) if rollback else None}
        print(json.dumps(result, sort_keys=True, indent=2))
        return 0
    except BackupError as exc:
        print(f"backup operation failed: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(_main())
