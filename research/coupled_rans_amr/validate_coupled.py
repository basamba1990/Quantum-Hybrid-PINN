from pathlib import Path
import json
s=json.loads((Path(__file__).parent/'results/sidecar.json').read_text()); c=s['checks']
assert c['rho_min']>0 and c['rho_k_min']>0 and c['rho_epsilon_min']>0
assert 0<=c['alpha_min']<=1 and c['alpha_max']<=1
assert c['max_restriction_error']<1e-14 and c['max_prolongation_sum_error']<1e-12 and c['max_reflux_error']<1e-14
print('STATUS=PASS'); print('CONSERVATIVE_STATE=PASS'); print('RANS_POSITIVITY=PASS'); print('AMR_RESTRICTION=PASS'); print('AMR_PROLONGATION=PASS'); print('REFLUX=PASS')
