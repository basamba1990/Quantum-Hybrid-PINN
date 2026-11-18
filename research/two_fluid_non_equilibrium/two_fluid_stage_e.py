from pathlib import Path
import csv, json, math
import numpy as np
from CoolProp.CoolProp import PropsSI
try:
    from .interfacial_thermal import InterfacialThermalBalance
except ImportError:  # direct execution: python two_fluid_stage_e.py
    from interfacial_thermal import InterfacialThermalBalance

ROOT=Path(__file__).parent; OUT=ROOT/'results_e'; OUT.mkdir(exist_ok=True)
for p in OUT.glob('*'):
    if p.is_file(): p.unlink()
fluid='ParaHydrogen'; N=8; L=1.0e-3; dx=L/N; dt=1.0e-10; steps=1
Tref=20.277; Ttrip=float(PropsSI('Ttriple',fluid)); Tcrit=float(PropsSI('Tcrit',fluid))
Rspec=8.314462618/2.01588e-3
xx=(np.arange(N)+.5)*dx; X,Y=np.meshgrid(xx,xx,indexing='ij')
alpha=np.clip(.5*(1-np.tanh((np.sqrt((X-L/2)**2+(Y-L/2)**2)-.30*L)/(.12*L))),.05,.95); av=1-alpha
# A small, smooth phase-temperature contrast exercises the local thermal source
# coupling while keeping each phase initialized on its own CoolProp saturation branch.
Tl0=Tref+.08*(X/L-.5); Tv0=Tref-.12*(X/L-.5)
rhol0=np.vectorize(lambda T: PropsSI('D','T',float(T),'Q',0,fluid))(Tl0); rhov0=np.vectorize(lambda T: PropsSI('D','T',float(T),'Q',1,fluid))(Tv0)
ul0=np.vectorize(lambda T: PropsSI('U','T',float(T),'Q',0,fluid))(Tl0); uv0=np.vectorize(lambda T: PropsSI('U','T',float(T),'Q',1,fluid))(Tv0)
ul=np.zeros((2,N,N)); uv=np.zeros((2,N,N))
ql=np.zeros((4,N,N)); qv=np.zeros((4,N,N))
ql[0]=alpha*rhol0; ql[1]=ql[0]*ul[0]; ql[2]=ql[0]*ul[1]; ql[3]=alpha*rhol0*(ul0+.5*(ul[0]**2+ul[1]**2))
qv[0]=av*rhov0; qv[1]=qv[0]*uv[0]; qv[2]=qv[0]*uv[1]; qv[3]=av*rhov0*(uv0+.5*(uv[0]**2+uv[1]**2))

class PhaseEOS:
    def __init__(self,kind): self.kind=kind
    def admissible(self,T,rho):
        if not (Ttrip+1e-6 <= T <= Tcrit-1e-5 and rho>0): return False
        try:
            rl=float(PropsSI('D','T',T,'Q',0,fluid)); rv=float(PropsSI('D','T',T,'Q',1,fluid))
            return rho >= rl*(1-2e-4) if self.kind=='liquid' else rho <= rv*(1+2e-4)
        except Exception: return False
    def state(self,rho,u):
        if rho<=0: raise ValueError(f'{self.kind}: nonpositive density')
        try:
            T=float(PropsSI('T','D',rho,'U',u,fluid))
            if self.admissible(T,rho):
                p=float(PropsSI('P','T',T,'D',rho,fluid)); h=float(PropsSI('H','T',T,'D',rho,fluid)); dr=max(rho*1e-5,1e-6)
                cs=math.sqrt(max((float(PropsSI('P','T',T,'D',rho+dr,fluid))-float(PropsSI('P','T',T,'D',max(rho-dr,1e-9),fluid)))/(2*dr),1e-8))
                return T,p,h,cs
        except Exception:
            pass
        # Separate phase inversion: only samples admissible for this phase are bracketed.
        grid=np.linspace(Ttrip+2e-5,min(Tcrit-2e-5,28.0),44); samples=[]
        for T in grid:
            if not self.admissible(float(T),rho): continue
            try: samples.append((float(T),float(PropsSI('U','T',float(T),'D',rho,fluid))))
            except Exception: pass
        if len(samples)<2: raise ValueError(f'{self.kind}: no admissible EOS temperature bracket for rho={rho}')
        for (a,ua),(b,ub) in zip(samples[:-1],samples[1:]):
            if (ua-u)*(ub-u)<=0:
                for _ in range(42):
                    m=.5*(a+b); um=float(PropsSI('U','T',m,'D',rho,fluid))
                    if (ua-u)*(um-u)<=0: b,ub=m,um
                    else: a,ua=m,um
                T=.5*(a+b); p=float(PropsSI('P','T',T,'D',rho,fluid)); h=float(PropsSI('H','T',T,'D',rho,fluid))
                dr=max(rho*1e-5,1e-6)
                try: cs=math.sqrt(max((float(PropsSI('P','T',T,'D',rho+dr,fluid))-float(PropsSI('P','T',T,'D',max(rho-dr,1e-9),fluid)))/(2*dr),1e-8))
                except Exception: cs=math.sqrt(max(p/rho,1e-8))
                return T,p,h,cs
        raise ValueError(f'{self.kind}: rho,u state outside single-phase inversion domain')
