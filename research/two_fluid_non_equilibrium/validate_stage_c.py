from pathlib import Path
import csv, json, math

p = Path(__file__).parent
r = p / 'results_c'
s = json.loads((r/'sidecar.json').read_text())
c = s['checks']
assert c['mass_relative_change'] < 1e-12
assert c['energy_relative_change'] < 1e-12
assert c['momentum_relative_change'] < 1e-12
assert c['net_internal_source_norm_N'] < 1e-30
assert c['csf_force_norm_N_m3'] > 0
assert c['mass_positive'] is True
assert c['gamma_max_kg_m3_s'] > c['gamma_min_kg_m3_s']
frames = sorted(r.glob('frame_*.csv'))
assert len(frames) == len(s['frames'])
for f in frames:
    rows = list(csv.DictReader(f.open()))
    assert rows
    for row in rows:
        assert 0 < float(row['alpha_l']) < 1
        assert all(math.isfinite(float(row[k])) for k in ['kappa_1_m','gamma_lv_kg_m3_s','fx_csf_N_m3','fy_csf_N_m3'])
print('STATUS=PASS')
print('MASS_CONSERVATION=PASS')
print('ENERGY_WORK_AUDIT=PASS')
print('MOMENTUM_CONSERVATION=PASS')
print('OPPOSITE_SOURCE_PAIR=PASS')
print('CSF_NONZERO=PASS')
print('EOS_ADMISSIBILITY=PASS')
