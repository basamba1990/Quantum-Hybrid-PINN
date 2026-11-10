from pathlib import Path
import csv, json, math
import matplotlib.pyplot as plt
from CoolProp.CoolProp import PropsSI

root=Path(__file__).parent; out=root/'results'; out.mkdir(exist_ok=True)
for p in out.glob('*'):
    if p.is_file(): p.unlink()
T=20.277  # K; explicit test point near normal para-hydrogen saturation
MW=2.01588e-3; Ru=8.314462618; sigma_evap=1.0; sigma_cond=1.0
psat=PropsSI('P','T',T,'Q',0,'ParaHydrogen')
h_l=PropsSI('H','T',T,'Q',0,'ParaHydrogen'); h_v=PropsSI('H','T',T,'Q',1,'ParaHydrogen'); hfg=h_v-h_l

def schrage(pvap, tliq=T, tvap=T, sev=sigma_evap, scon=sigma_cond):
    pref=2.0/(2.0-scon)*math.sqrt(MW/(2.0*math.pi*Ru))
    return pref*(sev*PropsSI('P','T',tliq,'Q',0,'ParaHydrogen')/math.sqrt(tliq)-scon*pvap/math.sqrt(tvap))

cases=[('equilibrium',psat),('evaporation',0.90*psat),('condensation',1.10*psat)]
rows=[]
for name,pvap in cases:
    mdot=schrage(pvap); rows.append({'case':name,'T_interface_K':T,'p_sat_Pa':psat,'p_vapor_Pa':pvap,'sigma_evap':sigma_evap,'sigma_cond':sigma_cond,'mdot_kg_m2_s':mdot,'q_latent_W_m2':mdot*hfg,'sign_convention':'positive liquid -> vapor'})
assert abs(rows[0]['mdot_kg_m2_s']) < 1e-12
assert rows[1]['mdot_kg_m2_s'] > 0
assert rows[2]['mdot_kg_m2_s'] < 0
with (out/'schrage_cases.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
fig,ax=plt.subplots(figsize=(7,4)); ax.bar([r['case'] for r in rows],[r['mdot_kg_m2_s'] for r in rows]); ax.axhline(0,color='k'); ax.set_ylabel('m_dot [kg m-2 s-1]'); ax.set_title(f'ParaHydrogen Schrage, T={T} K'); fig.tight_layout(); fig.savefig(out/'schrage_flux_cases.png',dpi=160); plt.close(fig)
side={'model':'Hertz-Knudsen-Schrage isolated interface flux','fluid':'ParaHydrogen','T_interface_K':T,'p_sat_Pa':psat,'h_fg_J_kg':hfg,'molar_mass_kg_mol':MW,'sigma_evap':sigma_evap,'sigma_cond':sigma_cond,'convention':'mdot > 0 liquid to vapor','equation':'2/(2-sigma_cond)*sqrt(MW/(2*pi*Ru))*(sigma_evap*psat(Tliq)/sqrt(Tliq)-sigma_cond*pvap/sqrt(Tvap))','cases':rows,'sources':['https://ntrs.nasa.gov/api/citations/20170008827/downloads/20170008827.pdf','https://dspace.mit.edu/entities/publication/2d6d46e2-778d-4fad-8bde-0566bee2052f'],'limitations':['accommodation coefficients are explicit test parameters, not a hydrogen validation measurement','Schrage supplies mass flux only; latent heat coupling must be added consistently','no VOF source localization or compressible solver coupling in this test']}
(out/'sidecar.json').write_text(json.dumps(side,indent=2))
print('STATUS=PASS'); print(f'T_K={T:.6f}'); print(f'PSAT_PA={psat:.8e}'); print(f'HFG_J_KG={hfg:.8e}'); print(f'EQUILIBRIUM_MDOT={rows[0]["mdot_kg_m2_s"]:.8e}'); print(f'EVAPORATION_MDOT={rows[1]["mdot_kg_m2_s"]:.8e}'); print(f'CONDENSATION_MDOT={rows[2]["mdot_kg_m2_s"]:.8e}')
