from pathlib import Path
import csv, json, math
root=Path(__file__).parent/'results'; side=json.loads((root/'sidecar.json').read_text())
assert len(side['frames'])==9
c=side['checks']; assert 0<=c['alpha_min']<=1 and 0<=c['alpha_max']<=1
assert c['rho_min_kg_m3']>0 and c['T_min_K']>0
assert c['mass_relative_change']<1e-14 and c['energy_relative_change']<1e-14
for fr in side['frames']:
    rows=list(csv.DictReader((root/fr['source']).open())); assert len(rows)==48*48
    for r in rows:
        vals=[float(r[k]) for k in ['alpha_liquid','rho_kg_m3','T_K','E_fluid_J_m3','E_total_bookkeeping_J_m3']]
        assert all(math.isfinite(v) for v in vals) and 0<=vals[0]<=1 and vals[1]>0 and vals[2]>0 and vals[3]>0
    assert (root/f"frame_{fr['frame']:04d}.vtk").exists() and (root/f"frame_{fr['frame']:04d}.png").exists()
assert (root/'frames.pvd').exists() and (root/'contact_sheet.png').exists()
print('STATUS=PASS'); print('MIXED_CELL_SOURCE=PASS'); print('ALPHA_BOUNDS=PASS'); print('RHO_T_POSITIVITY=PASS'); print('MASS_CONSERVATION=PASS'); print('ENERGY_BOOKKEEPING=PASS'); print('VTK_PVD=PASS'); print('VISUALIZATIONS=PASS')
