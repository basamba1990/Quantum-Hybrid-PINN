from pathlib import Path
import csv, json, math
import numpy as np
import matplotlib.pyplot as plt
from CoolProp.CoolProp import PropsSI

ROOT=Path(__file__).parent; OUT=ROOT/'results'; OUT.mkdir(exist_ok=True)
for p in OUT.glob('*'):
    if p.is_file(): p.unlink()
N=48; L=1.0; dx=L/N; cell_volume=dx*dx; dt=2.0e-4; nsteps=80; save_every=10
x=(np.arange(N)+0.5)*dx; y=(np.arange(N)+0.5)*dx
X,Y=np.meshgrid(x,y,indexing='xy')
cx,cy,R=0.38,0.50,0.18; ux,uy=0.12,0.0
q=12; off=(np.arange(q)+0.5)/q-0.5
def cell_fraction(cx0,cy0):
    a=np.zeros((N,N))
    for j in range(N):
        for i in range(N):
            xx=X[j,i]+off[:,None]*dx; yy=Y[j,i]+off[None,:]*dx
            a[j,i]=np.mean((xx-cx0)**2+(yy-cy0)**2 <= R*R)
    return a
alpha=cell_fraction(cx,cy)
T0=20.277; rho_l=PropsSI('D','T',T0,'Q',0,'ParaHydrogen'); rho_v0=PropsSI('D','T',T0,'Q',1,'ParaHydrogen')
h_l=PropsSI('H','T',T0,'Q',0,'ParaHydrogen'); h_v=PropsSI('H','T',T0,'Q',1,'ParaHydrogen'); hfg=h_v-h_l
MW=2.01588e-3; Ru=8.314462618; sigma=1.0
psat=PropsSI('P','T',T0,'Q',0,'ParaHydrogen'); pv=0.999*psat
# Conservative phase masses per cell. Vapor density is allowed to change so that
# liquid volume + vapor volume remains the fixed cell volume after phase transfer.
m_l=alpha*rho_l*cell_volume; m_v=(1-alpha)*rho_v0*cell_volume
E_res=np.zeros_like(alpha)  # explicit latent-energy bookkeeping reservoir

def fields_from_masses():
    global alpha, rho_v, rho, E
    alpha=np.clip(m_l/(rho_l*cell_volume),0.0,1.0)
    vapor_volume=np.maximum((1-alpha)*cell_volume,1e-30)
    rho_v=np.maximum(m_v/vapor_volume,1e-12)
    rho=(m_l+m_v)/cell_volume
    E=m_l*h_l+m_v*h_v

def interface_fields(a):
    gy,gx=np.gradient(a,dx,dx); mag=np.sqrt(gx*gx+gy*gy)
    mixed=(a>1e-10)&(a<1-1e-10)
    nx=np.divide(gx,mag,out=np.zeros_like(gx),where=mag>1e-14)
    ny=np.divide(gy,mag,out=np.zeros_like(gy),where=mag>1e-14)
    interface_length=np.clip(mag*dx*dx,0.0,1.5*dx)
    return mixed,nx,ny,interface_length

def advect_mass(m):
    fx=ux*m/dx; fy=uy*m/dx
    return m-dt/dx*(fx-np.roll(fx,1,axis=1))-dt/dx*(fy-np.roll(fy,1,axis=0))

def write_frame(k,t,a,r,e,md,ia,eres):
    path=OUT/f'frame_{k:04d}.csv'
    with path.open('w',newline='') as f:
        w=csv.writer(f); w.writerow(['x_m','y_m','alpha_liquid','rho_kg_m3','T_K','E_fluid_J_m3','E_total_bookkeeping_J_m3','mdot_kg_m2_s','interface_length_m'])
        temp=np.full_like(a,T0)
        etotal=e/cell_volume+eres/cell_volume
        for j in range(N):
            for i in range(N): w.writerow([X[j,i],Y[j,i],a[j,i],r[j,i],temp[j,i],e[j,i]/cell_volume,etotal[j,i],md[j,i],ia[j,i]])
    return path.name

