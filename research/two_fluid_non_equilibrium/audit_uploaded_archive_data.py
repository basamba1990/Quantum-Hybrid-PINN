#!/usr/bin/env python3
"""Read-only audit of CSV/JSON data extracted from the user's uploaded Stage-E ZIP.
The script processes data only; it never imports or executes archived code.
"""
from __future__ import annotations
import argparse,csv,json,math
from pathlib import Path

UNITS={'alpha_l':'1','rho_l':'kg/m^3','rho_v':'kg/m^3','T_l_K':'K','T_v_K':'K','p_l_Pa':'Pa','p_v_Pa':'Pa','E_l_J_m3':'J/m^3','E_v_J_m3':'J/m^3'}

def audit(results:Path, inventory_path:Path|None=None):
    side=json.loads((results/'sidecar.json').read_text(encoding='utf-8'))
    grid=side['grid']; n=int(grid['N']); dx=float(grid['dx_m']); frames=[]; times=set(); names=set()
    ext={}; schemas=[]
    for meta in sorted(side['frames'],key=lambda m:(float(m['time_s']),int(m['frame']))):
        name=meta['file']; p=Path(name)
        if p.name!=name or name in names: raise ValueError(f'unsafe/duplicate frame name: {name}')
        names.add(name); t=float(meta['time_s'])
        if t in times: raise ValueError(f'duplicate time {t}')
        times.add(t)
        with (results/name).open(newline='',encoding='utf-8') as f:
            reader=csv.DictReader(f); rows=list(reader); cols=reader.fieldnames or []
        if len(rows)!=n*n or not {'i','j'}<=set(cols): raise ValueError(f'{name}: grid/columns mismatch')
        fields=[c for c in cols if c not in ('i','j')]
        if set(fields)!=set(UNITS): raise ValueError(f'{name}: unexpected data fields {fields}')
        seen=set(); vals={k:[] for k in fields}
        for row in rows:
            ij=(int(row['i']),int(row['j']))
            if ij in seen or not (0<=ij[0]<n and 0<=ij[1]<n): raise ValueError(f'{name}: duplicate/out-of-range index')
            seen.add(ij)
            for k in fields:
                v=float(row[k])
                if not math.isfinite(v): raise ValueError(f'{name}: non-finite {k}')
                vals[k].append(v)
        if len(seen)!=n*n: raise ValueError(f'{name}: incomplete grid')
        extrema={k:{'min':min(v),'max':max(v),'unit':UNITS[k]} for k,v in vals.items()}
        for k,e in extrema.items():
            if k not in ext: ext[k]={'min':e['min'],'max':e['max'],'unit':e['unit']}
            else: ext[k]['min']=min(ext[k]['min'],e['min']); ext[k]['max']=max(ext[k]['max'],e['max'])
        mass_l=sum(float(r['alpha_l'])*float(r['rho_l']) for r in rows)*dx*dx
        mass_v=sum((1-float(r['alpha_l']))*float(r['rho_v']) for r in rows)*dx*dx
        energy=sum(float(r['E_l_J_m3'])+float(r['E_v_J_m3']) for r in rows)*dx*dx
        frames.append({'frame':int(meta['frame']),'time_s':t,'file':name,'row_count':len(rows),'columns':cols,
                       'finite_values_per_physical_field':{k:len(v) for k,v in vals.items()},'extrema':extrema,
                       'recomputed_integrals':{'liquid_mass_kg':mass_l,'vapor_mass_kg':mass_v,'total_mass_kg':mass_l+mass_v,'total_energy_J':energy}})
    if not all(0<=float(r['alpha_l'])<=1 for fr in frames for r in csv.DictReader((results/fr['file']).open(newline=''))):
        raise ValueError('alpha_l outside [0,1]')
    result={'source':'user-uploaded ZIP; extracted frame CSVs and sidecar only; no archived script executed',
            'grid':{'N':n,'dx_m':dx,'cells_per_frame':n*n,'inferred_domain_m':n*dx},
            'time_order_source':'sidecar.json frames[].time_s, then frame index','fields':ext,'frames':frames,
            'sidecar_checks':side.get('checks',{}),'sidecar_warning':side.get('warning') or side.get('next_stage')}
    if len(frames)>1:
        a,b=frames[0]['recomputed_integrals'],frames[-1]['recomputed_integrals']
        result['frame_to_frame_relative_change']={k:abs(b[k]-a[k])/max(abs(a[k]),1e-300) for k in a}
    if inventory_path and inventory_path.exists(): result['archive_inventory']=json.loads(inventory_path.read_text(encoding='utf-8'))
    return result

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--results',type=Path,required=True); ap.add_argument('--inventory',type=Path); ap.add_argument('--out',type=Path,required=True)
    a=ap.parse_args(); out=audit(a.results,a.inventory); a.out.parent.mkdir(parents=True,exist_ok=True); a.out.write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n',encoding='utf-8'); print(f"STATUS=PASS frames={len(out['frames'])} fields={len(out['fields'])} output={a.out}")
if __name__=='__main__': main()
