from pathlib import Path
import csv,json,math
p=Path(__file__).parent; r=p/'results_e'; s=json.loads((r/'sidecar.json').read_text()); c=s['checks']
assert c['mass_relative_change']<1e-12
assert c['energy_relative_change']<1e-12
assert c['liquid_mass_relative_change']<1e-12
assert c['vapor_mass_relative_change']<1e-12
assert 0<c['alpha_min']<c['alpha_max']<1
assert c['eos_inversions']=='PASS'
assert s['sources']['local_thermal_balance'] is True
assert s['sources']['phase_mass_transfer'] is False
assert c['thermal_balance_active_cells']>0
assert c['thermal_balance_residual_max_W_m3']<1e-3
assert c['thermal_source_energy_rate_W_m3_max_abs']<1e-3
rows=list(csv.DictReader((r/'frame_0001.csv').open())); assert rows
for row in rows:
    assert 0<float(row['alpha_l'])<1
    for k in ['rho_l','rho_v','T_l_K','T_v_K','p_l_Pa','p_v_Pa']:
        assert math.isfinite(float(row[k]))
    # T_interface is deliberately NaN where the numerical interface-area
    # density is below threshold; all associated exchange sources stay zero.
    ti=float(row['T_interface_K'])
    if math.isnan(ti):
        assert all(float(row[k])==0.0 for k in ['q_l_W_m3','q_v_W_m3','Gamma_lv_kg_m3_s','balance_residual_W_m3'])
    else:
        assert math.isfinite(ti)
        assert all(math.isfinite(float(row[k])) for k in ['q_l_W_m3','q_v_W_m3','Gamma_lv_kg_m3_s','balance_residual_W_m3'])
print('STATUS=PASS')
print('SEPARATE_LIQUID_EOS_INVERSION=PASS')
print('SEPARATE_VAPOR_EOS_INVERSION=PASS')
print('TOTAL_MASS_CONSERVATION=PASS')
print('PHASE_MASS_CONSERVATION=PASS')
print('ENERGY_CONSERVATION=PASS')
print('ALPHA_BOUNDS=PASS')
print('LOCAL_THERMAL_BALANCE=PASS')
print('THERMAL_SOURCE_ENERGY_AUDIT=PASS')
print('PHASE_MASS_TRANSFER_DISABLED=EXPLICIT')
print('UNDEFINED_INTERFACE_TEMPERATURE_MASK=PASS')
