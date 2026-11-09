from pathlib import Path
import csv
import math

base = Path(__file__).resolve().parents[1]
meta = (base / 'results/sod_metadata.txt').read_text()
assert 'STATUS=PASS' in meta
rows = []
with (base / 'results/sod_final.csv').open() as f:
    for row in csv.DictReader(f):
        rows.append({k: float(v) for k, v in row.items()})
assert len(rows) == 400
for r in rows:
    assert all(math.isfinite(v) for v in r.values())
    assert r['rho_kg_m3'] > 0.0
    assert r['p_Pa'] > 0.0
    assert r['E_J_m3'] > 0.0
rho = [r['rho_kg_m3'] for r in rows]
p = [r['p_Pa'] for r in rows]
assert max(rho)-min(rho) > 0.2
assert max(p)-min(p) > 0.2
mass_change = float(next(line.split('=',1)[1] for line in meta.splitlines() if line.startswith('MASS_RELATIVE_CHANGE=')))
energy_change = float(next(line.split('=',1)[1] for line in meta.splitlines() if line.startswith('ENERGY_RELATIVE_CHANGE=')))
assert mass_change < 1e-10
assert energy_change < 1e-10
print('STATUS=PASS')
print('CELLS=400')
print('POSITIVITY=PASS')
print('SHOCK_GRADIENT=PASS')
print(f'MASS_RELATIVE_CHANGE={mass_change:.6e}')
print(f'ENERGY_RELATIVE_CHANGE={energy_change:.6e}')
