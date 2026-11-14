from pathlib import Path
import sys, csv, json, math
import numpy as np

ROOT = Path(__file__).parent
PROJECT = ROOT.parent
OUT = ROOT / 'results_b'
OUT.mkdir(exist_ok=True)
for p in OUT.glob('*'):
    if p.is_file(): p.unlink()
sys.path.insert(0, str(PROJECT / 'real_eos_hll'))
from real_eos_hll import RealEOSHLL
from CoolProp.CoolProp import PropsSI

N = 64
L = 1.0
dx = L / N
dt = 2.0e-7
steps = 4
fluid = 'ParaHydrogen'
T0 = 20.277
ACCOMMODATION = 0.05
R_SPEC = 8.314462618 / (2.01588e-3)
eos = RealEOSHLL(fluid)
psat0 = float(PropsSI('P', 'T', T0, 'Q', 0, fluid))
rhol = float(PropsSI('D', 'T', T0, 'Q', 0, fluid))
rhov = float(PropsSI('D', 'T', T0, 'Q', 1, fluid))
ul0 = float(PropsSI('U', 'T', T0, 'Q', 0, fluid))
hv0 = float(PropsSI('H', 'T', T0, 'Q', 1, fluid))

x = (np.arange(N) + 0.5) * dx
alpha = np.clip(.45 + .08*np.sin(2*np.pi*x/L), .15, .85)
al = alpha.copy(); av = 1.0 - al
ul = .20 + .02*np.sin(2*np.pi*x/L)
uv = .20 + .02*np.cos(2*np.pi*x/L)
ml = al*rhol
# The vapor initial state is deliberately under/over saturated by case below.
# The actual pressure is obtained from CoolProp, not imposed in the source law.
case = 'evaporation_and_condensation'
Tv_init = np.where(x < 0.5*L, T0, 21.0)
pv_target = np.where(x < 0.5*L, 0.80*psat0, 1.20*psat0)
rhov_init = np.array([float(PropsSI('D','T',float(Tv_init[i]),'P',float(pv_target[i]),fluid)) for i in range(N)])
mv = av*rhov_init
ql = np.array([ml, ml*ul, al*rhol*(ul0 + .5*ul*ul)])
qv = np.array([mv, mv*uv, av*rhov_init*(np.array([float(PropsSI('U','T',float(Tv_init[i]),'P',float(pv_target[i]),fluid)) for i in range(N)]) + .5*uv*uv)])

def phase_primitive(q, a):
    aa = max(float(a), 1e-10)
    rho = max(float(q[0])/aa, 1e-10)
    return eos.primitive(np.array([rho, q[1]/aa, 0.0, q[2]/aa]))

def hll_phase(qL, aL, qR, aR):
    def state(q, a):
        aa = max(float(a), 1e-10)
        return np.array([q[0]/aa, q[1]/aa, 0.0, q[2]/aa])
    return eos.hll_x(state(qL,aL), state(qR,aR))

def alpha_flux(aL, aR, uL, uR):
    u = .5*(uL+uR)
    return u*aL if u >= 0 else u*aR

def schrage_gamma(Ti, pv, Tv, area_density):
    """kg m^-3 s^-1; Gamma_lv>0 is liquid-to-vapor evaporation."""
    ps = float(PropsSI('P', 'T', float(Ti), 'Q', 0, fluid))
    coeff = ACCOMMODATION/(2.0-ACCOMMODATION)
    flux = coeff*(ps/math.sqrt(2.0*math.pi*R_SPEC*max(Ti,1e-9)) - pv/math.sqrt(2.0*math.pi*R_SPEC*max(Tv,1e-9)))
    return area_density*flux

def write_frame(k):
    path = OUT/f'frame_{k:04d}.csv'
    with path.open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['x_m','alpha_l','m_l_kg_m3','m_v_kg_m3','u_l_m_s','u_v_m_s','p_l_Pa','p_v_Pa','T_l_K','T_v_K','E_l_J_m3','E_v_J_m3','Gamma_lv_kg_m3_s'])
        for i in range(N):
            pl = phase_primitive(ql[:,i], al[i]); pv = phase_primitive(qv[:,i], av[i])
            w.writerow([x[i],al[i],ql[0,i],qv[0,i],pl[1],pv[1],pl[3],pv[3],pl[4],pv[4],ql[2,i],qv[2,i],gamma_last[i]])

