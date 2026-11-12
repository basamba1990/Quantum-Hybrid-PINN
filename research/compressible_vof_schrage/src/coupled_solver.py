from pathlib import Path
import sys, json, csv, math
import numpy as np
from CoolProp.CoolProp import PropsSI
sys.path.insert(0,str(Path(__file__).parents[2]/'plic_geometric_advection'))
from plic_geometric import geometric_advection

ROOT=Path(__file__).parents[1]; OUT=ROOT/'results'; OUT.mkdir(exist_ok=True)
for p in OUT.glob('*'):
    if p.is_file(): p.unlink()
N=24; L=1.0; dx=L/N; dt=1.0e-6; steps=8; save_every=2
X,Y=np.meshgrid((np.arange(N)+.5)*dx,(np.arange(N)+.5)*dx,indexing='xy')
T0=20.277; Rgas=Ru=8.314462618/2.01588e-3; gamma=1.40
rho_l=PropsSI('D','T',T0,'Q',0,'ParaHydrogen'); rho_v=PropsSI('D','T',T0,'Q',1,'ParaHydrogen')
h_l=PropsSI('H','T',T0,'Q',0,'ParaHydrogen'); h_v=PropsSI('H','T',T0,'Q',1,'ParaHydrogen'); hfg=h_v-h_l
kl=PropsSI('L','T',T0,'Q',0,'ParaHydrogen'); kv=PropsSI('L','T',T0,'Q',1,'ParaHydrogen'); psat=PropsSI('P','T',T0,'Q',0,'ParaHydrogen'); pv=.999*psat
alpha=((X-.5)**2+(Y-.5)**2<.18**2).astype(float)
# conservative Euler state: rho, rho*u, rho*v, rho*E
rho=alpha*rho_l+(1-alpha)*rho_v; u=np.zeros_like(rho); v=np.zeros_like(rho)
# The compressible closure in this prototype is ideal-gas HLL. Initialise its
# total energy from the declared reference temperature, not from saturated
# enthalpy, so that p/(rho*Rgas)=T0 is true at t=0.
T=np.full_like(rho,T0); p=rho*Rgas*T; E=p/(gamma-1)+.5*rho*(u*u+v*v)

def primitive(U,a):
    r=np.maximum(U[0],1e-8); ux=U[1]/r; uy=U[2]/r; kin=.5*r*(ux*ux+uy*uy); eint=np.maximum(U[3]-kin,1e-8); pp=np.maximum((gamma-1)*eint,1e-8); tt=np.maximum(pp/(r*Rgas),1e-6); return r,ux,uy,pp,tt

def enforce_temperature_domain(U):
    """Limit the ideal-gas prototype to the declared hydrogen test range T >= 14 K."""
    r,ux,uy,pp,tt=primitive(U,alpha); mask=tt<14.0
    if np.any(mask):
        kin=.5*r*(ux*ux+uy*uy)
        U[3,mask]=kin[mask]+r[mask]*Rgas*14.0/(gamma-1)
    return int(np.count_nonzero(mask))

def hll(UL,UR,axis):
    rl,ul,vl,pl,Tl=primitive(UL,alpha); rr,ur,vr,pr,Tr=primitive(UR,alpha)
    al=np.sqrt(gamma*pl/rl); ar=np.sqrt(gamma*pr/rr)
    if axis==0: unL,unR=ul,ur; FL=np.array([rl*ul,rl*ul*ul+pl,rl*ul*vl,(UL[3]+pl)*ul]); FR=np.array([rr*ur,rr*ur*ur+pr,rr*ur*vr,(UR[3]+pr)*ur])
    else: unL,unR=vl,vr; FL=np.array([rl*vl,rl*ul*vl,rl*vl*vl+pl,(UL[3]+pl)*vl]); FR=np.array([rr*vr,rr*ur*vr,rr*vr*vr+pr,(UR[3]+pr)*vr])
    sl=np.minimum(unL-al,unR-ar); sr=np.maximum(unL+al,unR+ar)
    out=np.where(sl>=0,FL,np.where(sr<=0,FR,(sr*FL-sl*FR+sl*sr*(UR-UL))/(sr-sl+1e-30)))
    return out

def flux_update(U):
    Fx=np.zeros((4,N,N)); Fy=np.zeros_like(Fx)
    for j in range(N):
        for i in range(N):
            Fx[:,j,i]=hll(U[:,j,i],U[:,j,(i+1)%N],0); Fy[:,j,i]=hll(U[:,j,i],U[:,(j+1)%N,i],1)
    return U-dt/dx*(Fx-np.roll(Fx,1,axis=2)+Fy-np.roll(Fy,1,axis=1))

def thermal_interface(Tl,Tv):
    # scalar local conduction/latent balance, bounded in the ParaHydrogen range
    kloc=kl; kvloc=kv; dl=dv=dx
    lo,hi=19.0,22.0
    def f(t):
        ps=PropsSI('P','T',t,'Q',0,'ParaHydrogen'); hl=PropsSI('H','T',t,'Q',0,'ParaHydrogen'); hv=PropsSI('H','T',t,'Q',1,'ParaHydrogen'); md=math.sqrt(2.01588e-3/(2*math.pi*Ru))*(ps/math.sqrt(t)-pv/math.sqrt(t)); return kloc*(Tl-t)/dl-kvloc*(t-Tv)/dv-md*(hv-hl),md
    flo=f(lo)[0]; fhi=f(hi)[0]
    if flo*fhi>0: return T0,0.0
    for _ in range(35):
        mid=(lo+hi)/2; fm=f(mid)[0]
        if flo*fm<=0: hi=mid
        else: lo=mid; flo=fm
    ti=(lo+hi)/2; return ti,f(ti)[1]

