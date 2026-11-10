from pathlib import Path
import csv, json, math

root=Path(__file__).resolve().parents[1]/'results_hydrogen'
meta=(root/'metadata.txt').read_text()
assert 'EOS_INVERSION=e(rho,T) -> T(rho,e), biphase rejected' in meta
assert float(next(x.split('=',1)[1] for x in meta.splitlines() if x.startswith('MASS_RELATIVE_CHANGE='))) < 1e-10
assert float(next(x.split('=',1)[1] for x in meta.splitlines() if x.startswith('ENERGY_RELATIVE_CHANGE='))) < 1e-10
side=json.loads((root/'hydrogen_case_sidecar.json').read_text())
assert len(side['frames'])==9
for item in side['frames']:
    assert (root/item['csv']).exists()
    assert (root/f"frame_{item['frame']:04d}.vtk").exists()
    with (root/item['csv']).open() as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==200
    for r in rows:
        vals=[float(r[k]) for k in ('rho_kg_m3','u_m_s','T_K','p_Pa','E_J_m3','phase_code')]
        assert all(math.isfinite(v) for v in vals)
        assert vals[0]>0 and vals[2]>0 and vals[3]>0 and vals[4]>0 and int(vals[5])!=2
assert (root/'hydrogen_frames.pvd').exists()
assert (root/'hydrogen_density_temperature.png').exists()
assert (root/'hydrogen_velocity_pressure.png').exists()
print('STATUS=PASS')
print('EOS_INVERSION=PASS')
print('NO_BIPHASE_CELLS=PASS')
print('FRAMES=9')
print('VTK_PVD=PASS')
print('SIDECAR=PASS')
print('VISUALIZATIONS=PASS')
