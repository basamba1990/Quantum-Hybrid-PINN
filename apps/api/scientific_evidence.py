"""Minimal local QHP scientific-evidence package builder.

This module owns QHP execution evidence only. It deliberately does not implement
IMT measurement traceability, persistence, or remote publication.
"""
from __future__ import annotations

import hashlib
import json
import math
from decimal import Decimal
from typing import Any, Mapping

CONTRACT_VERSION = "qhp-scientific-evidence-package.v1"
CANONICALIZATION = "qhp-json-sortkeys.v1"
STATUSES = frozenset({"PASS", "FAIL", "INCONCLUSIVE"})
SOURCE_KINDS = frozenset({"synthetic", "historical", "experimental", "simulation"})


class EvidencePackageValidationError(ValueError):
    """Raised when a package is incomplete, tampered with, or internally inconsistent."""


def _number_text(value: int | float) -> str:
    if isinstance(value, bool):
        raise TypeError("boolean is not a number in canonical evidence JSON")
    if isinstance(value, int):
        return str(value)
    if not math.isfinite(value):
        raise ValueError("evidence package values must be finite")
    if value == 0:
        return "0"
    text = format(Decimal(repr(value)), "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def _canonical_text(value: Any) -> str:
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, (int, float)):
        return _number_text(value)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    if isinstance(value, (list, tuple)):
        return "[" + ",".join(_canonical_text(item) for item in value) + "]"
    if isinstance(value, dict):
        if any(not isinstance(key, str) for key in value):
            raise TypeError("evidence object keys must be strings")
        return "{" + ",".join(
            _canonical_text(key) + ":" + _canonical_text(value[key]) for key in sorted(value)
        ) + "}"
    raise TypeError(f"unsupported evidence value: {type(value).__name__}")


def canonical_bytes(value: Any) -> bytes:
    """Return deterministic UTF-8 bytes for qhp-json-sortkeys.v1."""
    return _canonical_text(value).encode("utf-8")


