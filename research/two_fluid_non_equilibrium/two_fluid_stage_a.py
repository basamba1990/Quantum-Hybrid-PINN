from pathlib import Path
import sys, csv, json, numpy as np
ROOT=Path(__file__).parent; PROJECT=ROOT.parent; OUT=ROOT/'results'; OUT.mkdir(exist_ok=True)
for p in OUT.glob('*'):
    if p.is_file(): p.unlink()
sys.path.insert(0,str(PROJECT/'real_eos_hll')); from real_eos_hll import RealEOSHLL
from CoolProp.CoolProp import PropsSI

N=64; L=1.0; dx=L/N; dt=2.0e-7; steps=4; fluid='ParaHydrogen'; T0=20.277; eos=RealEOSHLL(fluid)
rhol=float(PropsSI('D','T',T0,'Q',0,fluid)); rhov=float(PropsSI('D','T',T0,'Q',1,fluid)); ul0=float(PropsSI('U','T',T0,'Q',0,fluid)); uv0=float(PropsSI('U','T',T0,'Q',1,fluid));
x=(np.arange(N)+.5)*dx; alpha=np.clip(.45+.08*np.sin(2*np.pi*x/L),.15,.85); al=alpha; av=1-alpha
# Per-volume conserved phase states: m_k, m_k*u_k, E_k; no interfacial transfer at this stage.
ul=.20+.02*np.sin(2*np.pi*x/L); uv=.20+.02*np.cos(2*np.pi*x/L)
ml=al*rhol; mv=av*rhov; ql=np.array([ml,ml*ul,al*rhol*(ul0+.5*ul*ul)]); qv=np.array([mv,mv*uv,av*rhov*(uv0+.5*uv*uv)])

def phase_primitive(q,a,kind):
    aa=max(float(a),1e-10); rho=max(float(q[0])/aa,1e-10); return eos.primitive(np.array([rho,q[1]/aa,0.0,q[2]/aa]))

def phase_flux(qL,aL,qR,aR):
    FL=[]
    for q,a in ((qL,aL),(qR,aR)):
        aa=max(float(a),1e-10); FL.append(np.array([q[0]/aa,q[1]/aa,0.0,q[2]/aa]))
    return FL

def hll_phase(qL,aL,qR,aR):
    UL,UR=phase_flux(qL,aL,qR,aR); return eos.hll_x(UL,UR)

def advective_alpha_flux(aL,aR,uL,uR):
    u=0.5*(uL+uR); return u*aL if u>=0 else u*aR

def write_frame(k):
    path=OUT/f'frame_{k:04d}.csv'
    with path.open('w',newline='') as f:
        w=csv.writer(f); w.writerow(['x_m','alpha_l','m_l_kg_m3','m_v_kg_m3','u_l_m_s','u_v_m_s','p_l_Pa','p_v_Pa','T_l_K','T_v_K','E_l_J_m3','E_v_J_m3'])
        for i in range(N):
            pl=phase_primitive(ql[:,i],al[i],'l'); pv=phase_primitive(qv[:,i],av[i],'v'); w.writerow([x[i],al[i],ql[0,i],qv[0,i],pl[1],pv[1],pl[3],pv[3],pl[4],pv[4],ql[2,i],qv[2,i]])

mass0=float((ql[0]+qv[0]).sum()*dx); energy0=float((ql[2]+qv[2]).sum()*dx); frames=[]
for step in range(steps+1):
    if step%2==0: write_frame(len(frames)); frames.append({'frame':len(frames),'time_s':step*dt,'file':f'frame_{len(frames):04d}.csv'})
    if step==steps: break
    Fl=np.zeros((3,N)); Fv=np.zeros((3,N)); Fa=np.zeros(N)
    for i in range(N):
        ip=(i+1)%N
        fL=hll_phase(ql[:,i],al[i],ql[:,ip],al[ip]); fV=hll_phase(qv[:,i],av[i],qv[:,ip],av[ip]); Fl[:,i]=[al[i]*fL[0],al[i]*fL[1],al[i]*fL[3]]; Fv[:,i]=[av[i]*fV[0],av[i]*fV[1],av[i]*fV[3]]
        pL=phase_primitive(ql[:,i],al[i],'l'); pR=phase_primitive(ql[:,ip],al[ip],'l'); Fa[i]=advective_alpha_flux(al[i],al[ip],pL[1],pR[1])
    ql=ql-dt/dx*(Fl-np.roll(Fl,1,axis=1)); qv=qv-dt/dx*(Fv-np.roll(Fv,1,axis=1)); al=al-dt/dx*(Fa-np.roll(Fa,1)); av=1-al
    if np.any(ql[0]<=0) or np.any(qv[0]<=0) or np.any(al<=0) or np.any(al>=1): raise RuntimeError('positivity or alpha bound failure')
    for i in range(N): phase_primitive(ql[:,i],al[i],'l'); phase_primitive(qv[:,i],av[i],'v')
mass1=float((ql[0]+qv[0]).sum()*dx); energy1=float((ql[2]+qv[2]).sum()*dx)
side={'model':'stage A non-equilibrium two-fluid transport','equations':'separate phase HLL fluxes plus conservative alpha advection','fluid':fluid,'T_reference_K':T0,'variables':['m_l','m_v','m_l*u_l','m_v*u_v','E_l','E_v','alpha_l'],'grid':{'N':N,'dx_m':dx,'dt_s':dt,'steps':steps},'sources':{'mass_transfer':False,'momentum_relaxation':False,'heat_transfer':False,'CSF':False},'checks':{'mass_initial_kg':mass0,'mass_final_kg':mass1,'mass_relative_change':abs(mass1-mass0)/mass0,'energy_initial_J':energy0,'energy_final_J':energy1,'energy_relative_change':abs(energy1-energy0)/energy0,'alpha_min':float(al.min()),'alpha_max':float(al.max()),'m_l_min':float(ql[0].min()),'m_v_min':float(qv[0].min())},'frames':frames,'next_stage':'add Schrage mass source with opposite phase sources and latent-energy audit'}
(OUT/'sidecar.json').write_text(json.dumps(side,indent=2)); print('STATUS=PASS'); print(f'FRAMES={len(frames)}'); print(f'MASS_RELATIVE_CHANGE={abs(mass1-mass0)/mass0:.6e}'); print(f'ENERGY_RELATIVE_CHANGE={abs(energy1-energy0)/energy0:.6e}'); print(f'ALPHA_RANGE={al.min():.6e},{al.max():.6e}')
