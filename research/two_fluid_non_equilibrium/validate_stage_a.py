from pathlib import Path
import csv,json,math
p=Path(__file__).parent; r=p/'results'; side=json.loads((r/'sidecar.json').read_text()); c=side['checks']; assert c['mass_relative_change']<1e-12; assert c['energy_relative_change']<1e-12; assert 0<c['alpha_min']<c['alpha_max']<1; assert c['m_l_min']>0 and c['m_v_min']>0
frames=sorted(r.glob('frame_*.csv')); assert len(frames)==side['frames'].__len__();
for f in frames:
 rows=list(csv.DictReader(f.open())); assert rows and all(float(x['alpha_l'])>0 and float(x['alpha_l'])<1 for x in rows); assert all(math.isfinite(float(x['p_l_Pa'])) and math.isfinite(float(x['p_v_Pa'])) for x in rows)
print('STATUS=PASS'); print('FRAMES=PASS'); print('MASS=PASS'); print('ENERGY=PASS'); print('POSITIVITY=PASS'); print('ALPHA_BOUNDS=PASS')
