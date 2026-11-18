from pathlib import Path
import csv, json, math

p=Path(__file__).parent; r=p/'results_d'
s=json.loads((r/'sidecar.json').read_text()); c=s['checks']
assert c['active_cells'] > 0
assert c['conductivity_positive'] is True
assert c['temperature_in_domain'] is True
assert c['T_interface_min_K'] > c['Ttriple_K'] if 'Ttriple_K' in c else c['T_interface_min_K'] > s['parameters']['Ttriple_K']
assert c['T_interface_max_K'] < s['parameters']['Tcrit_K']
assert c['balance_residual_max_W_m3'] < 1e-3
assert c['balance_residual_relative'] < 1e-10
assert c['energy_relative_change'] < 1e-10
f=r/'frame_0000.csv'; rows=list(csv.DictReader(f.open())); assert len(rows)==s['parameters']['N']**2
active=[]
for row in rows:
    for k in ['T_interface_K','q_l_W_m3','q_v_W_m3','Gamma_lv_kg_m3_s','balance_residual_W_m3']:
        assert math.isfinite(float(row[k]))
    if float(row['alpha_l'])>1e-3 and float(row['alpha_l'])<1-1e-3: active.append(row)
assert active
print('STATUS=PASS')
print('ACTIVE_INTERFACE_CELLS=PASS')
print('T_INTERFACE_EOS_DOMAIN=PASS')
print('CONDUCTIVITY_POSITIVITY=PASS')
print('THERMAL_BALANCE_RESIDUAL=PASS')
print('ENERGY_SOURCE_AUDIT=PASS')
