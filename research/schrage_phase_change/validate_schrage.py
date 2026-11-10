from pathlib import Path
import csv, json
root=Path(__file__).parent/'results'
rows=list(csv.DictReader((root/'schrage_cases.csv').open()))
assert len(rows)==3
m={r['case']:float(r['mdot_kg_m2_s']) for r in rows}
assert abs(m['equilibrium'])<1e-12 and m['evaporation']>0 and m['condensation']<0
assert (root/'sidecar.json').exists() and (root/'schrage_flux_cases.png').exists()
assert (root/'phase_source_frames.csv').exists() and (root/'phase_source_coupling.png').exists()
source= list(csv.DictReader((root/'phase_source_frames.csv').open()))
assert abs(float(source[-1]['m_total_kg'])-float(source[0]['m_total_kg'])) < 1e-14
assert abs(float(source[-1]['E_total_J'])-float(source[0]['E_total_J'])) < 1e-8
print('STATUS=PASS')
print('EQUILIBRIUM=PASS')
print('EVAPORATION_SIGN=PASS')
print('CONDENSATION_SIGN=PASS')
print('SIDECAR=PASS')
print('VISUALIZATION=PASS')
print('SOURCE_MASS_CONSERVATION=PASS')
print('SOURCE_ENERGY_CONSERVATION=PASS')
