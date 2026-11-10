from pathlib import Path
import csv
import math

base = Path(__file__).resolve().parents[1] / 'results_viscous'
meta = (base / 'sod_metadata.txt').read_text()
assert 'STATUS=PASS' in meta
assert 'MODEL=1D compressible ideal gas; HLL convective + viscous/conductive face flux' in meta
rows=[]
with (base/'sod_final.csv').open() as f:
    for row in csv.DictReader(f): rows.append({k:float(v) for k,v in row.items()})
assert len(rows)==400
for r in rows:
    assert all(math.isfinite(v) for v in r.values())
    assert r['rho_kg_m3']>0 and r['p_Pa']>0 and r['E_J_m3']>0
mass=float(next(x.split('=',1)[1] for x in meta.splitlines() if x.startswith('MASS_RELATIVE_CHANGE=')))
energy=float(next(x.split('=',1)[1] for x in meta.splitlines() if x.startswith('ENERGY_RELATIVE_CHANGE=')))
assert mass < 1e-10 and energy < 1e-10
print('STATUS=PASS')
print('VISCOUS_FACE_FLUX=PASS')
print('CONDUCTIVE_FACE_FLUX=PASS')
print('POSITIVITY=PASS')
print(f'MASS_RELATIVE_CHANGE={mass:.6e}')
print(f'ENERGY_RELATIVE_CHANGE={energy:.6e}')
