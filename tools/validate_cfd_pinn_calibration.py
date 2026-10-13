#!/usr/bin/env python3
"""Strict, data-driven CFD/PINN comparison and split-conformal calibration.

Input CSV must contain: split (calibration|test), time_s, p_cfd_pa,
p_pinn_pa. No value is synthesized. An action policy JSON supplies approved
absolute-pressure thresholds and is required for a decision output.
"""
from __future__ import annotations
import argparse, csv, json, math
from pathlib import Path

def q(values, alpha):
    if not values: raise ValueError('empty calibration residual set')
    x=sorted(abs(v) for v in values); k=math.ceil((len(x)+1)*(1-alpha))-1
    return x[max(0,min(k,len(x)-1))]

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--predictions',type=Path,required=True); ap.add_argument('--policy',type=Path,required=True); ap.add_argument('--alpha',type=float,default=.1); ap.add_argument('--output',type=Path,required=True); args=ap.parse_args()
    rows=list(csv.DictReader(args.predictions.open(newline='')))
    required={'split','time_s','p_cfd_pa','p_pinn_pa'}
    if not rows or not required.issubset(rows[0]): raise SystemExit(f'CSV must contain {sorted(required)}')
    cal=[]; test=[]
    for r in rows:
        try: x={'split':r['split'],'time_s':float(r['time_s']),'cfd':float(r['p_cfd_pa']),'pinn':float(r['p_pinn_pa'])}
        except Exception as e: raise SystemExit(f'invalid row: {r}: {e}')
        (cal if x['split']=='calibration' else test if x['split']=='test' else []).append(x)
    if not cal or not test: raise SystemExit('both calibration and test splits are mandatory')
    radius=q([x['pinn']-x['cfd'] for x in cal],args.alpha)
    errors=[x['pinn']-x['cfd'] for x in test]
    coverage=sum(abs(e)<=radius for e in errors)/len(errors)
    policy=json.loads(args.policy.read_text())
    for k in ('approved','warning_pa','trip_pa'): 
        if k not in policy: raise SystemExit(f'policy key missing: {k}')
    if not policy.get('approved'): raise SystemExit('action policy is not independently approved')
    def action(p):
        if p >= policy['trip_pa']: return 'TRIP'
        if p >= policy['warning_pa']: return 'WARNING'
        return 'NORMAL'
    out={'status':'CALIBRATED_TEST_ONLY','alpha':args.alpha,'calibration_count':len(cal),'test_count':len(test),'conformal_radius_pa':radius,'test_coverage':coverage,'test_target_coverage':1-args.alpha,'metrics':{'mae_pa':sum(abs(e) for e in errors)/len(errors),'rmse_pa':math.sqrt(sum(e*e for e in errors)/len(errors))},'policy':policy,'test_actions':[{'time_s':x['time_s'],'p_cfd_pa':x['cfd'],'p_pinn_pa':x['pinn'],'interval_pa':[x['pinn']-radius,x['pinn']+radius],'action':action(x['pinn']+radius)} for x in test]}
    if coverage < 1-args.alpha: out['status']='CALIBRATION_FAILED'
    args.output.write_text(json.dumps(out,indent=2)+'\n'); print(json.dumps(out,indent=2))
if __name__=='__main__': main()