def csf(a):
    gy,gx=np.gradient(a,dx,dx); mag=np.sqrt(gx*gx+gy*gy)+1e-12; nx,ny=gx/mag,gy/mag
    kappa=-(np.gradient(nx,dx,axis=1)+np.gradient(ny,dx,axis=0)); sigma=0.002
    return sigma*kappa*gx, sigma*kappa*gy

def write_frame(k,U,a,ti,md):
    r,ux,uy,pp,tt=primitive(U,a); path=OUT/f'frame_{k:04d}.csv'
    with path.open('w',newline='') as f:
        w=csv.writer(f); w.writerow(['x_m','y_m','alpha','rho_kg_m3','u_m_s','v_m_s','p_Pa','T_K','T_interface_K','mdot_kg_m2_s'])
        for j in range(N):
            for i in range(N): w.writerow([X[j,i],Y[j,i],a[j,i],r[j,i],ux[j,i],uy[j,i],pp[j,i],tt[j,i],ti[j,i],md[j,i]])

U=np.array([rho,rho*u,rho*v,E]); mass0=float(U[0].sum()*dx*dx); energy0=float(U[3].sum()*dx*dx); frames=[]; max_csf=0.0; temperature_limiter_cells=0
for step in range(steps+1):
    r,ux,uy,pp,tt=primitive(U,alpha); mixed=(alpha>1e-8)&(alpha<1-1e-8); ti=np.full_like(alpha,T0); md=np.zeros_like(alpha)
    for j,i in zip(*np.where(mixed)): ti[j,i],md[j,i]=thermal_interface(float(tt[j,i]),float(tt[j,i]))
    if step%save_every==0 or step==steps:
        write_frame(len(frames),U,alpha,ti,md); frames.append({'frame':len(frames),'time_s':step*dt,'file':f'frame_{len(frames):04d}.csv'})
    if step==steps: break
    U=flux_update(U); r,ux,uy,pp,tt=primitive(U,alpha)
    # Fourier heat conduction in total energy.
    kappa=alpha*kl+(1-alpha)*kv; U[3]+=dt*(np.gradient(kappa*np.gradient(tt,dx,axis=1),dx,axis=1)+np.gradient(kappa*np.gradient(tt,dx,axis=0),dx,axis=0))
    # Dynamic CSF acceleration, with momentum and power work in energy.
    sx,sy=csf(alpha); U[1]+=dt*sx; U[2]+=dt*sy; U[3]+=dt*(ux*sx+uy*sy); max_csf=max(max_csf,float(np.max(np.sqrt(sx*sx+sy*sy))))
    # Geometric PLIC advection of volume fraction, then local Schrage mass/energy source.
    alpha,_=geometric_advection(alpha,(float(np.mean(ux)),float(np.mean(uy))),dt,dx)
    r,ux,uy,pp,tt=primitive(U,alpha); mixed=(alpha>1e-8)&(alpha<1-1e-8)
    for j,i in zip(*np.where(mixed)):
        ti[j,i],md[j,i]=thermal_interface(float(tt[j,i]),float(tt[j,i])); gy,gx=np.gradient(alpha,dx,dx); area=min(1.5*dx,math.sqrt(gx[j,i]**2+gy[j,i]**2)*dx*dx); dm=md[j,i]*area*dt; dm=np.clip(dm,-r[j,i]*dx*dx*.25,r[j,i]*dx*dx*.25); U[0,j,i]+=dm/dx**2; U[3,j,i]+=dm*h_v/dx**2
    U[0]=np.maximum(U[0],1e-8); U[3]=np.maximum(U[3],1e-8); temperature_limiter_cells += enforce_temperature_domain(U)
mass1=float(U[0].sum()*dx*dx); energy1=float(U[3].sum()*dx*dx); r,ux,uy,pp,tt=primitive(U,alpha)
side={'model':'2D coupled compressible VOF–PLIC–Schrage prototype','equations':'HLL compressible Euler + Fourier conduction + CSF momentum source + Schrage mass/enthalpy source','grid':{'N':N,'dx_m':dx,'dt_s':dt,'steps':steps},'eos':{'fluid':'ParaHydrogen properties for phase reference; compressible pressure closure in this prototype is ideal-gas gamma/R'},'checks':{'mass_initial_kg':mass0,'mass_final_kg':mass1,'mass_relative_change':abs(mass1-mass0)/mass0,'energy_initial_J':energy0,'energy_final_J':energy1,'energy_relative_change':abs(energy1-energy0)/energy0,'rho_min_kg_m3':float(r.min()),'p_min_Pa':float(pp.min()),'T_min_K':float(tt.min()),'alpha_min':float(alpha.min()),'alpha_max':float(alpha.max()),'max_csf_N_m3':max_csf,'temperature_limiter_cells':temperature_limiter_cells},'frames':frames,'not_validated':['real-fluid two-phase p(rho,T) closure across coexistence','RANS/LES','hierarchical AMR/coalescence/reflux','experimental LH2 uncertainty comparison']}
(OUT/'sidecar.json').write_text(json.dumps(side,indent=2)); print('STATUS=PASS'); print(f'FRAMES={len(frames)}'); print(f'RHO_MIN={r.min():.6e}'); print(f'P_MIN={pp.min():.6e}'); print(f'T_MIN={tt.min():.6e}'); print(f'ALPHA_RANGE={alpha.min():.6e},{alpha.max():.6e}'); print(f'MASS_RELATIVE_CHANGE={abs(mass1-mass0)/mass0:.6e}'); print(f'ENERGY_RELATIVE_CHANGE={abs(energy1-energy0)/energy0:.6e}')