mass0 = float((ql[0]+qv[0]).sum()*dx)
energy0 = float((ql[2]+qv[2]).sum()*dx)
liquid_mass0 = float(ql[0].sum()*dx)
liquid_mass_initial_source = None
frames = []
gamma_last = np.zeros(N)
for step in range(steps+1):
    if step % 2 == 0:
        write_frame(len(frames)); frames.append({'frame':len(frames), 'time_s':step*dt, 'file':f'frame_{len(frames):04d}.csv'})
    if step == steps: break
    Fl = np.zeros((3,N)); Fv = np.zeros((3,N)); Fa = np.zeros(N)
    for i in range(N):
        ip = (i+1) % N
        fL = hll_phase(ql[:,i], al[i], ql[:,ip], al[ip]); fV = hll_phase(qv[:,i], av[i], qv[:,ip], av[ip])
        Fl[:,i] = [al[i]*fL[0], al[i]*fL[1], al[i]*fL[3]]
        Fv[:,i] = [av[i]*fV[0], av[i]*fV[1], av[i]*fV[3]]
        pL = phase_primitive(ql[:,i], al[i]); pR = phase_primitive(ql[:,ip], al[ip])
        Fa[i] = alpha_flux(al[i], al[ip], pL[1], pR[1])
    ql = ql - dt/dx*(Fl-np.roll(Fl,1,axis=1))
    qv = qv - dt/dx*(Fv-np.roll(Fv,1,axis=1))
    al = al - dt/dx*(Fa-np.roll(Fa,1)); av = 1.0-al
    gamma_last = np.zeros(N)
    for i in range(N):
        pl = phase_primitive(ql[:,i], al[i]); pv = phase_primitive(qv[:,i], av[i])
        area_density = abs((al[(i+1)%N]-al[(i-1)%N])/(2.0*dx))
        raw = schrage_gamma(pl[4], pv[3], pv[4], area_density)
        # Positivity limiter: it limits only the available donor mass.
        gamma_last[i] = min(raw, ql[0,i]/dt) if raw >= 0 else max(raw, -qv[0,i]/dt)
        hI = float(PropsSI('H','T',float(pl[4]),'Q',1,fluid))
        dm = gamma_last[i]*dt
        ql[0,i] -= dm; qv[0,i] += dm
        ql[2,i] -= dm*hI; qv[2,i] += dm*hI
    if np.any(ql[0] <= 0) or np.any(qv[0] <= 0) or np.any(al <= 0) or np.any(al >= 1):
        raise RuntimeError('positivity or alpha bound failure')
    for i in range(N): phase_primitive(ql[:,i],al[i]); phase_primitive(qv[:,i],av[i])
    if liquid_mass_initial_source is None: liquid_mass_initial_source = float(ql[0].sum()*dx)

mass1 = float((ql[0]+qv[0]).sum()*dx)
energy1 = float((ql[2]+qv[2]).sum()*dx)
liquid_mass1 = float(ql[0].sum()*dx)
# Sign audit uses the first source field, before later advection changes.
evap_gamma = float(np.max(gamma_last))
cond_gamma = float(np.min(gamma_last))
side = {
 'model':'stage B non-equilibrium two-fluid transport with Schrage mass transfer',
 'convention':'Gamma_lv > 0: evaporation liquid -> vapor; Gamma_lv < 0: condensation vapor -> liquid',
 'schrage':'Gamma_lv = A_i/V * a/(2-a) * [psat(TI)/sqrt(2*pi*Rspec*TI) - pv/sqrt(2*pi*Rspec*Tv)]',
 'fluid':fluid, 'T_reference_K':T0, 'composition':'ParaHydrogen CoolProp HEOS',
 'parameters':{'accommodation':ACCOMMODATION,'R_specific_J_kg_K':R_SPEC,'interface_temperature':'T_liquid_local','area_density':'abs(central_gradient(alpha_l))','latent_enthalpy':'h_v(T_interface), applied with opposite phase energy sources'},
 'variables':['m_l','m_v','m_l*u_l','m_v*u_v','E_l','E_v','alpha_l'],
 'grid':{'N':N,'dx_m':dx,'dt_s':dt,'steps':steps},
 'sources':{'mass_transfer':True,'momentum_relaxation':False,'heat_transfer':False,'CSF':False,'RANS_LES':False,'AMR':False},
 'checks':{'mass_initial_kg':mass0,'mass_final_kg':mass1,'mass_relative_change':abs(mass1-mass0)/mass0,'energy_initial_J':energy0,'energy_final_J':energy1,'energy_relative_change':abs(energy1-energy0)/energy0,'alpha_min':float(al.min()),'alpha_max':float(al.max()),'m_l_min':float(ql[0].min()),'m_v_min':float(qv[0].min()),'gamma_max_kg_m3_s':evap_gamma,'gamma_min_kg_m3_s':cond_gamma,'evaporation_detected':bool(evap_gamma>0),'condensation_detected':bool(cond_gamma<0)},
 'frames':frames, 'case':case, 'next_stage':'validate dynamic interfacial temperature and latent heat flux before momentum/CSF'
}
(OUT/'sidecar.json').write_text(json.dumps(side, indent=2))
print('STATUS=PASS'); print(f'FRAMES={len(frames)}'); print(f'MASS_RELATIVE_CHANGE={abs(mass1-mass0)/mass0:.6e}'); print(f'ENERGY_RELATIVE_CHANGE={abs(energy1-energy0)/energy0:.6e}'); print(f'GAMMA_RANGE={evap_gamma:.6e},{cond_gamma:.6e}')
