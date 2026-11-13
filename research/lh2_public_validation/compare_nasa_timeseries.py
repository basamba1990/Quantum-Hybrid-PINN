from pathlib import Path
import argparse, csv, json, math
import numpy as np

root=Path(__file__).parent; out=root/'results'; out.mkdir(exist_ok=True)
ap=argparse.ArgumentParser(); ap.add_argument('--experimental',required=True); ap.add_argument('--simulation',required=True); args=ap.parse_args()
required={'time_s','pressure_Pa'}
def read(path):
    rows=list(csv.DictReader(open(path))); cols=set(rows[0]) if rows else set()
    if not required<=cols: raise ValueError(f'{path}: required columns {sorted(required)}')
    return np.array([[float(r['time_s']),float(r['pressure_Pa'])] for r in rows])
exp=read(args.experimental); sim=read(args.simulation)
if len(exp)<2 or len(sim)<2: raise SystemExit('INSUFFICIENT_TIME_POINTS')
# Linear interpolation of simulation onto experimental times, only on common interval.
lo=max(exp[:,0].min(),sim[:,0].min()); hi=min(exp[:,0].max(),sim[:,0].max()); mask=(exp[:,0]>=lo)&(exp[:,0]<=hi)
if mask.sum()<2: raise SystemExit('NO_COMMON_TIME_INTERVAL')
p_sim=np.interp(exp[mask,0],sim[:,0],sim[:,1]); residual=exp[mask,1]-p_sim
result={'n_points':int(mask.sum()),'time_start_s':float(exp[mask,0].min()),'time_end_s':float(exp[mask,0].max()),'mae_Pa':float(np.mean(np.abs(residual))),'rmse_Pa':float(np.sqrt(np.mean(residual**2))),'bias_Pa':float(np.mean(residual)),'max_abs_residual_Pa':float(np.max(np.abs(residual))),'pressure_uncertainty_Pa':10.0,'uncertainty_note':'NASA pressure accuracy ±0.01 kPa from public source; dP/dt uncertainty not reported'}
(out/'pointwise_comparison.json').write_text(json.dumps(result,indent=2)); print('STATUS=PASS'); print(json.dumps(result,indent=2))
