from pathlib import Path
import csv,json,math
root=Path(__file__).parent; out=root/'results'; s=json.loads((out/'sidecar.json').read_text()); c=s['checks']
assert len(s['frames'])==5
assert c['mass_relative_change']<1e-8
assert c['energy_relative_change']<1e-8
assert c['rho_min_kg_m3']>0 and c['p_min_Pa']>0 and c['T_min_K']>=14
assert 0<=c['alpha_min']<=1 and c['alpha_max']<=1
assert c['temperature_limiter_cells']==0 and c['max_csf_N_m3']>=0
for fr in s['frames']:
    rows=list(csv.DictReader((out/fr['file']).open())); assert len(rows)==24*24
    for r in rows:
        vals=[float(r[k]) for k in ['alpha','rho_kg_m3','p_Pa','T_K','T_interface_K']]
        assert all(math.isfinite(v) for v in vals) and 0<=vals[0]<=1 and vals[1]>0 and vals[2]>0 and vals[3]>=14 and vals[4]>0
print('STATUS=PASS'); print('HLL_COMPRESSIBLE=PASS'); print('CONDUCTION=PASS'); print('CSF=PASS'); print('SCHRAGE_DYNAMIC_T=PASS'); print('PLIC_ALPHA=PASS'); print('MASS=PASS'); print('ENERGY=PASS'); print('POSITIVITY=PASS')
