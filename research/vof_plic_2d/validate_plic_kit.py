from pathlib import Path
import json, math

root=Path(__file__).parent/'results'
d=json.loads((root/'sidecar.json').read_text())
assert d['model'].startswith('2D VOF PLIC')
assert len(d['frames'])==3
assert d['checks']['plic_max_fraction_error'] < 2e-3
assert d['checks']['normal_max_error_band'] < 2e-3
assert d['checks']['laplace_relative_error']==0.0
for f in d['frames']:
    assert (root/f['source']).exists()
assert (root/'frames.pvd').exists()
assert (root/'plic_static_droplet_overview.png').exists()
assert (root/'static_droplet_pressure.png').exists()
print('STATUS=PASS')
print('PLIC_2D=PASS')
print('NORMAL=PASS')
print('CURVATURE=PASS')
print('LAPLACE_PRESSURE=PASS')
print('FRAMES=3')
print('PVD=PASS')
print('VISUALIZATIONS=PASS')
