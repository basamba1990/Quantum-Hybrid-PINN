from pathlib import Path
import math
import xml.etree.ElementTree as ET

base = Path(__file__).resolve().parents[1]
results = base / "results"
files = sorted(results.glob("jet_*.vtr"))
assert files, "aucune frame VTK"
entries = []
times = []
for path in files:
    root = ET.parse(path).getroot()
    piece = root.find(".//Piece")
    assert piece is not None, path
    extent = piece.attrib["Extent"].split()
    nx = int(extent[1]) - int(extent[0]) + 1
    ny = int(extent[3]) - int(extent[2]) + 1
    assert (nx, ny) == (161, 121), (path, nx, ny)
    arrays = root.findall(".//PointData/DataArray")
    assert len(arrays) == 1, path
    vals = [float(v) for v in arrays[0].text.split()]
    assert len(vals) == nx * ny, (path, len(vals))
    assert all(math.isfinite(v) for v in vals), path
    assert min(vals) >= -1e-12 and max(vals) <= 1.0 + 1e-12, (path, min(vals), max(vals))
    coords = root.findall(".//Coordinates/DataArray")
    assert len(coords) == 3, path
    x = [float(v) for v in coords[0].text.split()]
    y = [float(v) for v in coords[1].text.split()]
    assert all(x[k+1] > x[k] for k in range(len(x)-1)), path
    assert all(y[k+1] > y[k] for k in range(len(y)-1)), path
    fd = root.find(".//FieldData/DataArray")
    t = float(fd.text.split()[0])
    times.append(t)
    entries.append((path.name, t))
assert all(times[k+1] >= times[k] for k in range(len(times)-1)), times
with (results / "jet.pvd").open("w") as f:
    f.write('<?xml version="1.0"?>\n')
    f.write('<VTKFile type="Collection" version="0.1" byte_order="LittleEndian">\n<Collection>\n')
    for name, t in entries:
        f.write(f'  <DataSet timestep="{t:.16g}" group="" part="0" file="{name}"/>\n')
    f.write('</Collection>\n</VTKFile>\n')
print("STATUS=PASS")
print(f"FRAMES={len(files)}")
print(f"TIMES={','.join(f'{t:.6g}' for t in times)}")
print("FIELD=concentration")
print("RANGE_CHECK=PASS")
print("MESH_MONOTONIC=PASS")
print("PVD=results/jet.pvd")
