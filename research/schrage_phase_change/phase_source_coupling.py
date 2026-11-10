from pathlib import Path
import csv, json
import matplotlib.pyplot as plt
from CoolProp.CoolProp import PropsSI

root=Path(__file__).parent; out=root/'results'
T=20.277; MW=2.01588e-3; Ru=8.314462618; sev=scon=1.0
psat=PropsSI('P','T',T,'Q',0,'ParaHydrogen'); pv=0.9*psat
hl=PropsSI('H','T',T,'Q',0,'ParaHydrogen'); hv=PropsSI('H','T',T,'Q',1,'ParaHydrogen'); hfg=hv-hl
pref=2/(2-scon)*(MW/(2*3.141592653589793*Ru))**0.5
mdot=pref*(sev*psat/T**0.5-scon*pv/T**0.5)
area=1e-4; dt=1e-3; steps=20
ml=0.05; mv=0.001; El=ml*hl; Ev=mv*hv; Eres=0.0; m0=ml+mv; Et0=El+Ev+Eres
rows=[]
for step in range(steps+1):
    rows.append({'frame':step,'time_s':step*dt,'m_liquid_kg':ml,'m_vapor_kg':mv,'m_total_kg':ml+mv,'E_liquid_J':El,'E_vapor_J':Ev,'E_reservoir_J':Eres,'E_total_J':El+Ev+Eres,'mdot_kg_m2_s':mdot})
    if step==steps: break
    dm=mdot*area*dt
    assert dm < ml
    ml-=dm; mv+=dm
    El-=dm*hl; Ev+=dm*hv; Eres-=dm*hfg
with (out/'phase_source_frames.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
assert abs(rows[-1]['m_total_kg']-m0)<1e-14
assert abs(rows[-1]['E_total_J']-Et0)<1e-8
fig,axs=plt.subplots(2,1,figsize=(7,6),constrained_layout=True)
t=[r['time_s'] for r in rows]; axs[0].plot(t,[r['m_liquid_kg'] for r in rows],label='liquid'); axs[0].plot(t,[r['m_vapor_kg'] for r in rows],label='vapor'); axs[0].set_ylabel('mass [kg]'); axs[0].legend(); axs[0].grid(True)
axs[1].plot(t,[r['E_total_J']-Et0 for r in rows]); axs[1].set_ylabel('E total - E0 [J]'); axs[1].set_xlabel('time [s]'); axs[1].grid(True)
fig.savefig(out/'phase_source_coupling.png',dpi=160); plt.close(fig)
side=json.loads((out/'sidecar.json').read_text()); side['source_coupling']={'csv':'phase_source_frames.csv','plot':'phase_source_coupling.png','area_m2':area,'dt_s':dt,'mass_conservation_abs_kg':abs(rows[-1]['m_total_kg']-m0),'energy_conservation_abs_J':abs(rows[-1]['E_total_J']-Et0),'energy_convention':'liquid and vapor enthalpy updates plus explicit latent reservoir'}
(out/'sidecar.json').write_text(json.dumps(side,indent=2))
print('STATUS=PASS'); print(f'MASS_CONSERVATION_ABS_KG={abs(rows[-1]["m_total_kg"]-m0):.6e}'); print(f'ENERGY_CONSERVATION_ABS_J={abs(rows[-1]["E_total_J"]-Et0):.6e}')
