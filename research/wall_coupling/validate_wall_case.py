from pathlib import Path
import csv, json, math
import matplotlib.pyplot as plt

root=Path(__file__).parent/'results_wall'
meta=(root/'metadata.txt').read_text()
assert 'STATUS=PASS' in meta
assert 'WALL_VELOCITY_BC=u_wall=0' in meta
err=float(next(x.split('=',1)[1] for x in meta.splitlines() if x.startswith('ENERGY_RELATIVE_CHANGE=')))
assert err < 1e-12
frames=sorted(p for p in root.glob('frame_*.csv') if p.stem.split('_')[-1].isdigit())
assert len(frames)>=2
for p in frames:
    with p.open() as f: rows=list(csv.DictReader(f))
    assert len(rows)==120
    for r in rows:
        x=float(r['x_m']); temp=float(r['T_K']); vel=float(r['u_wall_m_s'])
        assert all(math.isfinite(v) for v in (x,temp,vel)) and temp>0 and vel==0
assert (root/'wall_case_sidecar.json').exists()
assert (root/'wall_temperature.png').exists()
print('STATUS=PASS')
print(f'FRAMES={len(frames)}')
print('NO_SLIP_WALL=PASS')
print('FLUID_SOLID_ENERGY_BALANCE=PASS')
print(f'ENERGY_RELATIVE_CHANGE={err:.6e}')
print('SIDECAR=PASS')
print('VISUALIZATION=PASS')
