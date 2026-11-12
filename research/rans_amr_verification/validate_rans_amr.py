from pathlib import Path
import json
s=json.loads((Path(__file__).parent/'results/sidecar.json').read_text()); r=s['rans']; a=s['amr']
assert r['k_min']>0 and r['epsilon_min']>0
assert a['transfer_error']<1e-14 and a['reflux_error']<1e-14 and a['coalescence_restriction_error']<1e-14
print('STATUS=PASS'); print('RANS_K_EPSILON_POSITIVITY=PASS'); print('AMR_TRANSFER=PASS'); print('REFLUX=PASS'); print('COALESCENCE=PASS')