liquid_eos=PhaseEOS('liquid'); vapor_eos=PhaseEOS('vapor')

def primitive(q,a,eos):
    aa=max(float(a),1e-10); rho=float(q[0]/aa); ux=float(q[1]/q[0]); uy=float(q[2]/q[0]); eint=float(q[3]/aa/rho-.5*(ux*ux+uy*uy)); T,p,h,cs=eos.state(rho,eint); return rho,ux,uy,p,T,cs,eint

def hll(qL,aL,qR,aR,eos,axis):
    rL,uL,vL,pL,TL,cL,_=primitive(qL,aL,eos); rR,uR,vR,pR,TR,cR,_=primitive(qR,aR,eos)
    unL,unR=(uL,uR) if axis==0 else (vL,vR)
    if axis==0:
        FL=np.array([rL*uL,rL*uL*uL+pL,rL*uL*vL,(qL[3]/aL+pL)*uL]); FR=np.array([rR*uR,rR*uR*uR+pR,rR*uR*vR,(qR[3]/aR+pR)*uR])
    else:
        FL=np.array([rL*vL,rL*uL*vL,rL*vL*vL+pL,(qL[3]/aL+pL)*vL]); FR=np.array([rR*vR,rR*uR*vR,rR*vR*vR+pR,(qR[3]/aR+pR)*vR])
    sL=min(unL-cL,unR-cR); sR=max(unL+cL,unR+cR)
    return FL if sL>=0 else FR if sR<=0 else (sR*FL-sL*FR+sL*sR*(qR/aR-qL/aL))/(sR-sL)

def alpha_flux(aL,aR,uL,uR):
    u=.5*(uL+uR); return u*aL if u>=0 else u*aR

thermal_closure=InterfacialThermalBalance(fluid=fluid, accommodation=.05, specific_gas_constant=Rspec)
thermal_records=[]
thermal_state={}
def thermal_sources():
    """Evaluate D thermal closure from the current conservative phase states."""
    gx=(np.roll(alpha,-1,axis=0)-np.roll(alpha,1,axis=0))/(2*dx)
    gy=(np.roll(alpha,-1,axis=1)-np.roll(alpha,1,axis=1))/(2*dx)
    area=np.hypot(gx,gy)
    Sl=np.zeros((N,N)); Sv=np.zeros((N,N)); ti=np.full((N,N),np.nan)
    ql_vol=np.zeros((N,N)); qv_vol=np.zeros((N,N)); gamma=np.zeros((N,N)); residual=np.zeros((N,N)); active=area>thermal_closure.area_tolerance
    for i,j in zip(*np.where(active)):
        pl=primitive(ql[:,i,j],alpha[i,j],liquid_eos)
        pv=primitive(qv[:,i,j],av[i,j],vapor_eos)
        dl=float(np.clip(alpha[i,j]/area[i,j],.25*dx,4*dx))
        dv=float(np.clip(av[i,j]/area[i,j],.25*dx,4*dx))
        b=thermal_closure.evaluate(temperature_liquid=pl[4],temperature_vapor=pv[4],
              pressure_vapor=pv[3],distance_liquid=dl,distance_vapor=dv,area_density=float(area[i,j]))
        ti[i,j]=b.interface_temperature; ql_vol[i,j]=b.heat_liquid; qv_vol[i,j]=b.heat_vapor
        gamma[i,j]=b.mass_transfer; residual[i,j]=b.residual
        Sl[i,j]=-b.heat_liquid
        # Stage-D latent/heat balance: the two energy sources sum to -residual.
        Sv[i,j]=b.heat_vapor+b.mass_transfer*b.latent_heat
    thermal_records.append({'active_cells':int(active.sum()),'Ti_min_K':float(np.nanmin(ti[active])) if np.any(active) else None,
        'Ti_max_K':float(np.nanmax(ti[active])) if np.any(active) else None,
        'max_abs_balance_residual_W_m3':float(np.max(np.abs(residual[active]))) if np.any(active) else 0.0,
        'source_energy_rate_W_m3':float(np.sum(Sl+Sv)/active.size)})
    thermal_state.update({'T_interface_K':ti,'q_l_W_m3':ql_vol,'q_v_W_m3':qv_vol,
                          'Gamma_lv_kg_m3_s':gamma,'balance_residual_W_m3':residual})
    return Sl,Sv