def sha256_hex(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def _status(value: str, field: str) -> str:
    if value not in STATUSES:
        raise EvidencePackageValidationError(f"{field} must be PASS, FAIL, or INCONCLUSIVE")
    return value


def _overall(statuses: Mapping[str, str]) -> str:
    if any(value == "FAIL" for value in statuses.values()):
        return "FAIL"
    if all(value == "PASS" for value in statuses.values()):
        return "PASS"
    return "INCONCLUSIVE"


def _temperature(value: float, unit: str) -> dict[str, Any]:
    if unit not in {"K", "degC"} or isinstance(value, bool) or not isinstance(value, (int, float)):
        raise EvidencePackageValidationError("temperature requires a finite numeric value and K or degC")
    if not math.isfinite(float(value)):
        raise EvidencePackageValidationError("temperature must be finite")
    kelvin = float(value) if unit == "K" else float(value) + 273.15
    if kelvin <= 0:
        raise EvidencePackageValidationError("temperature must be above absolute zero")
    return {"quantity": "temperature", "value": value, "unit": unit, "normalized_kelvin": kelvin}


def build_evidence_package(
    *,
    execution_id: str,
    input_payload: Mapping[str, Any],
    result_payload: Mapping[str, Any],
    temperature_value: float,
    temperature_unit: str,
    provenance: Mapping[str, Any],
    software_status: str = "PASS",
    metrological_status: str = "INCONCLUSIVE",
    scientific_status: str = "INCONCLUSIVE",
    checks: list[str] | tuple[str, ...] = (),
) -> dict[str, Any]:
    """Build a deterministic package; no measurement or LAME data is inferred."""
    if not isinstance(execution_id, str) or not execution_id.strip():
        raise EvidencePackageValidationError("execution_id is required")
    if not isinstance(input_payload, Mapping) or not isinstance(result_payload, Mapping):
        raise EvidencePackageValidationError("input_payload and result_payload must be objects")
    if not isinstance(provenance, Mapping):
        raise EvidencePackageValidationError("provenance must be an object")
    source_kind = provenance.get("source_kind")
    if source_kind not in SOURCE_KINDS or not isinstance(provenance.get("source_reference"), str) or not provenance["source_reference"].strip():
        raise EvidencePackageValidationError("provenance requires source_kind and source_reference")
    for name in ("instrumentation", "calibration", "uncertainty"):
        availability = provenance.get(name)
        if not isinstance(availability, Mapping) or availability.get("status") not in {"available", "unavailable"} or not str(availability.get("reason", "")).strip():
            raise EvidencePackageValidationError(f"provenance.{name} is incomplete")
    statuses = {
        "software": _status(software_status, "software"),
        "metrological": _status(metrological_status, "metrological"),
        "scientific": _status(scientific_status, "scientific"),
    }
    input_object = dict(input_payload)
    result_object = dict(result_payload)
    package = {
        "contract_version": CONTRACT_VERSION,
        "canonicalization": CANONICALIZATION,
        "execution": {
            "execution_id": execution_id,
            "input": input_object,
            "input_sha256": sha256_hex(input_object),
            "result": result_object,
            "result_sha256": sha256_hex(result_object),
        },
        "temperature": _temperature(temperature_value, temperature_unit),
        "provenance": dict(provenance),
        "validation": {
            **statuses,
            "overall": _overall(statuses),
            "checks": list(dict.fromkeys(checks)),
        },
        "limitations": [
            "SHA-256 detects content changes but is not an identity signature.",
            "QHP does not attest independent model execution or scientific validity.",
            "No LAME measurement is created by this builder.",
        ],
    }
    validate_evidence_package(package)
    return package


def validate_evidence_package(package: Any) -> None:
    """Validate package structure, temperature, statuses, and all deterministic hashes."""
    if not isinstance(package, dict) or package.get("contract_version") != CONTRACT_VERSION or package.get("canonicalization") != CANONICALIZATION:
        raise EvidencePackageValidationError("unsupported or incomplete evidence package")
    required = {"contract_version", "canonicalization", "execution", "temperature", "provenance", "validation", "limitations"}
    if set(package) != required:
        raise EvidencePackageValidationError("unexpected or missing package fields")
    execution = package["execution"]
    if not isinstance(execution, dict) or not isinstance(execution.get("execution_id"), str) or not execution["execution_id"]:
        raise EvidencePackageValidationError("execution identity is required")
    for field in ("input", "result"):
        if not isinstance(execution.get(field), dict):
            raise EvidencePackageValidationError(f"execution.{field} must be an object")
        if execution.get(field + "_sha256") != sha256_hex(execution[field]):
            raise EvidencePackageValidationError(f"execution.{field}_sha256 mismatch")
    temp = package["temperature"]
    if not isinstance(temp, dict) or temp.get("quantity") != "temperature":
        raise EvidencePackageValidationError("temperature contract mismatch")
    expected = _temperature(temp.get("value"), temp.get("unit"))
    if temp != expected:
        raise EvidencePackageValidationError("temperature normalization mismatch")
    provenance = package["provenance"]
    if not isinstance(provenance, dict) or provenance.get("source_kind") not in SOURCE_KINDS:
        raise EvidencePackageValidationError("provenance contract mismatch")
    validation = package["validation"]
    if not isinstance(validation, dict):
        raise EvidencePackageValidationError("validation must be an object")
    statuses = {key: _status(validation.get(key), key) for key in ("software", "metrological", "scientific")}
    if validation.get("overall") != _overall(statuses):
        raise EvidencePackageValidationError("overall status is not derived from component statuses")
    if not isinstance(validation.get("checks"), list) or len(validation["checks"]) != len(set(validation["checks"])):
        raise EvidencePackageValidationError("validation checks must be a unique list")
    if not isinstance(package["limitations"], list) or not all(isinstance(item, str) and item for item in package["limitations"]):
        raise EvidencePackageValidationError("limitations must be non-empty strings")