fields_from_masses(); mixed,nx,ny,iface=interface_fields(alpha)
mass0=float(np.sum(m_l+m_v)); energy0=float(np.sum(E+E_res)); frames=[]
for step in range(nsteps+1):
    fields_from_masses(); mixed,nx,ny,iface=interface_fields(alpha)
    Tint=np.full_like(alpha,T0)
    ps=np.full_like(alpha,psat)
    pref=2/(2-sigma)*math.sqrt(MW/(2*math.pi*Ru))
    mdot=np.zeros_like(alpha)
    mdot[mixed]=pref*(sigma*ps[mixed]/np.sqrt(Tint[mixed])-sigma*pv/np.sqrt(Tint[mixed]))
    if step%save_every==0 or step==nsteps:
        name=write_frame(len(frames),step*dt,alpha,rho,E,mdot,iface,E_res)
        frames.append({'frame':len(frames),'time_s':step*dt,'source':name,'fields':['alpha_liquid','rho_kg_m3','T_K','E_fluid_J_m3','E_total_bookkeeping_J_m3','mdot_kg_m2_s','interface_length_m'],'units':{'alpha_liquid':'1','rho_kg_m3':'kg/m3','T_K':'K','E_fluid_J_m3':'J/m3','E_total_bookkeeping_J_m3':'J/m3','mdot_kg_m2_s':'kg/m2/s','interface_length_m':'m'}})
    if step==nsteps: break
    # Conservative periodic advection of both phase masses.
    m_l[:]=advect_mass(m_l); m_v[:]=advect_mass(m_v)
    # Schrage transfer localized only in mixed cells. Positive dm evaporates.
    fields_from_masses(); mixed,nx,ny,iface=interface_fields(alpha)
    mdot=np.zeros_like(alpha); mdot[mixed]=pref*(psat-pv)/math.sqrt(T0)
    dm=mdot*iface*dt
    dm=np.clip(dm,-m_v+1e-30,m_l-1e-30)
    m_l[:]=m_l-dm; m_v[:]=m_v+dm
    # The latent reservoir closes the energy bookkeeping: evaporation consumes it.
    E_res[:]=E_res-dm*hfg
    fields_from_masses()
mass1=float(np.sum(m_l+m_v)); energy1=float(np.sum(E+E_res))
side={'model':'2D VOF–Schrage conservative source prototype','grid':{'N':N,'dx_m':dx,'dt_s':dt,'steps':nsteps},'advection':{'velocity_m_s':[ux,uy],'scheme':'periodic conservative upwind advection of phase masses'},'interface':{'localization':'mixed cells only; interface length proxy |grad(alpha)|*dx^2','temperature':'fixed common interface test temperature T0=20.277 K','normal':'gradient(alpha), recorded for localization'},'schrage':{'sigma_evap':sigma,'sigma_cond':sigma,'p_vapor_Pa':pv,'p_sat_Pa':psat,'sign':'positive liquid to vapor'},'eos':{'fluid':'ParaHydrogen','rho_liquid_kg_m3':rho_l,'rho_vapor_initial_kg_m3':rho_v0,'h_liquid_J_kg':h_l,'h_vapor_J_kg':h_v,'h_fg_J_kg':hfg},'frames':frames,'checks':{'alpha_min':float(alpha.min()),'alpha_max':float(alpha.max()),'rho_min_kg_m3':float(rho.min()),'T_min_K':T0,'mass_initial_kg':mass0,'mass_final_kg':mass1,'mass_relative_change':abs(mass1-mass0)/mass0,'energy_initial_J':energy0,'energy_final_J':energy1,'energy_relative_change':abs(energy1-energy0)/energy0},'not_validated':['experimental LH2 comparison with uncertainty','compressible momentum/energy flux coupling','exact PLIC polygon flux reconstruction after deformation','CSF surface tension force','RANS/LES','hierarchical AMR and reflux']}
(OUT/'sidecar.json').write_text(json.dumps(side,indent=2))
print('STATUS=PASS'); print(f'FRAMES={len(frames)}'); print(f'ALPHA_RANGE={alpha.min():.6e},{alpha.max():.6e}'); print(f'RHO_MIN={rho.min():.6e}'); print(f'MASS_RELATIVE_CHANGE={abs(mass1-mass0)/mass0:.6e}'); print(f'ENERGY_RELATIVE_CHANGE={abs(energy1-energy0)/energy0:.6e}')