def audit_state():
    for i in range(N):
        for j in range(N): primitive(ql[:,i,j],alpha[i,j],liquid_eos); primitive(qv[:,i,j],av[i,j],vapor_eos)

def write_frame(k):
    with (OUT/f'frame_{k:04d}.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n'); w.writerow(['i','j','alpha_l','rho_l','rho_v','T_l_K','T_v_K','p_l_Pa','p_v_Pa','E_l_J_m3','E_v_J_m3','T_interface_K','q_l_W_m3','q_v_W_m3','Gamma_lv_kg_m3_s','balance_residual_W_m3'])
        for i in range(N):
            for j in range(N):
                pl=primitive(ql[:,i,j],alpha[i,j],liquid_eos); pv=primitive(qv[:,i,j],av[i,j],vapor_eos); th=thermal_state
                w.writerow([i,j,alpha[i,j],pl[0],pv[0],pl[4],pv[4],pl[3],pv[3],ql[3,i,j],qv[3,i,j],
                    th['T_interface_K'][i,j],th['q_l_W_m3'][i,j],th['q_v_W_m3'][i,j],
                    th['Gamma_lv_kg_m3_s'][i,j],th['balance_residual_W_m3'][i,j]])

mass0=float((ql[0]+qv[0]).sum()*dx*dx); energy0=float((ql[3]+qv[3]).sum()*dx*dx); mass_l0=float(ql[0].sum()*dx*dx); mass_v0=float(qv[0].sum()*dx*dx); frames=[]
audit_state()
for step in range(steps+1):
    source_El,source_Ev=thermal_sources()
    write_frame(len(frames)); frames.append({'frame':len(frames),'time_s':step*dt,'file':f'frame_{len(frames):04d}.csv'})
    if step==steps: break
    Fl=np.zeros((4,N,N)); Fv=np.zeros_like(Fl); Fa=np.zeros((N,N))
    for i in range(N):
        for j in range(N):
            ip=(i+1)%N; jp=(j+1)%N
            fxL=hll(ql[:,i,j],alpha[i,j],ql[:,ip,j],alpha[ip,j],liquid_eos,0); fyL=hll(ql[:,i,j],alpha[i,j],ql[:,i,jp],alpha[i,jp],liquid_eos,1)
            fxV=hll(qv[:,i,j],av[i,j],qv[:,ip,j],av[ip,j],vapor_eos,0); fyV=hll(qv[:,i,j],av[i,j],qv[:,i,jp],av[i,jp],vapor_eos,1)
            Fl[:,i,j]=alpha[i,j]*fxL; Fv[:,i,j]=av[i,j]*fxV
            pL=primitive(ql[:,i,j],alpha[i,j],liquid_eos); pV=primitive(qv[:,i,j],av[i,j],vapor_eos); pLx=primitive(ql[:,ip,j],alpha[ip,j],liquid_eos); pVx=primitive(qv[:,ip,j],av[ip,j],vapor_eos)
            Fa[i,j]=alpha_flux(alpha[i,j],alpha[ip,j],.5*(pL[1]+pV[1]),.5*(pLx[1]+pVx[1]))
    # Compute y faces from the same old state; apply x and y updates only after
    # all fluxes are available. This avoids a directional predictor hidden in
    # the multidimensional conservative update.
    GyL=np.zeros_like(ql); GyV=np.zeros_like(qv)
    for i in range(N):
        for j in range(N):
            jp=(j+1)%N; GyL[:,i,j]=alpha[i,j]*hll(ql[:,i,j],alpha[i,j],ql[:,i,jp],alpha[i,jp],liquid_eos,1); GyV[:,i,j]=av[i,j]*hll(qv[:,i,j],av[i,j],qv[:,i,jp],av[i,jp],vapor_eos,1)
    ql-=dt/dx*(Fl-np.roll(Fl,1,axis=1)+GyL-np.roll(GyL,1,axis=2)); qv-=dt/dx*(Fv-np.roll(Fv,1,axis=1)+GyV-np.roll(GyV,1,axis=2)); alpha-=dt/dx*(Fa-np.roll(Fa,1,axis=0)); av=1-alpha
    ql[3]+=dt*source_El; qv[3]+=dt*source_Ev
    if np.any(ql[0]<=0) or np.any(qv[0]<=0) or np.any(alpha<=0) or np.any(alpha>=1): raise RuntimeError('positivity or alpha bound failure')
    audit_state()
