import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
CASE = ROOT / "pilot_case" / "PILOT-PCCV-TRANSIENT-001" / "openfoam_reconstructed"
RUN = CASE / "run"
PUBLIC = ROOT / "apps" / "web" / "public" / "cfd-demo" / "pccv-valve-preview"
sys.path.insert(0, str(ROOT / "tools"))
from build_transient_sidecar import FIELD_DESCRIPTORS  # noqa: E402

EXPECTED_FIELDS = {
    "p": {"unit": "m^2/s^2", "quantity": "kinematic pressure"},
    "U": {"unit": "m/s", "quantity": "velocity"},
}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _vtu_fields(path: Path) -> set[str]:
    root = ET.parse(path).getroot()
    names = set()
    for section in ("PointData", "CellData"):
        node = root.find(f".//{section}")
        if node is not None:
            names.update(
                item.attrib["Name"]
                for item in node.findall("DataArray")
                if item.attrib.get("Name")
            )
    return names


def test_generator_and_both_sidecars_describe_only_solved_fields():
    assert FIELD_DESCRIPTORS == EXPECTED_FIELDS
    for path in (RUN / "sidecar.json", PUBLIC / "sidecar.json"):
        sidecar = json.loads(path.read_text(encoding="utf-8"))
        assert sidecar["fieldDescriptors"] == EXPECTED_FIELDS


def test_archived_run_frames_match_declared_names_times_and_hashes():
    sidecar = json.loads((RUN / "sidecar.json").read_text(encoding="utf-8"))
    manifest = json.loads((RUN / "run_manifest.json").read_text(encoding="utf-8"))
    assert len(sidecar["frames"]) == 8
    assert [frame["time"] for frame in sidecar["frames"]] == manifest["frameTimesSeconds"]
    assert _vtu_fields(RUN / sidecar["frames"][0]["file"]) == set(EXPECTED_FIELDS)
    for frame in sidecar["frames"]:
        assert _sha256(RUN / frame["file"]) == frame["payloadHash"]


def test_public_preview_is_byte_identical_to_archived_run_frames():
    run_sidecar = json.loads((RUN / "sidecar.json").read_text(encoding="utf-8"))
    public_sidecar = json.loads((PUBLIC / "sidecar.json").read_text(encoding="utf-8"))
    assert [frame["time"] for frame in public_sidecar["frames"]] == [
        frame["time"] for frame in run_sidecar["frames"]
    ]
    assert len(public_sidecar["frames"]) == 8
    for run_frame, public_frame in zip(run_sidecar["frames"], public_sidecar["frames"]):
        run_path = RUN / run_frame["file"]
        public_path = PUBLIC / public_frame["file"]
        assert run_frame["payloadHash"] == public_frame["payloadHash"]
        assert _sha256(public_path) == public_frame["payloadHash"]
        assert _sha256(run_path) == public_frame["payloadHash"]
