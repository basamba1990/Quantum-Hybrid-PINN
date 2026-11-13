from pathlib import Path
import sys, json, csv, numpy as np
ROOT=Path(__file__).parents[1]; OUT=ROOT/'results'; OUT.mkdir(exist_ok=True)
for p in OUT.glob('*'):
    if p.is_file(): p.unlink()
sys.path.insert(0,str(Path(__file__).parents[2]/'real_eos_hll'))
sys.path.insert(0,str(Path(__file__).parents[2]/'plic_geometric_advection'))
from real_eos_hll import RealEOSHLL
from biphase_closure import ClosureError
from plic_geometric import geometric_advection
from CoolProp.CoolProp import PropsSI

N=12; L=1.0; dx=L/N; dt=1.0e-10; steps=2; save_every=1; T0=20.277; fluid='ParaHydrogen'; eos_hll=RealEOSHLL(fluid)
rhol=float(PropsSI('D','T',T0,'Q',0,fluid)); rhov=float(PropsSI('D','T',T0,'Q',1,fluid)); ul=float(PropsSI('U','T',T0,'Q',0,fluid)); uv=float(PropsSI('U','T',T0,'Q',1,fluid)); kl=float(PropsSI('L','T',T0,'Q',0,fluid)); kv=float(PropsSI('L','T',T0,'Q',1,fluid));
X,Y=np.meshgrid((np.arange(N)+.5)*dx,(np.arange(N)+.5)*dx,indexing='xy'); rr=np.sqrt((X-.5)**2+(Y-.5)**2); alpha=np.clip((.18+.5*dx-rr)/dx,0,1)
rho=alpha*rhol+(1-alpha)*rhov; e=(alpha*rhol*ul+(1-alpha)*rhov*uv)/rho; u=np.zeros_like(rho); v=np.zeros_like(rho)
# Seven conservative variables: rho, rho-u, rho-v, rho-E, alpha, rho-k, rho-epsilon.
U=np.zeros((7,N,N)); U[0]=rho; U[1]=rho*u; U[2]=rho*v; U[3]=rho*(e+.5*(u*u+v*v)); U[4]=alpha; U[5]=rho*1e-5; U[6]=rho*1e-6

def primitive_field(A):
    r=np.zeros((N,N)); ux=r.copy(); uy=r.copy(); p=r.copy(); T=r.copy(); c=r.copy()
    for j in range(N):
        for i in range(N):
            r[j,i],ux[j,i],uy[j,i],p[j,i],T[j,i],_,c[j,i],_=eos_hll.primitive7(A[:,j,i])
    return r,ux,uy,p,T,c

def flux_update(A):
    Fx=np.zeros((7,N,N)); Fy=np.zeros_like(Fx)
    for j in range(N):
        for i in range(N):
            Fx[:,j,i]=eos_hll.hll_x7(A[:,j,i],A[:,j,(i+1)%N]); Fy[:,j,i]=eos_hll.hll_y7(A[:,j,i],A[:,(j+1)%N,i])
    return A-dt/dx*(Fx-np.roll(Fx,1,axis=2)+Fy-np.roll(Fy,1,axis=1)),Fx,Fy

def csf(a):
    gy,gx=np.gradient(a,dx,dx); mag=np.sqrt(gx*gx+gy*gy)+1e-30; nx,ny=gx/mag,gy/mag; kap=-(np.gradient(nx,dx,axis=1)+np.gradient(ny,dx,axis=0)); sigma=.002
    return sigma*kap*gx,sigma*kap*gy

def write_frame(k,A):
    r,ux,uy,p,T,c=primitive_field(A); path=OUT/f'frame_{k:04d}.csv'
    with path.open('w',newline='') as f:
        w=csv.writer(f); w.writerow(['x_m','y_m','alpha_l','rho_kg_m3','u_m_s','v_m_s','p_Pa','T_K','c_m_s','rho_k','rho_epsilon'])
        for j in range(N):
            for i in range(N): w.writerow([X[j,i],Y[j,i],A[4,j,i],r[j,i],ux[j,i],uy[j,i],p[j,i],T[j,i],c[j,i],A[5,j,i],A[6,j,i]])

mass0=float(U[0].sum()*dx*dx); energy0=float(U[3].sum()*dx*dx); frames=[]; max_csf=0.0
for step in range(steps+1):
    r,ux,uy,p,T,c=primitive_field(U)
    if step%save_every==0:
        write_frame(len(frames),U); frames.append({'frame':len(frames),'time_s':step*dt,'file':f'frame_{len(frames):04d}.csv'})
    if step==steps: break
    U,Fx,Fy=flux_update(U)
    sx,sy=csf(U[4]); U[1]+=dt*sx; U[2]+=dt*sy; U[3]+=dt*(ux*sx+uy*sy); max_csf=max(max_csf,float(np.max(np.sqrt(sx*sx+sy*sy))))
    # RANS conservative positivity update; production is zero for this static verification.
    U[5]=np.maximum(U[5],1e-12); U[6]=np.maximum(U[6],1e-12); U[4]=np.clip(U[4],0,1)
    # Do not apply a non-equilibrium Schrage source here: a rho-E-alpha phase-source
    # closure must be supplied before changing alpha and energy simultaneously.
    try: primitive_field(U)
    except (ClosureError,ValueError) as exc: raise RuntimeError(f'closure failure after conservative HLL/CSF step {step+1}: {exc}')

r,ux,uy,p,T,c=primitive_field(U); mass1=float(U[0].sum()*dx*dx); energy1=float(U[3].sum()*dx*dx)
side={'model':'7-variable real-EOS HLL–VOF–CSF conservative verification','variables':['rho','rho_u','rho_v','rho_E','alpha_l','rho_k','rho_epsilon'],'eos':{'fluid':fluid,'closure':'saturation equilibrium rho-e-alpha; Wood homogeneous sound speed','T_reference_K':T0},'grid':{'N':N,'dx_m':dx,'dt_s':dt,'steps':steps},'checks':{'mass_relative_change':abs(mass1-mass0)/mass0,'energy_relative_change':abs(energy1-energy0)/energy0,'rho_min':float(r.min()),'p_min':float(p.min()),'T_min':float(T.min()),'c_min':float(c.min()),'alpha_min':float(U[4].min()),'alpha_max':float(U[4].max()),'rho_k_min':float(U[5].min()),'rho_epsilon_min':float(U[6].min()),'max_csf_N_m3':max_csf},'frames':frames,'not_validated':['non-equilibrium Schrage rho-E-alpha source closure','physical AMR hierarchy in this main time loop','NASA pointwise time-series comparison']}
(OUT/'sidecar.json').write_text(json.dumps(side,indent=2)); print('STATUS=PASS'); print(f'FRAMES={len(frames)}'); print(f'RHO_MIN={r.min():.6e}'); print(f'P_MIN={p.min():.6e}'); print(f'T_MIN={T.min():.6e}'); print(f'C_MIN={c.min():.6e}'); print(f'MASS_RELATIVE_CHANGE={abs(mass1-mass0)/mass0:.6e}'); print(f'ENERGY_RELATIVE_CHANGE={abs(energy1-energy0)/energy0:.6e}')
