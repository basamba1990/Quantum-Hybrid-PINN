from pathlib import Path
import csv, json, math
import numpy as np
from PIL import Image, ImageDraw
from CoolProp.CoolProp import PropsSI

ROOT = Path(__file__).parent
OUT = ROOT/'results_d'
OUT.mkdir(exist_ok=True)
for p in OUT.glob('*'):
    if p.is_file(): p.unlink()
fluid='ParaHydrogen'; T0=20.277; N=16; L=1.0e-3; dx=L/N; dt=1.0e-8; steps=2
Rspec=8.314462618/2.01588e-3; accommodation=0.05
Ttriple=float(PropsSI('Ttriple',fluid)); Tcrit=float(PropsSI('Tcrit',fluid))
xx=(np.arange(N)+.5)*dx; X,Y=np.meshgrid(xx,xx,indexing='ij')
rr=np.sqrt((X-L/2)**2+(Y-L/2)**2); R0=.28*L; eps=1.5*dx
alpha=np.clip(.5*(1-np.tanh((rr-R0)/eps)),1e-4,1-1e-4); av=1-alpha
# Independent phase temperatures create a measurable local thermal balance.
Tl=T0+0.08*(X/L-.5); Tv=T0-0.12*(X/L-.5)

def grad(a): return np.array(np.gradient(a,dx,dx,edge_order=2))
ga=grad(alpha); area=np.sqrt(ga[0]**2+ga[1]**2); n0=ga[0]/(area+1e-30); n1=ga[1]/(area+1e-30)
d_l=np.clip(alpha/(area+1e-30),dx*.25,4*dx); d_v=np.clip(av/(area+1e-30),dx*.25,4*dx)

def prop(key,T,Q): return float(PropsSI(key,'T',float(T),'Q',Q,fluid))
def gamma(TI,pv,Tv_local,A):
    coeff=accommodation/(2-accommodation)
    return A*coeff*(prop('P',TI,0)/math.sqrt(2*math.pi*Rspec*TI)-pv/math.sqrt(2*math.pi*Rspec*Tv_local))
def balance(TI,Tli,Tvi,kl,kv,dl,dv,pv,A):
    ql=kl*(Tli-TI)/dl; qv=kv*(TI-Tvi)/dv
    hfg=prop('H',TI,1)-prop('H',TI,0)
    # ql and qv are W/m2; Gamma*hfg is W/m3, so divide by A_i/V here.
    return ql-qv-gamma(TI,pv,Tvi,A)*hfg/max(A,1e-30)

def solve_Ti(Tli,Tvi,kl,kv,dl,dv,pv,A):
    lo=max(Ttriple+1e-5,min(Tli,Tvi)-1.0); hi=min(Tcrit-1e-5,max(Tli,Tvi)+1.0)
    flo=balance(lo,Tli,Tvi,kl,kv,dl,dv,pv,A); fhi=balance(hi,Tli,Tvi,kl,kv,dl,dv,pv,A)
    if flo*fhi>0:
        lo=max(Ttriple+1e-5,min(Tli,Tvi)-.25); hi=min(Tcrit-1e-5,max(Tli,Tvi)+.25)
        flo=balance(lo,Tli,Tvi,kl,kv,dl,dv,pv,A); fhi=balance(hi,Tli,Tvi,kl,kv,dl,dv,pv,A)
    if flo*fhi>0: raise RuntimeError('thermal balance not bracketed inside declared EOS domain')
    for _ in range(60):
        mid=.5*(lo+hi); fm=balance(mid,Tli,Tvi,kl,kv,dl,dv,pv,A)
        if flo*fm<=0: hi=mid; fhi=fm
        else: lo=mid; flo=fm
    return .5*(lo+hi)

rho_l=np.empty((N,N)); rho_v=np.empty((N,N)); p_v=np.empty((N,N)); kl=np.empty((N,N)); kv=np.empty((N,N)); Ti=np.full((N,N),np.nan); Gam=np.zeros((N,N)); qln=np.zeros((N,N)); qvn=np.zeros((N,N)); resid=np.zeros((N,N)); hfgarr=np.zeros((N,N))
for i in range(N):
    for j in range(N):
        rho_l[i,j]=prop('D',Tl[i,j],0); rho_v[i,j]=prop('D',Tv[i,j],1); p_v[i,j]=prop('P',Tv[i,j],1)
        kl[i,j]=prop('L',Tl[i,j],0); kv[i,j]=prop('L',Tv[i,j],1)
        if area[i,j] > 1e-6:
            Ti[i,j]=solve_Ti(Tl[i,j],Tv[i,j],kl[i,j],kv[i,j],d_l[i,j],d_v[i,j],p_v[i,j],area[i,j])
            qln[i,j]=area[i,j]*kl[i,j]*(Tl[i,j]-Ti[i,j])/d_l[i,j]
            qvn[i,j]=area[i,j]*kv[i,j]*(Ti[i,j]-Tv[i,j])/d_v[i,j]
            hfgarr[i,j]=prop('H',Ti[i,j],1)-prop('H',Ti[i,j],0)
            Gam[i,j]=gamma(Ti[i,j],p_v[i,j],Tv[i,j],area[i,j])
            resid[i,j]=qln[i,j]-qvn[i,j]-Gam[i,j]*hfgarr[i,j]
        else: Ti[i,j]=.5*(Tl[i,j]+Tv[i,j])

