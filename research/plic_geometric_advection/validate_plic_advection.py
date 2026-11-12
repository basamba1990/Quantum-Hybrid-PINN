from pathlib import Path
import json, csv, math
from plic_geometric import plic_polygon, polygon_area
root=Path(__file__).parent; out=root/'results'; side=json.loads((out/'sidecar.json').read_text())
for a,n in [(0.1,(1,0)),(0.5,(1,0)),(0.9,(1,0)),(0.23,(0.4,0.9))]:
    p=plic_polygon(a,n,1.0); assert abs(polygon_area(p)-a)<2e-12
c=side['checks']; assert c['max_abs_mass_error_cells']<1e-10; assert c['bounded']
assert c['alpha_min']>=-1e-13 and c['alpha_max']<=1+1e-13
assert len(side['frames'])==7
for fr in side['frames']:
    rows=list(csv.DictReader((out/fr['file']).open())); assert len(rows)==64*64
    assert all(math.isfinite(float(r['alpha_liquid'])) for r in rows)
assert (out/'plic_advection_contact_sheet.png').exists()
print('STATUS=PASS'); print('PLIC_AREA_INVERSION=PASS'); print('GEOMETRIC_FLUX_MASS=PASS'); print('ALPHA_BOUNDS=PASS'); print('FRAMES=PASS'); print('VISUALIZATION=PASS')
