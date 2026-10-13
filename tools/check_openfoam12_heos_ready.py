#!/usr/bin/env python3
"""Check the evidence required before claiming OpenFOAM 12 HEOS readiness.

This is deliberately conservative: it reports blockers instead of inferring
that a source file or a dictionary is executable.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path


def command_version(command: str) -> str | None:
    path = shutil.which(command)
    if not path:
        return None
    try:
        return subprocess.run([command, "-help"], text=True, capture_output=True, timeout=5).stderr[:160]
    except Exception:
        return path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    repo = args.repo
    checks = {
        "openfoam12_source": Path("/opt/openfoam12").exists(),
        "foamRun_available": shutil.which("foamRun") is not None,
        "foamMultiRun_available": shutil.which("foamMultiRun") is not None,
        "blockMesh_available": shutil.which("blockMesh") is not None,
        "snappyHexMesh_available": shutil.which("snappyHexMesh") is not None,
        "coolprop_shared_library": Path("/opt/coolprop/lib/libCoolProp.so").exists(),
        "coolprop_adapter_source": (repo / "tools/openfoam_coolprop_lib/openfoam_coolPropThermo.H").exists(),
        "openfoam12_registered_library": Path("/home/ubuntu/OpenFOAM/root-12/platforms/linuxArm64GccDPInt32Opt/lib/liblh2CoolPropThermo.so").exists(),
        "full_vof_heos_run_manifest": (repo / "artifacts/lh2_complete_kit_20261013/openfoam12_heos_run_manifest.json").exists(),
    }
    blockers = []
    if checks["coolprop_adapter_source"] and not checks["openfoam12_registered_library"]:
        blockers.append("La source CoolProp existe, mais aucune bibliothèque enregistrée OpenFOAM 12 n'est prouvée.")
    if not checks["full_vof_heos_run_manifest"]:
        blockers.append("Aucun manifeste de run compressibleVoF HEOS OpenFOAM 12 n'est présent.")
    result = {
        "schema": "openfoam12-heos-readiness.v1",
        "checks": checks,
        "status": "READY" if not blockers else "UNVALIDATED",
        "blockers": blockers,
        "versions": {name: command_version(name) for name in ("foamRun", "foamMultiRun", "blockMesh", "snappyHexMesh")},
    }
    text = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    if args.json:
        args.json.write_text(text)
    print(text, end="")
    return 0 if result["status"] == "READY" else 2


if __name__ == "__main__":
    raise SystemExit(main())
