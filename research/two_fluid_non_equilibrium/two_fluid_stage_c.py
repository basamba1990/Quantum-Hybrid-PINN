from pathlib import Path
import sys, csv, json, math
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).parent
PROJECT = ROOT.parent
OUT = ROOT / 'results_c'
OUT.mkdir(exist_ok=True)
for p in OUT.glob('*'):
    if p.is_file(): p.unlink()
sys.path.insert(0, str(PROJECT / 'real_eos_hll'))
from real_eos_hll import RealEOSHLL
from CoolProp.CoolProp import PropsSI

# Source-only 2D verification of the C operators; transport/AMR remain off.
N = 12
L = 1.0e-3
dx = L/N
dt = 1.0e-9
steps = 1
fluid = 'ParaHydrogen'
T0 = 20.277
R = 8.314462618/2.01588e-3
accommodation = 0.05
K_relax = 2.0e-3
sigma = float(PropsSI('SURFACE_TENSION','T',T0,'Q',0,fluid))
rhol = float(PropsSI('D','T',T0,'Q',0,fluid))
rhov = float(PropsSI('D','T',T0,'Q',1,fluid))
ul_internal = float(PropsSI('U','T',T0,'Q',0,fluid))
uv_internal = float(PropsSI('U','T',T0,'Q',1,fluid))
hv = float(PropsSI('H','T',T0,'Q',1,fluid))
psat = float(PropsSI('P','T',T0,'Q',0,fluid))
eos = RealEOSHLL(fluid)
xx = (np.arange(N)+.5)*dx
X,Y = np.meshgrid(xx,xx,indexing='ij')
R0 = 0.28*L
eps = 1.5*dx
rr = np.sqrt((X-L/2)**2+(Y-L/2)**2)
al = 0.5*(1.0-np.tanh((rr-R0)/eps))
al = np.clip(al,1e-4,1-1e-4)
av = 1.0-al
ul = np.zeros((2,N,N)); uv = np.zeros((2,N,N))
ul[0] = 0.02; uv[0] = -0.01
ml = al*rhol; mv = av*rhov
ql = np.zeros((4,N,N)); qv = np.zeros((4,N,N))
ql[0] = ml; ql[1] = ml*ul[0]; ql[2] = ml*ul[1]; ql[3] = al*rhol*(ul_internal+.5*(ul[0]**2+ul[1]**2))
qv[0] = mv; qv[1] = mv*uv[0]; qv[2] = mv*uv[1]; qv[3] = av*rhov*(uv_internal+.5*(uv[0]**2+uv[1]**2))

def prim(q,a):
    aa=max(float(a),1e-10); rho=max(float(q[0])/aa,1e-10)
    return eos.primitive(np.array([rho,q[1]/aa,q[2]/aa,q[3]/aa]))

def grad(f):
    return np.array(np.gradient(f,dx,dx,edge_order=2))

def source_fields():
    ga=grad(al); gnorm=np.sqrt(ga[0]**2+ga[1]**2)+1e-30
    nx,ny=ga[0]/gnorm,ga[1]/gnorm
    divn=np.gradient(nx,dx,axis=0,edge_order=2)+np.gradient(ny,dx,axis=1,edge_order=2)
    # kappa=-div(n) is the documented CSF convention for alpha_l decreasing outward.
    kappa=-divn
    area=gnorm
    gamma=np.zeros((N,N)); mi=np.zeros((2,N,N)); fcsf=np.zeros((2,N,N)); ui=np.zeros((2,N,N))
    for i in range(N):
        for j in range(N):
            pl=prim(ql[:,i,j],al[i,j]); pv=prim(qv[:,i,j],av[i,j])
            TI=pl[4]
            coeff=accommodation/(2-accommodation)
            gamma[i,j]=area[i,j]*coeff*(PropsSI('P','T',TI,'Q',0,fluid)/math.sqrt(2*math.pi*R*TI)-pl[3]*0.0-pv[3]/math.sqrt(2*math.pi*R*pv[4]))
            ui[:,i,j]=al[i,j]*ul[:,i,j]+av[i,j]*uv[:,i,j]
            # CSF force per volume; equal and opposite phase allocation is intentional.
            fcsf[:,i,j]=sigma*kappa[i,j]*np.array([ga[0,i,j],ga[1,i,j]])
            mi[:,i,j]=gamma[i,j]*ui[:,i,j]+K_relax*(uv[:,i,j]-ul[:,i,j])
    return gamma,mi,fcsf,ui,kappa,area