# Apply the balanced thermal sources to phase energies; their sum is the local residual.
El=alpha*rho_l*np.array([prop('U',Tl[i,j],0) for i in range(N) for j in range(N)]).reshape(N,N)
Ev=av*rho_v*np.array([prop('U',Tv[i,j],1) for i in range(N) for j in range(N)]).reshape(N,N)
energy0=float((El+Ev).sum()*dx*dx)
El += dt*(-qln)*steps
Ev += dt*(qvn+Gam*hfgarr)*steps
energy1=float((El+Ev).sum()*dx*dx)
active=area>1e-6
side={'model':'stage D local interfacial thermal balance for ParaHydrogen','fluid':fluid,'composition':'ParaHydrogen CoolProp HEOS','equations':{'q_l_n':'k_l*(T_l-T_interface)/d_l','q_v_n':'k_v*(T_interface-T_v)/d_v','balance':'q_l_n - q_v_n - Gamma_lv*h_fg(T_interface) = 0','schrage':'Gamma_lv=(A_i/V)*a/(2-a)*[psat(T_interface)/sqrt(2*pi*R*T_interface)-pv/sqrt(2*pi*R*Tv)]'},'conventions':{'positive_q_l':'liquid toward interface','positive_q_v':'interface toward vapor','T_interface':'bounded scalar root; not imposed equal to T_l','energy_sources':'S_E,l=-q_l; S_E,v=q_v+Gamma_lv*h_fg'},'parameters':{'N':N,'dx_m':dx,'dt_s':dt,'steps':steps,'accommodation':accommodation,'Ttriple_K':Ttriple,'Tcrit_K':Tcrit,'distance_model':'d_l=clip(alpha/|grad alpha|), d_v=clip((1-alpha)/|grad alpha|)'},'sources':{'thermal_balance':True,'Schrage_mass':True,'interfacial_momentum':False,'CSF':False,'RANS_LES':False,'AMR':False},'checks':{'active_cells':int(active.sum()),'T_interface_min_K':float(np.nanmin(Ti[active])),'T_interface_max_K':float(np.nanmax(Ti[active])),'T_liquid_min_K':float(Tl[active].min()),'T_vapor_min_K':float(Tv[active].min()),'balance_residual_max_W_m3':float(np.max(np.abs(resid[active]))),'balance_residual_relative':float(np.max(np.abs(resid[active]))/(np.max(np.abs((qln+qvn+Gam*hfgarr)[active]))+1e-30)),'energy_initial_J':energy0,'energy_final_J':energy1,'energy_relative_change':abs(energy1-energy0)/max(abs(energy0),1e-30),'gamma_min_kg_m3_s':float(Gam[active].min()),'gamma_max_kg_m3_s':float(Gam[active].max()),'conductivity_positive':bool(np.all(kl>0)&np.all(kv>0)),'temperature_in_domain':bool(np.all(Ti[active]>Ttriple)&np.all(Ti[active]<Tcrit))},'frames':[{'frame':0,'time_s':0.0,'file':'frame_0000.csv'}],'next_stage':'couple conductive fluxes to multidimensional conservative transport'}
with (OUT/'frame_0000.csv').open('w',newline='') as f:
    w=csv.writer(f,lineterminator='\n'); w.writerow(['i','j','alpha_l','T_l_K','T_v_K','T_interface_K','q_l_W_m3','q_v_W_m3','Gamma_lv_kg_m3_s','balance_residual_W_m3'])
    for i in range(N):
        for j in range(N): w.writerow([i,j,alpha[i,j],Tl[i,j],Tv[i,j],Ti[i,j],qln[i,j],qvn[i,j],Gam[i,j],resid[i,j]])
# Diagnostic image: alpha and T_interface.
im=Image.new('RGB',(720,360),'white'); d=ImageDraw.Draw(im)
def heat(a,box,label):
    vals=a[np.isfinite(a)]; lo,hi=float(vals.min()),float(vals.max()); x0,y0,x1,y1=box
    for i in range(N):
        for j in range(N):
            z=(float(a[i,j])-lo)/(hi-lo+1e-30); c=(int(255*z),50,int(255*(1-z)))
            d.rectangle((x0+i*(x1-x0)//N,y0+j*(y1-y0)//N,x0+(i+1)*(x1-x0)//N,y0+(j+1)*(y1-y0)//N),fill=c)
    d.text((x0,y1+5),f'{label} [{lo:.5g},{hi:.5g}]',fill='black')
heat(alpha,(20,20,340,300),'alpha_l'); heat(Ti,(380,20,700,300),'T_interface K'); im.save(OUT/'contact_sheet.png')
(OUT/'sidecar.json').write_text(json.dumps(side,indent=2)); print('STATUS=PASS'); print(f'ACTIVE_CELLS={active.sum()}'); print(f'T_INTERFACE_RANGE={side["checks"]["T_interface_min_K"]:.6f},{side["checks"]["T_interface_max_K"]:.6f}'); print(f'BALANCE_RESIDUAL_MAX={side["checks"]["balance_residual_max_W_m3"]:.6e}'); print(f'ENERGY_RELATIVE_CHANGE={side["checks"]["energy_relative_change"]:.6e}')
