from pathlib import Path
import csv, json, math
import matplotlib.pyplot as plt
from CoolProp.CoolProp import PropsSI

root=Path(__file__).parent; out=root/'results'; out.mkdir(exist_ok=True)
T_l_bulk=20.30; T_v_bulk=20.25; delta_l=1e-3; delta_v=1e-3; T_ref=20.277
kl=PropsSI('L','T',T_ref,'Q',0,'ParaHydrogen'); kv=PropsSI('L','T',T_ref,'Q',1,'ParaHydrogen')
pv=0.999*PropsSI('P','T',T_ref,'Q',0,'ParaHydrogen'); MW=2.01588e-3; Ru=8.314462618

def residual(T):
    ps=PropsSI('P','T',T,'Q',0,'ParaHydrogen'); hl=PropsSI('H','T',T,'Q',0,'ParaHydrogen'); hv=PropsSI('H','T',T,'Q',1,'ParaHydrogen')
    md=math.sqrt(MW/(2*math.pi*Ru))*(ps/math.sqrt(T)-pv/math.sqrt(T))
    ql=kl*(T_l_bulk-T)/delta_l; qv=kv*(T-T_v_bulk)/delta_v
    return ql-qv-md*(hv-hl), md, ql, qv, hv-hl
lo,hi=20.20,20.30; flo=residual(lo)[0]; fhi=residual(hi)[0]; assert flo*fhi<0
for _ in range(80):
    mid=0.5*(lo+hi); fm=residual(mid)[0]
    if flo*fm<=0: hi=mid; fhi=fm
    else: lo=mid; flo=fm
T_int=0.5*(lo+hi); F,mdot,ql,qv,hfg=residual(T_int)
rows=[{'T_interface_K':T_int,'T_liquid_bulk_K':T_l_bulk,'T_vapor_bulk_K':T_v_bulk,'p_vapor_Pa':pv,'k_liquid_W_mK':kl,'k_vapor_W_mK':kv,'delta_liquid_m':delta_l,'delta_vapor_m':delta_v,'mdot_kg_m2_s':mdot,'q_liquid_to_interface_W_m2':ql,'q_interface_to_vapor_W_m2':qv,'mdot_hfg_W_m2':mdot*hfg,'residual_W_m2':F}]
with (out/'interface_temperature.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
Ts=[lo+i*(hi-lo)/100 for i in range(101)]; Fs=[residual(t)[0] for t in Ts]
fig,ax=plt.subplots(figsize=(7,4)); ax.plot(Ts,Fs); ax.axhline(0,color='k'); ax.axvline(T_int,color='r',ls='--'); ax.set_xlabel('T_interface [K]'); ax.set_ylabel('energy residual [W/m²]'); fig.tight_layout(); fig.savefig(out/'interface_temperature_residual.png',dpi=160); plt.close(fig)
side={'model':'local interfacial energy balance','fluid':'ParaHydrogen','equation':'k_l(T_l_bulk-T_i)/delta_l - k_v(T_i-T_v_bulk)/delta_v - mdot(T_i) h_fg(T_i) = 0','solution':rows[0],'properties_source':'CoolProp ParaHydrogen saturation backend','limitations':['bulk-to-interface gradients are prescribed by delta_l and delta_v','no compressible energy equation or wall conduction','accommodation coefficients are not calibrated here']}
(out/'sidecar.json').write_text(json.dumps(side,indent=2))
print('STATUS=PASS'); print(f'T_INTERFACE_K={T_int:.12f}'); print(f'MDOT_KG_M2_S={mdot:.8e}'); print(f'ENERGY_RESIDUAL_W_M2={F:.8e}')
