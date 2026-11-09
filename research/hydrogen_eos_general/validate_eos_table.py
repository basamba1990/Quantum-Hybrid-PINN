from pathlib import Path
import csv
import math

path = Path(__file__).with_name('parahydrogen_eos_T_rho.csv')
rows = []
with path.open() as f:
    lines = (line for line in f if not line.startswith('#'))
    for row in csv.DictReader(lines):
        rows.append(row)
assert len(rows) == 73 * 121
for row in rows:
    vals = {k: float(row[k]) for k in ('T_K','rho_kg_m3','p_Pa','e_J_kg','h_J_kg','cp_J_kgK','k_W_mK','mu_Pa_s','quality')}
    assert all(math.isfinite(v) for v in vals.values())
    assert 14.0 <= vals['T_K'] <= 50.0
    assert 0.05 <= vals['rho_kg_m3'] <= 80.0
    phase = int(row['phase_code'])
    assert vals['p_Pa'] > 0.0
    assert phase in (0,1,2,3)
    if phase != 2:
        assert vals['cp_J_kgK'] > 0.0 and vals['k_W_mK'] > 0.0 and vals['mu_Pa_s'] > 0.0
phases = {int(row['phase_code']) for row in rows}
assert phases == {0,1,2,3}, phases
print('STATUS=PASS')
print(f'ROWS={len(rows)}')
print(f'PHASE_CODES={sorted(phases)}')
print('FINITE=PASS')
print('BOUNDS=PASS')
print('NO_EXTRAPOLATION=ENFORCED_BY_FORTRAN_READER')