mass1=float((ql[0]+qv[0]).sum()*dx*dx); energy1=float((ql[3]+qv[3]).sum()*dx*dx)
side={'model':'stage E 2D separated conservative two-fluid solver','fluid':fluid,'closure':'separate liquid/vapor EOS inversions; no rho-E-alpha equilibrium closure','variables':['m_l','m_l*u_l','m_l*v_l','E_l','m_v','m_v*u_v','m_v*v_v','E_v','alpha_l'],'fluxes':'phase-separated HLL x/y fluxes; alpha uses phase-averaged face velocity, not a separately validated u_I closure','sources':{'Schrage':False,'thermal_balance':False,'CSF':False,'RANS_LES':False,'AMR':False},'grid':{'N':N,'dx_m':dx,'dt_s':dt,'steps':steps},'checks':{'mass_initial_kg':mass0,'mass_final_kg':mass1,'mass_relative_change':abs(mass1-mass0)/mass0,'energy_initial_J':energy0,'energy_final_J':energy1,'energy_relative_change':abs(energy1-energy0)/energy0,'liquid_mass_relative_change':abs(float(ql[0].sum()*dx*dx)-mass_l0)/mass_l0,'vapor_mass_relative_change':abs(float(qv[0].sum()*dx*dx)-mass_v0)/mass_v0,'alpha_min':float(alpha.min()),'alpha_max':float(alpha.max()),'eos_inversions':'PASS'},'frames':frames,'next_stage':'couple Gamma_lv consistently into phase mass, momentum, alpha/volume, and energy updates; integrate the tested interface-velocity closure into multidimensional face fluxes; verify full conservative balances before RANS/LES or AMR'}
thermal_max_residual=max((r['max_abs_balance_residual_W_m3'] for r in thermal_records),default=0.0)
side['sources']={'local_thermal_balance':True,'Schrage_latent_term':True,'phase_mass_transfer':False,
                 'thermal_momentum_transfer':False,'CSF':False,'RANS_LES':False,'AMR':False}
side['thermal_balance']={'model':'CoolProp HEOS; bounded local Ti bisection; source terms from current conservative EOS states',
    'equation':'Q_l - Q_v - Gamma_lv*h_fg(Ti) = 0',
    'source_convention':'S_E,l=-Q_l; S_E,v=Q_v+Gamma_lv*h_fg; source sum=-thermal residual',
    'interfacial_area_density':'periodic central-difference |grad(alpha_l)| [1/m]',
    'distance_model':'clip(alpha_l/area, 0.25 dx, 4 dx), clip(alpha_v/area, 0.25 dx, 4 dx)',
    'accommodation':thermal_closure.accommodation,'records':thermal_records,
    'warning':'Gamma_lv enters the latent-heat balance but is not applied as phase mass/volume transfer; this is not a complete evaporation-condensation solver.'}
side['checks']['thermal_balance_residual_max_W_m3']=thermal_max_residual
side['checks']['thermal_balance_active_cells']=max((r['active_cells'] for r in thermal_records),default=0)
side['checks']['thermal_source_energy_rate_W_m3_max_abs']=max((abs(r['source_energy_rate_W_m3']) for r in thermal_records),default=0.0)
(OUT/'sidecar.json').write_text(json.dumps(side,indent=2)); print('STATUS=PASS'); print(f'MASS_RELATIVE_CHANGE={side["checks"]["mass_relative_change"]:.6e}'); print(f'ENERGY_RELATIVE_CHANGE={side["checks"]["energy_relative_change"]:.6e}'); print(f'LIQUID_MASS_RELATIVE_CHANGE={side["checks"]["liquid_mass_relative_change"]:.6e}'); print(f'VAPOR_MASS_RELATIVE_CHANGE={side["checks"]["vapor_mass_relative_change"]:.6e}'); print('SEPARATE_EOS_INVERSION=PASS')
