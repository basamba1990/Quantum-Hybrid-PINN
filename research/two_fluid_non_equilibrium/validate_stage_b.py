from pathlib import Path
import csv, json, math

p = Path(__file__).parent
r = p / 'results_b'
side = json.loads((r / 'sidecar.json').read_text())
c = side['checks']
assert c['mass_relative_change'] < 1e-12
assert c['energy_relative_change'] < 1e-12
assert c['m_l_min'] > 0 and c['m_v_min'] > 0
assert 0 < c['alpha_min'] < c['alpha_max'] < 1
assert c['gamma_max_kg_m3_s'] > 0
assert c['gamma_min_kg_m3_s'] < 0
assert c['evaporation_detected'] is True
assert c['condensation_detected'] is True
frames = sorted(r.glob('frame_*.csv'))
assert len(frames) == len(side['frames']) == 3
for f in frames:
    rows = list(csv.DictReader(f.open()))
    assert rows
    for row in rows:
        assert 0 < float(row['alpha_l']) < 1
        assert float(row['m_l_kg_m3']) > 0 and float(row['m_v_kg_m3']) > 0
        assert math.isfinite(float(row['Gamma_lv_kg_m3_s']))
        assert math.isfinite(float(row['p_l_Pa'])) and math.isfinite(float(row['p_v_Pa']))
print('STATUS=PASS')
print('FRAMES=PASS')
print('MASS_CONSERVATION=PASS')
print('ENERGY_LATENT_AUDIT=PASS')
print('POSITIVITY=PASS')
print('EVAPORATION_GAMMA_POSITIVE=PASS')
print('CONDENSATION_GAMMA_NEGATIVE=PASS')
