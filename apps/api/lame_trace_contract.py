"""QHP-side implementation of the local lame-trace-envelope.v1 contract.

The synthetic runner uses the existing PVTPhysicsEngine equation. Its result is
an illustrative deterministic software result, not experimental evidence.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from pvt_physics_engine import PVTPhysicsEngine

CONTRACT_VERSION = "lame-trace-envelope.v1"
CANONICALIZATION = "lame-json-utf8-sortkeys.v1"
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


def _number_text(value: int | float) -> str:
    if isinstance(value, int) and not isinstance(value, bool):
        if abs(value) > 9007199254740991:
            raise ValueError("integer is outside the interoperable JavaScript safe-integer range")
        return str(value)
    if not math.isfinite(value):
        return _canonical_text({"$non_finite_number": repr(value)})
    if value.is_integer() and abs(value) > 9007199254740991:
        raise ValueError("integer-valued number is outside the interoperable JavaScript safe-integer range")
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
        if any(not isinstance(k, str) or not k.isascii() for k in value):
            raise TypeError("Contract canonical JSON object keys must be ASCII strings")
        return "{" + ",".join(_canonical_text(k) + ":" + _canonical_text(value[k]) for k in sorted(value)) + "}"
    raise TypeError(f"Unsupported canonical JSON value: {type(value).__name__}")


def canonical_bytes(value: Any) -> bytes:
    return _canonical_text(value).encode("utf-8")


def sha256_hex(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def validate_v1_envelope(envelope: Any) -> None:
    """Check the v1 envelope essentials and recompute all named object hashes."""
    if not isinstance(envelope, dict):
        raise ValueError("envelope must be an object")
    required = {"contract_version", "canonicalization", "trace_id", "provenance", "measurement",
                "validation", "transmission", "model_execution", "integrity"}
    if set(envelope) != required or envelope["contract_version"] != CONTRACT_VERSION:
        raise ValueError("invalid contract version or top-level fields")
    if envelope["canonicalization"] != CANONICALIZATION:
        raise ValueError("unsupported canonicalization")
    if not isinstance(envelope.get("trace_id"), str) or not envelope["trace_id"]:
        raise ValueError("trace_id is required")
    m = envelope["measurement"]
    if not isinstance(m, dict) or m.get("quantity") != "temperature" or m.get("unit") not in {"K", "degC"}:
        raise ValueError("invalid measurement quantity or unit")
    for field in ("measurement_id", "source_id", "observed_at", "received_at"):
        if not isinstance(m.get(field), str) or not m[field]:
            raise ValueError(f"measurement {field} is required")
    if not isinstance(m.get("value"), (int, float)) or isinstance(m.get("value"), bool) or not math.isfinite(float(m["value"])):
        raise ValueError("measurement value must be finite")
    if m.get("data_sha256") != sha256_hex({k: v for k, v in m.items() if k != "data_sha256"}):
        raise ValueError("measurement digest mismatch")
    tx = envelope["transmission"]
    if not isinstance(tx, dict) or tx.get("target") != "QHP" or tx.get("input_sha256") != sha256_hex(tx.get("exact_qhp_input")):
        raise ValueError("transmission digest mismatch")
    inp = tx["exact_qhp_input"]
    if not isinstance(inp, dict) or inp.get("trace_id") != envelope["trace_id"]:
        raise ValueError("transmitted trace_id mismatch")
    if inp.get("measurement_id") != m["measurement_id"] or inp.get("source_id") != m["source_id"]:
        raise ValueError("transmitted measurement identity mismatch")
    expected = float(m["value"]) + 273.15 if m["unit"] == "degC" else float(m["value"])
    if inp.get("unit") != "K" or inp.get("value") != expected:
        raise ValueError("transmitted temperature must be normalized to K")
    run = envelope["model_execution"]
    if not isinstance(run, dict) or run.get("consumed_input_sha256") != tx.get("input_sha256"):
        raise ValueError("consumed input digest mismatch")
    if not isinstance(run.get("result"), dict) or run.get("result_sha256") != sha256_hex(run["result"]):
        raise ValueError("result digest mismatch")
    if not isinstance(run.get("execution_id"), str) or run["result"].get("execution_id") != run["execution_id"]:
        raise ValueError("QHP result execution_id mismatch")
    for key in ("instrumentation", "calibration", "uncertainty"):
        a = envelope["provenance"].get(key)
        if not isinstance(a, dict) or a.get("status") not in {"available", "unavailable"} or not a.get("reason"):
            raise ValueError(f"invalid provenance availability: {key}")
    canonical_bytes(envelope)


@dataclass(frozen=True)
class QHPModelResult:
    output: dict[str, Any]
    model_version: str
    consumed_input_sha256: str
    execution_id: str


class SyntheticPVTTemperatureRunner:
    """Run the existing simplified PVT gas-density equation on synthetic input."""
    model_version = "pvt-density-synthetic-v1"
    runner_id = "qhp.local.pvt-physics-engine"

    def run(self, canonical_input: bytes, execution_id: str) -> QHPModelResult:
        if not isinstance(execution_id, str) or not execution_id.strip():
            raise ValueError("QHP execution_id must be supplied by the orchestrator")
        try:
            value = json.loads(canonical_input.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError("QHP input must be canonical UTF-8 JSON") from exc
        if not isinstance(value, dict) or value.get("quantity") != "temperature" or value.get("unit") != "K":
            raise ValueError("QHP requires a normalized temperature in K")
        if canonical_bytes(value) != canonical_input:
            raise ValueError("QHP input bytes do not match the v1 canonicalization")
        temp = value.get("value")
        config = value.get("parameters")
        if isinstance(temp, bool) or not isinstance(temp, (int, float)) or not math.isfinite(float(temp)) or temp <= 0:
            raise ValueError("QHP temperature must be finite and above absolute zero")
        if not isinstance(config, dict) or config.get("fluid_type") != "H2":
            raise ValueError("QHP runner requires the explicitly configured H2 example")
        pressure = config.get("pressure_pa")
        if isinstance(pressure, bool) or not isinstance(pressure, (int, float)) or not math.isfinite(float(pressure)) or pressure <= 0:
            raise ValueError("QHP pressure_pa must be positive and finite")
        engine = PVTPhysicsEngine(fluid_type="H2")
        z = engine.estimate_z_factor(float(pressure), float(temp))
        density = engine.calculate_density(float(pressure), float(temp))
        if not all(math.isfinite(x) for x in (z, density)):
            raise ValueError("PVT equation returned a non-finite result")
        output = {
            "execution_id": execution_id,
            "fluid_type": "H2",
            "pressure_pa": float(pressure),
            "temperature_k": float(temp),
            "compressibility_factor_z": float(z),
            "density_kg_m3": float(density),
            "equation": "rho = P / (Z * R * T); Z = 1 + 0.27 * (P/Pc) / (T/Tc)",
            "result_scope": "synthetic deterministic software calculation; not physical measurement or scientific validation"
        }
        digest = hashlib.sha256(canonical_input).hexdigest()
        return QHPModelResult(output, self.model_version, digest, execution_id)
