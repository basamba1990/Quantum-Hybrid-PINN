from pathlib import Path
import csv,json,math
p=Path(__file__).parent; r=p/'results_e'; s=json.loads((r/'sidecar.json').read_text()); c=s['checks']
assert c['mass_relative_change']<1e-12
assert c['energy_relative_change']<1e-12
assert c['liquid_mass_relative_change']<1e-12
assert c['vapor_mass_relative_change']<1e-12
assert 0<c['alpha_min']<c['alpha_max']<1
assert c['eos_inversions']=='PASS'
rows=list(csv.DictReader((r/'frame_0001.csv').open())); assert rows
for row in rows:
    assert 0<float(row['alpha_l'])<1
    for k in ['rho_l','rho_v','T_l_K','T_v_K','p_l_Pa','p_v_Pa']:
        assert math.isfinite(float(row[k]))
print('STATUS=PASS')
print('SEPARATE_LIQUID_EOS_INVERSION=PASS')
print('SEPARATE_VAPOR_EOS_INVERSION=PASS')
print('TOTAL_MASS_CONSERVATION=PASS')
print('PHASE_MASS_CONSERVATION=PASS')
print('ENERGY_CONSERVATION=PASS')
print('ALPHA_BOUNDS=PASS')