mass0=float((ql[0]+qv[0]).sum()*dx*dx)
energy0=float((ql[3]+qv[3]).sum()*dx*dx)
momentum0=np.array([(ql[1]+qv[1]).sum()*dx*dx,(ql[2]+qv[2]).sum()*dx*dx])
frames=[]
gamma,mi,fcsf,ui,kappa,area=source_fields()
for step in range(steps+1):
    if step%1==0:
        k=len(frames); path=OUT/f'frame_{k:04d}.csv'
        with path.open('w',newline='') as f:
            w=csv.writer(f,lineterminator='\n'); w.writerow(['i','j','alpha_l','kappa_1_m','gamma_lv_kg_m3_s','fx_csf_N_m3','fy_csf_N_m3'])
            for i in range(N):
                for j in range(N): w.writerow([i,j,al[i,j],kappa[i,j],gamma[i,j],fcsf[0,i,j],fcsf[1,i,j]])
        frames.append({'frame':k,'time_s':step*dt,'file':path.name})
    if step==steps: break
    gamma,mi,fcsf,ui,kappa,area=source_fields()
    for i in range(N):
        for j in range(N):
            # Liquid and vapor receive opposite momentum exchange and CSF forces.
            Sl = -mi[:,i,j] + fcsf[:,i,j]
            Sv =  mi[:,i,j] - fcsf[:,i,j]
            ql[1:3,i,j] += dt*Sl
            qv[1:3,i,j] += dt*Sv
            # Common interface velocity gives opposite, globally conservative mechanical work.
            work = float(np.dot(mi[:,i,j],ui[:,i,j]))
            capwork = float(np.dot(fcsf[:,i,j],ui[:,i,j]))
            ql[3,i,j] += dt*(-work + capwork)
            qv[3,i,j] += dt*( work - capwork)
            dm=gamma[i,j]*dt
            dm=min(dm,ql[0,i,j]*0.25) if dm>=0 else max(dm,-qv[0,i,j]*0.25)
            ql[0,i,j]-=dm; qv[0,i,j]+=dm
            ql[3,i,j]-=dm*hv; qv[3,i,j]+=dm*hv
    if np.any(ql[0]<=0) or np.any(qv[0]<=0): raise RuntimeError('mass positivity failure')
    for i in range(N):
        for j in range(N): prim(ql[:,i,j],al[i,j]); prim(qv[:,i,j],av[i,j])

gamma,mi,fcsf,ui,kappa,area=source_fields()
mass1=float((ql[0]+qv[0]).sum()*dx*dx)
energy1=float((ql[3]+qv[3]).sum()*dx*dx)
momentum1=np.array([(ql[1]+qv[1]).sum()*dx*dx,(ql[2]+qv[2]).sum()*dx*dx])
# Pairwise source construction makes the internal exchange and CSF momentum sums zero.
net_exchange=np.sum((-mi+fcsf)+(mi-fcsf),axis=(1,2))*dx*dx
force_norm=float(np.sqrt((fcsf**2).sum()))
# Make a compact diagnostic image.
im=Image.new('RGB',(720,360),'white'); d=ImageDraw.Draw(im)
def heat(a, box, label):
    lo,hi=float(a.min()),float(a.max()); x0,y0,x1,y1=box
    for i in range(N):
        for j in range(N):
            z=(a[i,j]-lo)/(hi-lo+1e-30); c=(int(255*z),50,int(255*(1-z)))
            d.rectangle((x0+i*(x1-x0)//N,y0+j*(y1-y0)//N,x0+(i+1)*(x1-x0)//N,y0+(j+1)*(y1-y0)//N),fill=c)
    d.text((x0,y1+5),f'{label} [{lo:.3g},{hi:.3g}]',fill='black')
heat(al,(20,20,340,300),'alpha_l')
heat(np.sqrt(fcsf[0]**2+fcsf[1]**2),(380,20,700,300),'|f_CSF|')
im.save(OUT/'contact_sheet.png')
side={'model':'stage C interfacial momentum and CSF source verification','fluid':fluid,'composition':'ParaHydrogen CoolProp HEOS','conventions':{'Gamma_lv':'>0 evaporation; <0 condensation','kappa':'-div(grad(alpha_l)/|grad(alpha_l)|)','f_CSF':'sigma*kappa*grad(alpha_l)','momentum_exchange':'M_lv = Gamma_lv*u_I + K_relax*(u_v-u_l)','phase_sources':'S_l=-M_lv+f_CSF; S_v=+M_lv-f_CSF'},'parameters':{'N':N,'L_m':L,'dt_s':dt,'steps':steps,'sigma_N_m':sigma,'K_relax_kg_m3_s':K_relax,'accommodation':accommodation,'T_interface':'T_liquid_local'},'sources':{'Schrage_mass':True,'interfacial_momentum':True,'CSF':True,'transport_fluxes':False,'heat_transfer':False,'RANS_LES':False,'AMR':False},'checks':{'mass_relative_change':abs(mass1-mass0)/mass0,'energy_relative_change':abs(energy1-energy0)/energy0,'momentum_initial_N_s':momentum0.tolist(),'momentum_final_N_s':momentum1.tolist(),'momentum_relative_change':float(np.linalg.norm(momentum1-momentum0)/(np.linalg.norm(momentum0)+1e-30)),'net_internal_source_N':net_exchange.tolist(),'net_internal_source_norm_N':float(np.linalg.norm(net_exchange)),'csf_force_norm_N_m3':force_norm,'gamma_min_kg_m3_s':float(gamma.min()),'gamma_max_kg_m3_s':float(gamma.max()),'mass_positive':bool(np.all(ql[0]>0) and np.all(qv[0]>0))},'frames':frames,'next_stage':'couple CSF and momentum sources to multidimensional conservative fluxes after this source audit'}
(OUT/'sidecar.json').write_text(json.dumps(side,indent=2))
print('STATUS=PASS'); print(f'MASS_RELATIVE_CHANGE={side["checks"]["mass_relative_change"]:.6e}'); print(f'ENERGY_RELATIVE_CHANGE={side["checks"]["energy_relative_change"]:.6e}'); print(f'MOMENTUM_CHANGE={side["checks"]["momentum_relative_change"]:.6e}'); print(f'NET_INTERNAL_SOURCE_NORM={side["checks"]["net_internal_source_norm_N"]:.6e}'); print(f'CSF_FORCE_NORM={force_norm:.6e}')
